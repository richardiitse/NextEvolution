"""
Learn from EvoMap via GEP-A2A Protocol

The Learner fetches relevant knowledge from the EvoMap Hub, tries capsules,
and rates their effectiveness.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..protocol.a2a_client import A2AClient
from ..assets import Gene, Capsule


class Learner:
    """
    Learn from the EvoMap Hub.

    The Learner:
    - Fetches matching assets based on signals via A2A protocol
    - Matches signals to find relevant knowledge
    - Tries applying capsules
    - Rates capsule effectiveness
    """

    def __init__(
        self,
        project_root: Path,
        hub_url: Optional[str] = None,
        timeout: float = 30.0
    ):
        """Initialize the Learner.

        Args:
            project_root: Root path of the project
            hub_url: Optional EvoMap Hub URL (defaults to env or https://evomap.ai)
            timeout: Request timeout in seconds
        """
        self.project_root = Path(project_root)
        self._client = A2AClient(hub_url=hub_url, timeout=timeout)
        self._started = False

        # Local tracking (for future enhancement)
        self._capsule_ratings: Dict[str, List[float]] = {}
        self._ratings_path = self.project_root / ".omc" / "evomap" / "ratings.json"

        # Load existing ratings
        self._load_ratings()

    async def _ensure_started(self):
        """Ensure the A2A client is started."""
        if not self._started:
            await self._client.start()
            self._started = True

    async def fetch_matching(
        self,
        signals: List[str],
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Fetch relevant assets from EvoMap Hub based on signals.

        Args:
            signals: List of signal patterns to match
            limit: Maximum number of results to return

        Returns:
            List of matching assets (capsules and genes) from the Hub
        """
        await self._ensure_started()

        try:
            result = await self._client.fetch(signals=signals, limit=limit)

            # Combine capsules and genes into a single list
            assets = []

            for capsule in result.get("capsules", []):
                capsule["type"] = "capsule"
                # Calculate match score
                capsule["match_score"] = self._calculate_match_score(
                    capsule.get("trigger", []), signals
                )
                assets.append(capsule)

            for gene in result.get("genes", []):
                gene["type"] = "gene"
                gene["match_score"] = self._calculate_match_score(
                    gene.get("signals_match", []), signals
                )
                assets.append(gene)

            # Sort by match score
            assets.sort(key=lambda a: -a.get("match_score", 0))

            return assets[:limit]

        except Exception as e:
            print(f"Error fetching from EvoMap: {e}")
            return []

    def _calculate_match_score(
        self,
        asset_signals: List[str],
        my_signals: List[str]
    ) -> float:
        """Calculate a score for how well signals match."""
        score = 0.0

        asset_set = set(asset_signals)
        my_set = set(my_signals)

        # Exact matches
        exact_matches = asset_set & my_set
        score += len(exact_matches) * 2.0

        # Partial matches (category matching)
        for asset_sig in asset_signals:
            for my_sig in my_signals:
                if self._signals_match(asset_sig, my_sig):
                    score += 0.5

        return score

    def _signals_match(self, sig1: str, sig2: str) -> bool:
        """Check if two signals match (supports wildcards)."""
        if sig1 == sig2:
            return True

        # Category matching (first part)
        parts1 = sig1.split(":")
        parts2 = sig2.split(":")

        if len(parts1) >= 2 and len(parts2) >= 2:
            if parts1[0] == parts2[0]:
                return True

        return False

    async def match_signals(
        self,
        asset_signals: List[str],
        my_signals: List[str]
    ) -> float:
        """
        Public method for signal matching.

        Args:
            asset_signals: Signals from an asset
            my_signals: Current signals to match

        Returns:
            Match score (higher = better match)
        """
        return self._calculate_match_score(asset_signals, my_signals)

    async def try_capsule(
        self,
        capsule: Dict[str, Any] | Capsule
    ) -> Dict[str, Any]:
        """
        Attempt to apply a capsule.

        This is a simplified implementation. In a full system,
        this would validate and apply the capsule's code.

        Args:
            capsule: Capsule dict or Capsule object

        Returns:
            Result dict with success status
        """
        if isinstance(capsule, Capsule):
            capsule_data = capsule.to_dict()
            capsule_id = capsule.asset_id
        else:
            capsule_data = capsule
            capsule_id = capsule.get("asset_id", "unknown")

        # Check if capsule has valid content
        content = capsule_data.get("content")
        if not content or content.startswith("# Code not available"):
            return {
                "success": False,
                "reason": "no_content",
                "capsule_id": capsule_id
            }

        # Validate syntax if content exists
        try:
            import ast
            ast.parse(content)
        except SyntaxError:
            return {
                "success": False,
                "reason": "invalid_syntax",
                "capsule_id": capsule_id
            }

        # Simulate successful application
        # In a real implementation, this would:
        # 1. Apply the diff or content to the target file
        # 2. Run tests to verify
        # 3. Return the actual result

        return {
            "success": True,
            "capsule_id": capsule_id,
            "applied_at": datetime.utcnow().isoformat(),
            "target_path": capsule_data.get("target_path")
        }

    async def rate_capsule(
        self,
        capsule: Dict[str, Any] | Capsule,
        result: Dict[str, Any]
    ) -> float:
        """
        Rate capsule effectiveness based on result.

        Args:
            capsule: The capsule that was tried
            result: The result of trying it

        Returns:
            Rating from 0.0 to 1.0
        """
        if isinstance(capsule, Capsule):
            capsule_id = capsule.asset_id
        else:
            capsule_id = capsule.get("asset_id", "unknown")

        if not result.get("success"):
            rating = 0.0
        else:
            # Base rating for success
            rating = 0.5

            # Boost for various factors
            if "applied_at" in result:
                rating += 0.2

            if result.get("validated"):
                rating += 0.2

            # Check capsule's own confidence
            if isinstance(capsule, Capsule):
                rating += capsule.confidence * 0.1
            elif isinstance(capsule, dict):
                rating += capsule.get("confidence", 0) * 0.1

        # Clamp to 0-1
        rating = max(0.0, min(1.0, rating))

        # Store rating locally
        if capsule_id not in self._capsule_ratings:
            self._capsule_ratings[capsule_id] = []
        self._capsule_ratings[capsule_id].append(rating)

        # Persist ratings
        self._save_ratings()

        return rating

    def get_capsule_rating(self, capsule_id: str) -> Optional[float]:
        """
        Get average rating for a capsule.

        Args:
            capsule_id: The capsule's asset ID

        Returns:
            Average rating or None if no ratings
        """
        ratings = self._capsule_ratings.get(capsule_id)
        if not ratings:
            return None

        return sum(ratings) / len(ratings)

    def get_capsule_attempts(self, capsule_id: str) -> int:
        """
        Get number of times a capsule was attempted.

        Args:
            capsule_id: The capsule's asset ID

        Returns:
            Number of attempts
        """
        ratings = self._capsule_ratings.get(capsule_id, [])
        return len(ratings)

    def get_top_capsules(self, limit: int = 10) -> List[tuple[str, float]]:
        """
        Get top-rated capsules from local tracking.

        Args:
            limit: Maximum number to return

        Returns:
            List of (capsule_id, average_rating) tuples
        """
        ratings = []

        for capsule_id, ratings_list in self._capsule_ratings.items():
            if ratings_list:
                avg = sum(ratings_list) / len(ratings_list)
                ratings.append((capsule_id, avg))

        ratings.sort(key=lambda x: -x[1])
        return ratings[:limit]

    def _load_ratings(self):
        """Load capsule ratings from disk."""
        if self._ratings_path.exists():
            try:
                data = json.loads(self._ratings_path.read_text())
                self._capsule_ratings = {
                    k: list(v) for k, v in data.get("ratings", {}).items()
                }
            except Exception as e:
                print(f"Warning: Failed to load ratings: {e}")

    def _save_ratings(self):
        """Save capsule ratings to disk."""
        self._ratings_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "ratings": {k: list(v) for k, v in self._capsule_ratings.items()},
            "last_updated": datetime.utcnow().isoformat()
        }

        self._ratings_path.write_text(json.dumps(data, indent=2, default=str))

    async def get_learning_stats(self) -> Dict[str, Any]:
        """
        Get learning statistics.

        Returns:
            Dict with capsule ratings, attempts, top capsules, etc.
        """
        total_ratings = sum(len(r) for r in self._capsule_ratings.values())

        return {
            "capsules_rated": len(self._capsule_ratings),
            "total_ratings": total_ratings,
            "total_attempts": total_ratings,
            "top_capsules": self.get_top_capsules(5)
        }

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
