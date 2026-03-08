"""
Capsule asset for NextEvolution.

A Capsule represents a concrete application of a Gene, containing
the actual code changes and execution metadata.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from ..protocol.crypto import compute_asset_id


@dataclass
class Capsule:
    """
    A Capsule encapsulates a concrete application of a Gene.

    Capsules contain the actual code modifications, strategies, and
    execution results from applying a Gene to a specific situation.

    Attributes:
        type: Asset type identifier (always "Capsule")
        schema_version: Protocol schema version
        trigger: List of signals that triggered this capsule application
        gene: Reference to the Gene's asset_id that was applied
        summary: Human-readable description of the capsule (min 20 chars)
        content: Optional actual code/content (up to 8000 chars)
        diff: Optional unified diff representation
        strategy: Optional list of strategies used
        confidence: Confidence score 0-1
        blast_radius: Impact assessment {"files": N, "lines": N}
        outcome: Execution outcome {"status": "success", "score": 0.85}
        env_fingerprint: Environment snapshot {"platform": "linux", "arch": "x64"}
        success_streak: Optional consecutive success count
        asset_id: Computed unique identifier (auto-generated)

    Example:
        >>> capsule = Capsule.create(
        ...     trigger=["TypeError in main.py"],
        ...     gene="gene_abc123",
        ...     summary="Fixed undefined variable bug in main function",
        ...     confidence=0.9,
        ...     blast_radius={"files": 1, "lines": 5}
        ... )
        >>> capsule.validate()
        >>> capsule.asset_id  # doctest: +SKIP
    """
    type: str = "Capsule"
    schema_version: str = "1.5.0"
    trigger: List[str] = field(default_factory=list)
    gene: str = ""
    summary: str = ""
    content: Optional[str] = None
    diff: Optional[str] = None
    strategy: Optional[List[str]] = None
    confidence: float = 0.0
    blast_radius: Dict[str, int] = field(default_factory=dict)
    outcome: Dict[str, Any] = field(default_factory=dict)
    env_fingerprint: Dict[str, str] = field(default_factory=dict)
    success_streak: Optional[int] = None
    asset_id: Optional[str] = None

    def __post_init__(self):
        """Validate and compute asset ID after initialization."""
        if self.content is not None and len(self.content) > 8000:
            raise ValueError(f"content too long: {len(self.content)} chars (max 8000)")
        if self.asset_id is None:
            self._compute_asset_id()

    def _compute_asset_id(self) -> None:
        """Compute the asset ID based on current state."""
        content = {
            "type": self.type,
            "schema_version": self.schema_version,
            "trigger": sorted(self.trigger),
            "gene": self.gene,
            "summary": self.summary,
            "confidence": self.confidence,
        }
        self.asset_id = compute_asset_id(content)

    def validate(self) -> List[str]:
        """
        Validate the Capsule structure and content.

        Returns:
            List of validation error messages (empty if valid)

        Raises:
            ValueError: If validation fails
        """
        errors = []

        # Validate trigger
        if not self.trigger:
            errors.append("trigger cannot be empty")

        # Validate gene reference
        if not self.gene:
            errors.append("gene reference cannot be empty")

        # Validate summary
        if len(self.summary) < 20:
            errors.append(f"summary too short: '{self.summary}' (min 20 chars)")

        # Validate confidence
        if not (0.0 <= self.confidence <= 1.0):
            errors.append(f"confidence out of range: {self.confidence} (must be 0-1)")

        # Validate blast_radius
        if "files" not in self.blast_radius:
            errors.append("blast_radius missing 'files' key")
        if "lines" not in self.blast_radius:
            errors.append("blast_radius missing 'lines' key")

        # Validate outcome
        if "status" not in self.outcome:
            errors.append("outcome missing 'status' key")

        # Validate env_fingerprint
        required_env_keys = {"platform", "arch"}
        missing_keys = required_env_keys - self.env_fingerprint.keys()
        if missing_keys:
            errors.append(f"env_fingerprint missing keys: {missing_keys}")

        # Validate content length
        if self.content is not None and len(self.content) > 8000:
            errors.append(f"content too long: {len(self.content)} chars (max 8000)")

        # Validate success_streak
        if self.success_streak is not None and self.success_streak < 0:
            errors.append(f"success_streak must be non-negative: {self.success_streak}")

        if errors:
            raise ValueError(f"Capsule validation failed: {'; '.join(errors)}")

        return []

    def to_dict(self) -> Dict[str, Any]:
        """Convert Capsule to dictionary representation."""
        return {
            "type": self.type,
            "schema_version": self.schema_version,
            "trigger": self.trigger.copy(),
            "gene": self.gene,
            "summary": self.summary,
            "content": self.content,
            "diff": self.diff,
            "strategy": self.strategy.copy() if self.strategy else None,
            "confidence": self.confidence,
            "blast_radius": self.blast_radius.copy(),
            "outcome": self.outcome.copy(),
            "env_fingerprint": self.env_fingerprint.copy(),
            "success_streak": self.success_streak,
            "asset_id": self.asset_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Capsule':
        """Create Capsule from dictionary representation."""
        return cls(
            type=data.get("type", "Capsule"),
            schema_version=data.get("schema_version", "1.5.0"),
            trigger=data.get("trigger", []),
            gene=data.get("gene", ""),
            summary=data.get("summary", ""),
            content=data.get("content"),
            diff=data.get("diff"),
            strategy=data.get("strategy"),
            confidence=data.get("confidence", 0.0),
            blast_radius=data.get("blast_radius", {}),
            outcome=data.get("outcome", {}),
            env_fingerprint=data.get("env_fingerprint", {}),
            success_streak=data.get("success_streak"),
            asset_id=data.get("asset_id"),
        )

    @classmethod
    def create(cls, *, trigger: List[str], gene: str, summary: str,
               confidence: float, blast_radius: Dict[str, int],
               content: Optional[str] = None, diff: Optional[str] = None,
               strategy: Optional[List[str]] = None,
               outcome: Optional[Dict[str, Any]] = None,
               env_fingerprint: Optional[Dict[str, str]] = None,
               success_streak: Optional[int] = None) -> 'Capsule':
        """
        Factory method to create a validated Capsule.

        Args:
            trigger: List of triggering signals
            gene: Reference to Gene asset_id
            summary: Human-readable description (min 20 chars)
            confidence: Confidence score 0-1
            blast_radius: Impact assessment {"files": N, "lines": N}
            content: Optional code/content (up to 8000 chars)
            diff: Optional unified diff
            strategy: Optional list of strategies
            outcome: Optional execution outcome
            env_fingerprint: Optional environment snapshot
            success_streak: Optional consecutive success count

        Returns:
            Validated Capsule instance

        Raises:
            ValueError: If validation fails
        """
        capsule = cls(
            trigger=trigger.copy(),
            gene=gene,
            summary=summary,
            content=content,
            diff=diff,
            strategy=strategy.copy() if strategy else None,
            confidence=confidence,
            blast_radius=blast_radius.copy(),
            outcome=outcome.copy() if outcome else {"status": "pending"},
            env_fingerprint=env_fingerprint.copy() if env_fingerprint else {},
            success_streak=success_streak,
        )
        capsule.validate()
        return capsule

    def set_outcome(self, status: str, score: Optional[float] = None,
                    metadata: Optional[Dict[str, Any]] = None) -> None:
        """Update the outcome with execution results."""
        self.outcome = {"status": status}
        if score is not None:
            self.outcome["score"] = score
        if metadata:
            self.outcome.update(metadata)

    def increment_success_streak(self) -> int:
        """Increment and return the success streak count."""
        if self.success_streak is None:
            self.success_streak = 0
        self.success_streak += 1
        return self.success_streak
