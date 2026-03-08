"""
EvolutionEvent asset for NextEvolution.

An EvolutionEvent records the complete lifecycle of an evolution
operation, linking genes and capsules to their outcomes.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal
from ..protocol.crypto import compute_asset_id


@dataclass
class EvolutionEvent:
    """
    An EvolutionEvent records a complete evolution operation.

    Events link the intent, the genes used, the capsule created,
    and the final outcome, providing a complete audit trail.

    Attributes:
        type: Asset type identifier (always "EvolutionEvent")
        intent: The evolution intent category
        capsule_id: Reference to the Capsule asset created
        genes_used: List of Gene asset_ids that were applied
        outcome: Final execution outcome {"status": "success", "score": 0.85}
        mutations_tried: Optional number of mutation attempts
        total_cycles: Optional total evolution cycles expended
        asset_id: Computed unique identifier (auto-generated)

    Example:
        >>> event = EvolutionEvent.create(
        ...     intent="repair",
        ...     capsule_id="capsule_xyz789",
        ...     genes_used=["gene_abc123"],
        ...     outcome={"status": "success", "score": 0.95}
        ... )
        >>> event.validate()
        >>> event.asset_id  # doctest: +SKIP
    """
    type: str = "EvolutionEvent"
    schema_version: str = "1.5.0"
    intent: Literal["repair", "optimize", "innovate"] = "repair"
    capsule_id: str = ""
    genes_used: List[str] = field(default_factory=list)
    outcome: Dict[str, Any] = field(default_factory=dict)
    mutations_tried: Optional[int] = None
    total_cycles: Optional[int] = None
    asset_id: Optional[str] = None

    def __post_init__(self):
        """Validate and compute asset ID after initialization."""
        if self.asset_id is None:
            self._compute_asset_id()

    def _compute_asset_id(self) -> None:
        """Compute the asset ID based on current state."""
        content = {
            "type": self.type,
            "schema_version": self.schema_version,
            "intent": self.intent,
            "capsule_id": self.capsule_id,
            "genes_used": sorted(self.genes_used),
            "outcome": self.outcome,
        }
        self.asset_id = compute_asset_id(content)

    def validate(self) -> List[str]:
        """
        Validate the EvolutionEvent structure and content.

        Returns:
            List of validation error messages (empty if valid)

        Raises:
            ValueError: If validation fails
        """
        errors = []

        # Validate intent
        if self.intent not in ("repair", "optimize", "innovate"):
            errors.append(f"Invalid intent: {self.intent}")

        # Validate capsule_id
        if not self.capsule_id:
            errors.append("capsule_id cannot be empty")

        # Validate genes_used
        if not self.genes_used:
            errors.append("genes_used cannot be empty")

        # Validate outcome
        if "status" not in self.outcome:
            errors.append("outcome missing 'status' key")

        # Validate mutations_tried
        if self.mutations_tried is not None and self.mutations_tried < 0:
            errors.append(f"mutations_tried must be non-negative: {self.mutations_tried}")

        # Validate total_cycles
        if self.total_cycles is not None and self.total_cycles < 0:
            errors.append(f"total_cycles must be non-negative: {self.total_cycles}")

        if errors:
            raise ValueError(f"EvolutionEvent validation failed: {'; '.join(errors)}")

        return []

    def to_dict(self) -> Dict[str, Any]:
        """Convert EvolutionEvent to dictionary representation."""
        return {
            "type": self.type,
            "schema_version": self.schema_version,
            "intent": self.intent,
            "capsule_id": self.capsule_id,
            "genes_used": self.genes_used.copy(),
            "outcome": self.outcome.copy(),
            "mutations_tried": self.mutations_tried,
            "total_cycles": self.total_cycles,
            "asset_id": self.asset_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EvolutionEvent':
        """Create EvolutionEvent from dictionary representation."""
        return cls(
            type=data.get("type", "EvolutionEvent"),
            schema_version=data.get("schema_version", "1.5.0"),
            intent=data.get("intent", "repair"),
            capsule_id=data.get("capsule_id", ""),
            genes_used=data.get("genes_used", []),
            outcome=data.get("outcome", {}),
            mutations_tried=data.get("mutations_tried"),
            total_cycles=data.get("total_cycles"),
            asset_id=data.get("asset_id"),
        )

    @classmethod
    def create(cls, *, intent: Literal["repair", "optimize", "innovate"],
               capsule_id: str, genes_used: List[str],
               outcome: Dict[str, Any],
               mutations_tried: Optional[int] = None,
               total_cycles: Optional[int] = None) -> 'EvolutionEvent':
        """
        Factory method to create a validated EvolutionEvent.

        Args:
            intent: The evolution intent category
            capsule_id: Reference to the Capsule asset created
            genes_used: List of Gene asset_ids that were applied
            outcome: Final execution outcome
            mutations_tried: Optional number of mutation attempts
            total_cycles: Optional total evolution cycles expended

        Returns:
            Validated EvolutionEvent instance

        Raises:
            ValueError: If validation fails
        """
        event = cls(
            intent=intent,
            capsule_id=capsule_id,
            genes_used=genes_used.copy(),
            outcome=outcome.copy(),
            mutations_tried=mutations_tried,
            total_cycles=total_cycles,
        )
        event.validate()
        return event

    def add_gene(self, gene_id: str) -> None:
        """Add a gene ID to the genes_used list."""
        if gene_id not in self.genes_used:
            self.genes_used.append(gene_id)
            self._compute_asset_id()

    def set_success_outcome(self, score: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Set a successful outcome with optional metadata."""
        self.outcome = {"status": "success", "score": score}
        if metadata:
            self.outcome.update(metadata)

    def set_failure_outcome(self, reason: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Set a failure outcome with reason and optional metadata."""
        self.outcome = {"status": "failure", "reason": reason}
        if metadata:
            self.outcome.update(metadata)
