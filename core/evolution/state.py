"""Entity State Management for NextEvolution.

This module manages the persistent identity, memory, and goals
of the evolving entity across transformations.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path


logger = logging.getLogger(__name__)


# State file path
_STATE_PATH = Path(".omc/state/entity-state.json")


@dataclass
class Goal:
    """A goal represents an objective the entity is working toward."""
    id: str
    description: str
    intent: str  # repair/optimize/innovate
    priority: int  # 1-10, higher is more important
    status: str = "pending"  # pending/in_progress/completed/failed
    created_at: str = ""
    completed_at: Optional[str] = None

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "intent": self.intent,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Goal':
        return cls(**data)


@dataclass
class Experience:
    """An experience represents a learning event."""
    timestamp: str
    event_type: str  # success/failure/observation
    description: str
    signals: List[str] = field(default_factory=list)
    outcome: Optional[Dict[str, Any]] = None
    lesson: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "description": self.description,
            "signals": self.signals,
            "outcome": self.outcome,
            "lesson": self.lesson,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Experience':
        return cls(**data)


@dataclass
class EntityIdentity:
    """The persistent identity of the evolving entity."""
    entity_id: str
    name: str
    version: str = "1.0.0"
    created_at: str = ""
    last_evolution: Optional[str] = None
    generation: int = 0
    attributes: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "version": self.version,
            "created_at": self.created_at,
            "last_evolution": self.last_evolution,
            "generation": self.generation,
            "attributes": self.attributes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EntityIdentity':
        return cls(**data)


class EntityState:
    """
    Manages the persistent state of the evolving entity.

    Handles identity, memory (experiences, lessons, connections),
    and goal tracking across evolutions.
    """

    def __init__(
        self,
        entity_id: Optional[str] = None,
        name: str = "NextEvolution",
    ):
        """Initialize the entity state.

        Args:
            entity_id: Optional unique entity ID (generated if not provided)
            name: Human-readable name for the entity
        """
        import secrets

        self.identity = EntityIdentity(
            entity_id=entity_id or f"entity_{secrets.token_hex(8)}",
            name=name,
        )
        self.memory: List[Experience] = []
        self.goals: List[Goal] = []
        self.connections: Dict[str, str] = {}  # entity_id -> relationship
        self._lessons: Dict[str, Any] = {}

    async def load(self) -> None:
        """Load state from persistent storage."""
        if _STATE_PATH.exists():
            try:
                data = json.loads(_STATE_PATH.read_text())
                self.identity = EntityIdentity.from_dict(data["identity"])
                self.memory = [Experience.from_dict(e) for e in data.get("memory", [])]
                self.goals = [Goal.from_dict(g) for g in data.get("goals", [])]
                self.connections = data.get("connections", {})
                self._lessons = data.get("lessons", {})
                logger.info(f"Loaded state for {self.identity.entity_id}")
            except Exception as e:
                logger.warning(f"Failed to load state: {e}, starting fresh")

    async def persist(self) -> None:
        """Save state to persistent storage."""
        _STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "identity": self.identity.to_dict(),
            "memory": [e.to_dict() for e in self.memory],
            "goals": [g.to_dict() for g in self.goals],
            "connections": self.connections,
            "lessons": self._lessons,
            "saved_at": datetime.utcnow().isoformat(),
        }
        _STATE_PATH.write_text(json.dumps(data, indent=2))
        logger.debug(f"Saved state for {self.identity.entity_id}")

    def add_experience(
        self,
        event_type: str,
        description: str,
        signals: Optional[List[str]] = None,
        outcome: Optional[Dict[str, Any]] = None,
        lesson: Optional[str] = None,
    ) -> Experience:
        """Record a new experience in memory.

        Args:
            event_type: Type of event (success/failure/observation)
            description: Description of what happened
            signals: Signals that were present
            outcome: Outcome of the event
            lesson: Lesson learned from the experience

        Returns:
            The created Experience object
        """
        experience = Experience(
            timestamp=datetime.utcnow().isoformat(),
            event_type=event_type,
            description=description,
            signals=signals or [],
            outcome=outcome,
            lesson=lesson,
        )
        self.memory.append(experience)

        # Store lesson if provided
        if lesson:
            self._lessons[description] = lesson

        return experience

    def get_recent_experiences(self, limit: int = 10) -> List[Experience]:
        """Get the most recent experiences."""
        return self.memory[-limit:]

    def add_goal(
        self,
        description: str,
        intent: str,
        priority: int = 5,
    ) -> Goal:
        """Add a new goal for the entity.

        Args:
            description: What the goal aims to achieve
            intent: Type of evolution (repair/optimize/innovate)
            priority: Priority level 1-10

        Returns:
            The created Goal object
        """
        import secrets

        goal = Goal(
            id=f"goal_{secrets.token_hex(4)}",
            description=description,
            intent=intent,
            priority=priority,
        )
        self.goals.append(goal)
        return goal

    def update_goal(self, goal_id: str, status: str) -> Optional[Goal]:
        """Update the status of a goal.

        Args:
            goal_id: ID of the goal to update
            status: New status (pending/in_progress/completed/failed)

        Returns:
            The updated goal, or None if not found
        """
        for goal in self.goals:
            if goal.id == goal_id:
                goal.status = status
                if status in ("completed", "failed"):
                    goal.completed_at = datetime.utcnow().isoformat()
                return goal
        return None

    def get_pending_goals(self) -> List[Goal]:
        """Get all pending goals, sorted by priority."""
        pending = [g for g in self.goals if g.status == "pending"]
        return sorted(pending, key=lambda g: -g.priority)

    def record_evolution(self, outcome: Dict[str, Any]) -> None:
        """Record that an evolution has occurred.

        Args:
            outcome: The outcome of the evolution
        """
        self.identity.last_evolution = datetime.utcnow().isoformat()
        self.identity.generation += 1
        self.identity.attributes["last_outcome"] = outcome

    def get_lesson(self, key: str) -> Optional[Any]:
        """Retrieve a learned lesson.

        Args:
            key: The lesson key to look up

        Returns:
            The lesson value, or None if not found
        """
        return self._lessons.get(key)

    def learn(self, key: str, value: Any) -> None:
        """Learn and store a lesson.

        Args:
            key: The lesson key
            value: The lesson content
        """
        self._lessons[key] = value

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the entity state."""
        return {
            "entity_id": self.identity.entity_id,
            "name": self.identity.name,
            "generation": self.identity.generation,
            "experience_count": len(self.memory),
            "goal_count": len(self.goals),
            "pending_goals": len([g for g in self.goals if g.status == "pending"]),
            "lesson_count": len(self._lessons),
            "connection_count": len(self.connections),
        }
