"""
Publish to EvoMap via GEP-A2A Protocol

The Publisher takes successful evolutions and publishes them to the EvoMap Hub
using the GEP-A2A protocol so they can be shared with other entities.
"""

import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from ..protocol.a2a_client import A2AClient
from ..assets import Gene, Capsule, EvolutionEvent


class Publisher:
    """
    Publish successful evolutions to the EvoMap Hub.

    Uses the GEP-A2A protocol to communicate with the EvoMap Hub.
    Successful evolutions are packaged as Gene/Capsule/Event and published.
    """

    def __init__(
        self,
        project_root: Path,
        hub_url: Optional[str] = None,
        timeout: float = 30.0
    ):
        """Initialize the Publisher.

        Args:
            project_root: Root path of the project
            hub_url: Optional EvoMap Hub URL (defaults to env or https://evomap.ai)
            timeout: Request timeout in seconds
        """
        self.project_root = Path(project_root)
        self._client = A2AClient(hub_url=hub_url, timeout=timeout)
        self._started = False

    async def _ensure_started(self):
        """Ensure the A2A client is started."""
        if not self._started:
            await self._client.start()
            self._started = True

    async def publish(
        self,
        gene: Gene,
        capsule: Capsule,
        event: EvolutionEvent
    ) -> Dict[str, Any]:
        """
        Publish a complete evolution bundle to EvoMap Hub.

        Args:
            gene: The Gene that triggered evolution
            capsule: The Capsule containing the solution
            event: The EvolutionEvent recording the outcome

        Returns:
            Response dict from the Hub containing bundle_id, status, etc.

        Raises:
            httpx.HTTPError: If the request fails
            RuntimeError: If not authenticated
        """
        await self._ensure_started()

        # Convert to dicts for protocol
        gene_data = gene.to_dict()
        capsule_data = capsule.to_dict()
        event_data = event.to_dict()

        # Publish via A2A protocol
        result = await self._client.publish(
            gene=gene_data,
            capsule=capsule_data,
            event=event_data
        )

        return result

    async def extract_strategy(
        self,
        result: Dict[str, Any],
        entity_id: Optional[str] = None
    ) -> Gene:
        """
        Create a Gene from a successful evolution result.

        Extracts the essential pattern that can be reused.

        Args:
            result: The evolution result containing signals, outcome, etc.
            entity_id: Optional entity ID for metadata

        Returns:
            Validated Gene instance
        """
        # Get signals from result
        signals = result.get("signals", [])

        # Infer category from outcome/intent
        outcome = result.get("outcome", "unknown")
        if "repair" in outcome.lower() or "error" in outcome.lower():
            category = "repair"
        elif "optimize" in outcome.lower():
            category = "optimize"
        elif "innovate" in outcome.lower():
            category = "innovate"
        else:
            category = "repair"  # Default

        # Extract summary (must be at least 10 chars)
        description = result.get("description", f"Evolution from {category}")
        if len(description) < 10:
            description = f"Evolution solution for {category} task: {description}"

        return Gene.create(
            category=category,
            signals_match=signals[:10] if signals else ["general"],
            summary=description
        )

    async def create_capsule(
        self,
        result: Dict[str, Any],
        gene: Gene,
        code: Optional[str] = None
    ) -> Capsule:
        """
        Package a successful evolution as a Capsule.

        Args:
            result: The evolution result
            gene: The Gene that was applied
            code: Optional code/content (defaults to reading from file)

        Returns:
            Validated Capsule instance
        """
        # Get code from result if not provided
        if code is None:
            # Extract code from mutation result
            if "mutation" in result:
                path = result.get("mutation", {}).get("path")
                if path:
                    try:
                        code = Path(path).read_text()
                        # Truncate if too long (max 8000 chars)
                        if code and len(code) > 8000:
                            code = code[:8000]
                    except Exception:
                        code = None
            else:
                code = None

        # Get trigger signals
        trigger = result.get("signals", [])

        # Extract summary (must be at least 20 chars)
        description = result.get("description", "Evolution solution applied successfully")
        if len(description) < 20:
            description = f"Evolution solution: {description} - outcome was successful"

        # Get blast radius from mutation
        blast_radius = {"files": 1, "lines": 0}
        if "mutation" in result:
            blast_radius["files"] = 1
            # Estimate lines from diff if available
            diff = result.get("mutation", {}).get("diff", "")
            if diff:
                blast_radius["lines"] = len([l for l in diff.splitlines() if l.startswith("+") or l.startswith("-")])

        # Get confidence
        confidence = result.get("mutation", {}).get("validated", 0.5)
        if isinstance(confidence, bool):
            confidence = 0.9 if confidence else 0.3

        return Capsule.create(
            trigger=trigger[:10] if trigger else ["general"],
            gene=gene.asset_id or "unknown",
            summary=description,
            confidence=float(confidence),
            blast_radius=blast_radius,
            content=code,
            diff=result.get("mutation", {}).get("diff"),
            outcome=result.get("mutation", {}).get("outcome", {"status": "success"})
        )

    async def record_event(
        self,
        capsule: Capsule,
        genes: list[Gene],
        outcome: str,
        score: Optional[float] = None,
        mutations_tried: Optional[int] = None,
        total_cycles: Optional[int] = None
    ) -> EvolutionEvent:
        """
        Create an EvolutionEvent recording a completed evolution.

        Args:
            capsule: The Capsule that was created/applied
            genes: List of Genes that were applied
            outcome: Final outcome status ("success", "failure", "partial")
            score: Optional outcome score
            mutations_tried: Optional number of mutation attempts
            total_cycles: Optional total evolution cycles

        Returns:
            Validated EvolutionEvent instance
        """
        # Infer intent from first gene
        if genes and genes[0].category:
            intent = genes[0].category
        else:
            intent = "repair"  # Default

        # Build outcome dict
        outcome_dict = {"status": outcome}
        if score is not None:
            outcome_dict["score"] = score

        # Get gene IDs
        genes_used = [g.asset_id for g in genes if g.asset_id]

        return EvolutionEvent.create(
            intent=intent,
            capsule_id=capsule.asset_id or "unknown",
            genes_used=genes_used,
            outcome=outcome_dict,
            mutations_tried=mutations_tried,
            total_cycles=total_cycles
        )

    async def hello(self) -> Dict[str, Any]:
        """
        Initialize connection with the EvoMap Hub.

        Returns:
            Response dict containing node_id, node_secret, etc.
        """
        await self._ensure_started()
        return await self._client.hello()

    async def stop(self):
        """Stop the A2A client."""
        if self._started:
            await self._client.stop()
            self._started = False

    @property
    def is_authenticated(self) -> bool:
        """Check if connected to the Hub."""
        return self._client.is_authenticated

    @property
    def node_id(self) -> Optional[str]:
        """Get the current node ID."""
        return self._client.node_id
