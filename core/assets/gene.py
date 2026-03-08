"""
Gene asset for NextEvolution.

A Gene represents a reusable pattern or solution template that can be
applied when specific signals are detected in the codebase.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Literal, Dict, Any
from ..protocol.crypto import compute_asset_id


@dataclass
class Gene:
    """
    A Gene encodes a reusable evolution pattern.

    Genes are triggered by matching signals in the codebase and represent
    proven solutions for repair, optimization, or innovation tasks.

    Attributes:
        type: Asset type identifier (always "Gene")
        schema_version: Protocol schema version
        category: Type of evolution work ("repair", "optimize", or "innovate")
        signals_match: List of signal patterns that trigger this gene (min 1, each min 3 chars)
        summary: Human-readable description of the gene's purpose (min 10 chars)
        validation: Optional command validation patterns
        asset_id: Computed unique identifier (auto-generated)

    Example:
        >>> gene = Gene.create(
        ...     category="repair",
        ...     signals_match=["TypeError", "undefined variable"],
        ...     summary="Fix common type errors in variable declarations"
        ... )
        >>> gene.validate()
        >>> gene.asset_id  # doctest: +SKIP
    """
    type: str = "Gene"
    schema_version: str = "1.5.0"
    category: Literal["repair", "optimize", "innovate"] = "repair"
    signals_match: List[str] = field(default_factory=list)
    summary: str = ""
    validation: Optional[List[str]] = None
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
            "category": self.category,
            "signals_match": sorted(self.signals_match),
            "summary": self.summary,
        }
        self.asset_id = compute_asset_id(content)

    def validate(self) -> List[str]:
        """
        Validate the Gene structure and content.

        Returns:
            List of validation error messages (empty if valid)

        Raises:
            ValueError: If validation fails
        """
        errors = []

        # Validate category
        if self.category not in ("repair", "optimize", "innovate"):
            errors.append(f"Invalid category: {self.category}")

        # Validate signals_match
        if not self.signals_match:
            errors.append("signals_match cannot be empty")
        else:
            for i, signal in enumerate(self.signals_match):
                if len(signal) < 3:
                    errors.append(f"signals_match[{i}] too short: '{signal}' (min 3 chars)")

        # Validate summary
        if len(self.summary) < 10:
            errors.append(f"summary too short: '{self.summary}' (min 10 chars)")

        # Validate validation list
        if self.validation is not None:
            for i, pattern in enumerate(self.validation):
                if not isinstance(pattern, str):
                    errors.append(f"validation[{i}] must be string")

        if errors:
            raise ValueError(f"Gene validation failed: {'; '.join(errors)}")

        return []

    def to_dict(self) -> Dict[str, Any]:
        """Convert Gene to dictionary representation."""
        return {
            "type": self.type,
            "schema_version": self.schema_version,
            "category": self.category,
            "signals_match": self.signals_match.copy(),
            "summary": self.summary,
            "validation": self.validation.copy() if self.validation else None,
            "asset_id": self.asset_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Gene':
        """Create Gene from dictionary representation."""
        return cls(
            type=data.get("type", "Gene"),
            schema_version=data.get("schema_version", "1.5.0"),
            category=data.get("category", "repair"),
            signals_match=data.get("signals_match", []),
            summary=data.get("summary", ""),
            validation=data.get("validation"),
            asset_id=data.get("asset_id"),
        )

    @classmethod
    def create(cls, *, category: Literal["repair", "optimize", "innovate"],
               signals_match: List[str], summary: str,
               validation: Optional[List[str]] = None) -> 'Gene':
        """
        Factory method to create a validated Gene.

        Args:
            category: Type of evolution work
            signals_match: List of signal patterns
            summary: Human-readable description
            validation: Optional command validation patterns

        Returns:
            Validated Gene instance

        Raises:
            ValueError: If validation fails
        """
        gene = cls(
            category=category,
            signals_match=signals_match.copy(),
            summary=summary,
            validation=validation.copy() if validation else None,
        )
        gene.validate()
        return gene

    def add_signal(self, signal: str) -> None:
        """Add a signal pattern to the gene."""
        if len(signal) < 3:
            raise ValueError(f"Signal too short: '{signal}' (min 3 chars)")
        if signal not in self.signals_match:
            self.signals_match.append(signal)
            self._compute_asset_id()

    def remove_signal(self, signal: str) -> bool:
        """Remove a signal pattern from the gene. Returns True if removed."""
        if signal in self.signals_match:
            self.signals_match.remove(signal)
            self._compute_asset_id()
            return True
        return False
