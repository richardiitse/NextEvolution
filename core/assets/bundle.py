"""
Bundle assembler for NextEvolution.

A Bundle combines Gene, Capsule, and EvolutionEvent into a complete
evolution package ready for storage or transmission.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime
from .gene import Gene
from .capsule import Capsule
from .event import EvolutionEvent


@dataclass
class Bundle:
    """
    A Bundle represents a complete evolution package.

    Bundles combine all assets involved in an evolution operation
    and provide validation and serialization for storage/transmission.

    Attributes:
        gene: The Gene that was applied
        capsule: The Capsule containing the concrete application
        event: The EvolutionEvent recording the operation
        bundle_id: Computed unique identifier for the bundle
        created_at: Timestamp of bundle creation
        metadata: Optional additional metadata

    Example:
        >>> gene = Gene.create(...)
        >>> capsule = Capsule.create(gene=gene.asset_id, ...)
        >>> event = EvolutionEvent.create(capsule_id=capsule.asset_id, ...)
        >>> bundle = Bundle.assemble(gene, capsule, event)
        >>> bundle.validate()
        >>> bundle_dict = bundle.to_dict()
    """
    gene: Gene
    capsule: Capsule
    event: EvolutionEvent
    bundle_id: Optional[str] = None
    created_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Compute bundle ID and set timestamp after initialization."""
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.bundle_id is None:
            self._compute_bundle_id()

    def _compute_bundle_id(self) -> None:
        """Compute the bundle ID from component asset IDs."""
        # The bundle ID is derived from its components' IDs
        content = {
            "gene": self.gene.asset_id,
            "capsule": self.capsule.asset_id,
            "event": self.event.asset_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        from ..protocol.crypto import compute_asset_id
        self.bundle_id = compute_asset_id(content)

    def validate(self) -> List[str]:
        """
        Validate the complete bundle and its relationships.

        Returns:
            List of validation error messages (empty if valid)

        Raises:
            ValueError: If validation fails
        """
        errors = []

        # Validate all components
        try:
            self.gene.validate()
        except ValueError as e:
            errors.append(f"Gene validation failed: {e}")

        try:
            self.capsule.validate()
        except ValueError as e:
            errors.append(f"Capsule validation failed: {e}")

        try:
            self.event.validate()
        except ValueError as e:
            errors.append(f"EvolutionEvent validation failed: {e}")

        # Validate relationships
        if self.capsule.gene != self.gene.asset_id:
            errors.append(
                f"Capsule gene reference mismatch: "
                f"capsule.gene={self.capsule.gene} != gene.asset_id={self.gene.asset_id}"
            )

        if self.event.capsule_id != self.capsule.asset_id:
            errors.append(
                f"Event capsule_id reference mismatch: "
                f"event.capsule_id={self.event.capsule_id} != capsule.asset_id={self.capsule.asset_id}"
            )

        if self.gene.asset_id not in self.event.genes_used:
            errors.append(
                f"Event genes_used missing gene reference: "
                f"gene.asset_id={self.gene.asset_id} not in event.genes_used={self.event.genes_used}"
            )

        # Validate intent consistency
        if self.gene.category != self.event.intent:
            errors.append(
                f"Intent mismatch: gene.category={self.gene.category} != event.intent={self.event.intent}"
            )

        if errors:
            raise ValueError(f"Bundle validation failed: {'; '.join(errors)}")

        return []

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Bundle to dictionary representation.

        Returns:
            Complete dictionary with all bundle components
        """
        return {
            "bundle_id": self.bundle_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "metadata": self.metadata.copy(),
            "gene": self.gene.to_dict(),
            "capsule": self.capsule.to_dict(),
            "event": self.event.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Bundle':
        """
        Create Bundle from dictionary representation.

        Args:
            data: Dictionary containing bundle data

        Returns:
            Reconstructed Bundle instance
        """
        gene = Gene.from_dict(data["gene"])
        capsule = Capsule.from_dict(data["capsule"])
        event = EvolutionEvent.from_dict(data["event"])

        created_at = None
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])

        return cls(
            gene=gene,
            capsule=capsule,
            event=event,
            bundle_id=data.get("bundle_id"),
            created_at=created_at,
            metadata=data.get("metadata", {}).copy(),
        )

    @classmethod
    def assemble(cls, gene: Gene, capsule: Capsule, event: EvolutionEvent,
                 metadata: Optional[Dict[str, Any]] = None) -> 'Bundle':
        """
        Assemble a Bundle from components and validate relationships.

        Args:
            gene: The Gene to include
            capsule: The Capsule to include
            event: The EvolutionEvent to include
            metadata: Optional additional metadata

        Returns:
            Validated Bundle instance

        Raises:
            ValueError: If validation fails
        """
        bundle = cls(
            gene=gene,
            capsule=capsule,
            event=event,
            metadata=metadata.copy() if metadata else {},
        )
        bundle.validate()
        return bundle

    def get_asset_ids(self) -> Dict[str, str]:
        """Get all asset IDs in the bundle."""
        return {
            "bundle_id": self.bundle_id,
            "gene_id": self.gene.asset_id,
            "capsule_id": self.capsule.asset_id,
            "event_id": self.event.asset_id,
        }

    def get_summary(self) -> str:
        """Get a human-readable summary of the bundle."""
        return (
            f"Bundle {self.bundle_id}: {self.event.intent} operation "
            f"using {len(self.event.genes_used)} gene(s), "
            f"outcome={self.event.outcome.get('status', 'unknown')}"
        )


class BundleBuilder:
    """
    Builder class for constructing Bundles with fluent interface.

    Provides a step-by-step interface for creating valid bundles
    with automatic validation and relationship management.

    Example:
        >>> builder = BundleBuilder()
        >>> bundle = (builder
        ...     .with_gene(category="repair", signals_match=["bug"], summary="Fix bug")
        ...     .with_capsule(trigger=["bug"], summary="Applied fix", confidence=0.9,
        ...                   blast_radius={"files": 1, "lines": 5})
        ...     .with_event(outcome={"status": "success", "score": 0.95})
        ...     .build())
    """

    def __init__(self):
        """Initialize an empty BundleBuilder."""
        self._gene: Optional[Gene] = None
        self._capsule: Optional[Capsule] = None
        self._event: Optional[EvolutionEvent] = None
        self._metadata: Dict[str, Any] = {}

    def with_gene(self, **kwargs) -> 'BundleBuilder':
        """
        Add or replace the Gene component.

        Args:
            **kwargs: Arguments passed to Gene.create()

        Returns:
            Self for method chaining
        """
        self._gene = Gene.create(**kwargs)
        return self

    def with_capsule(self, **kwargs) -> 'BundleBuilder':
        """
        Add or replace the Capsule component.

        Args:
            **kwargs: Arguments passed to Capsule.create()

        Returns:
            Self for method chaining
        """
        # Auto-link gene if available
        if "gene" not in kwargs and self._gene is not None:
            kwargs["gene"] = self._gene.asset_id
        self._capsule = Capsule.create(**kwargs)
        return self

    def with_event(self, **kwargs) -> 'BundleBuilder':
        """
        Add or replace the EvolutionEvent component.

        Args:
            **kwargs: Arguments passed to EvolutionEvent.create()

        Returns:
            Self for method chaining
        """
        # Auto-link capsule and genes if available
        if "capsule_id" not in kwargs and self._capsule is not None:
            kwargs["capsule_id"] = self._capsule.asset_id
        if "genes_used" not in kwargs and self._gene is not None:
            kwargs["genes_used"] = [self._gene.asset_id]
        if "intent" not in kwargs and self._gene is not None:
            kwargs["intent"] = self._gene.category

        self._event = EvolutionEvent.create(**kwargs)
        return self

    def with_metadata(self, **kwargs) -> 'BundleBuilder':
        """
        Add metadata to the bundle.

        Args:
            **kwargs: Metadata key-value pairs

        Returns:
            Self for method chaining
        """
        self._metadata.update(kwargs)
        return self

    def build(self) -> Bundle:
        """
        Build and validate the Bundle.

        Returns:
            Validated Bundle instance

        Raises:
            ValueError: If components are missing or validation fails
        """
        if self._gene is None:
            raise ValueError("Gene component is required. Use with_gene() first.")
        if self._capsule is None:
            raise ValueError("Capsule component is required. Use with_capsule() first.")
        if self._event is None:
            raise ValueError("EvolutionEvent component is required. Use with_event() first.")

        return Bundle.assemble(
            gene=self._gene,
            capsule=self._capsule,
            event=self._event,
            metadata=self._metadata.copy() if self._metadata else None,
        )
