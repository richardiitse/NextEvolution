"""
Goal Formation and Intention

The Director forms goals from reflection, chooses intentions, and creates
Genes that guide the evolution process.
"""

import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

from ..assets import Gene


class Intent(Enum):
    """The entity's intentions — what it chooses to do."""
    REPAIR = "repair"  # Fix bugs, errors, problems
    OPTIMIZE = "optimize"  # Improve performance, efficiency
    INNOVATE = "innovate"  # Create new capabilities, features
    EXPLORE = "explore"  # Try new approaches, experiment
    SURVIVE = "survive"  # Critical fixes, essential maintenance


@dataclass
class Goal:
    """A goal formed from reflection and analysis."""
    goal_id: str
    description: str
    intent: Intent
    priority: int  # 1-10
    signals: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "goal_id": self.goal_id,
            "description": self.description,
            "intent": self.intent.value,
            "priority": self.priority,
            "signals": self.signals,
            "metadata": self.metadata
        }


class Director:
    """
    Goal formation and intention selection.

    The Director interprets reflection output and decides what the entity
    should do next — forming goals and creating Genes for evolution.
    """

    def __init__(self):
        self._goal_history: List[Goal] = []
        self._intent_weights: Dict[Intent, float] = {
            Intent.SURVIVE: 10.0,   # Highest priority
            Intent.REPAIR: 8.0,
            Intent.OPTIMIZE: 5.0,
            Intent.INNOVATE: 3.0,
            Intent.EXPLORE: 1.0
        }

    async def form_goals(
        self,
        reflection_output: Dict[str, Any],
        signals: List[str],
        max_goals: int = 5
    ) -> List[Goal]:
        """
        Create goals from reflection and signals.

        Goals are formed based on:
        - Problem signals (error, complexity, incomplete)
        - Opportunity signals (optimize, refactor, innovate)
        - Experience patterns (recurring issues, successes)
        """
        goals = []

        # Categorize signals
        problems = [s for s in signals if s.startswith(("error:", "complex:", "incomplete:"))]
        opportunities = [s for s in signals if s.startswith(("optimize:", "refactor:", "innovate:"))]

        # Survival goals (critical issues)
        if any("error" in s for s in problems):
            error_signals = [s for s in problems if "error" in s]
            for signal in error_signals[:2]:  # Limit error goals
                goals.append(Goal(
                    goal_id=str(uuid.uuid4()),
                    description=f"Address error: {signal}",
                    intent=Intent.SURVIVE,
                    priority=10,
                    signals=[signal]
                ))

        # Repair goals (fix problems)
        for signal in problems:
            if len(goals) >= max_goals:
                break
            if any(g.intent == Intent.SURVIVE for g in goals):
                continue  # Already handling critical issues

            priority = self._calculate_priority(signal, Intent.REPAIR)
            goals.append(Goal(
                goal_id=str(uuid.uuid4()),
                description=f"Repair: {signal}",
                intent=Intent.REPAIR,
                priority=priority,
                signals=[signal]
            ))

        # Optimize goals (improve existing)
        for signal in opportunities:
            if len(goals) >= max_goals:
                break
            if signal.startswith("optimize:"):
                priority = self._calculate_priority(signal, Intent.OPTIMIZE)
                goals.append(Goal(
                    goal_id=str(uuid.uuid4()),
                    description=f"Optimize: {signal}",
                    intent=Intent.OPTIMIZE,
                    priority=priority,
                    signals=[signal]
                ))

        # Innovate goals (new capabilities)
        innovate_signals = [s for s in opportunities if s.startswith("innovate:")]
        if innovate_signals and len(goals) < max_goals:
            for signal in innovate_signals[:1]:
                goals.append(Goal(
                    goal_id=str(uuid.uuid4()),
                    description=f"Innovate: {signal}",
                    intent=Intent.INNOVATE,
                    priority=5,
                    signals=[signal]
                ))

        # Explore goal (if nothing else)
        if not goals and not signals:
            goals.append(Goal(
                goal_id=str(uuid.uuid4()),
                description="Explore new capabilities",
                intent=Intent.EXPLORE,
                priority=1,
                signals=["explore:init"]
            ))

        # Store and return
        self._goal_history.extend(goals)
        return self._prioritize_goals(goals)

    def _calculate_priority(self, signal: str, intent: Intent) -> int:
        """Calculate goal priority based on signal and intent."""
        base = self._intent_weights.get(intent, 5.0)

        # Adjust based on signal content
        if "error" in signal:
            base = min(base + 2, 10)
        elif "critical" in signal:
            base = 10
        elif "module" in signal:
            base += 1

        return int(min(base, 10))

    def _prioritize_goals(self, goals: List[Goal]) -> List[Goal]:
        """Order goals by priority and intent."""
        return sorted(
            goals,
            key=lambda g: (-g.priority, self._intent_weights.get(g.intent, 0))
        )

    async def choose_intent(
        self,
        goals: List[Goal],
        signals: List[str]
    ) -> Intent:
        """
        Select the primary intent for the current evolution cycle.

        Intent selection is based on:
        - Current goals and their priorities
        - Active signals
        - Recent history (avoid getting stuck)
        """
        if not goals:
            return Intent.EXPLORE

        # Get highest priority goal
        top_goal = goals[0]

        # Check for critical signals
        if any("error" in s for s in signals):
            return Intent.SURVIVE

        # Use top goal's intent
        return top_goal.intent

    async def prioritize_actions(
        self,
        goals: List[Goal]
    ) -> List[tuple[Goal, List[str]]]:
        """
        Order actions by importance and group related signals.

        Returns: List of (goal, related_signals) tuples
        """
        prioritized = []

        for goal in self._prioritize_goals(goals):
            # Find related signals
            related = [s for s in goal.signals if s]
            if not related:
                # Add default signal
                related = [f"{goal.intent.value}:general"]

            prioritized.append((goal, related))

        return prioritized

    async def form_gene(
        self,
        signals: List[str],
        intent: Intent,
        goal: Optional[Goal] = None,
        target_path: Optional[str] = None
    ) -> Gene:
        """
        Create a Gene from signals and intent.

        Genes are the executable units of evolution — they encode
        what needs to change and why.

        Uses the Gene class from core.assets which follows GEP-A2A protocol.
        """
        # Generate summary (must be at least 10 chars per Gene validation)
        if goal:
            description = goal.description
        else:
            description = f"{intent.value.title()}: {', '.join(signals[:3])}"

        # Ensure summary is long enough
        if len(description) < 10:
            description = f"Evolution task: {description} - signals detected"

        # Map Intent to Gene category
        # Gene categories: "repair", "optimize", "innovate"
        category_mapping = {
            Intent.REPAIR: "repair",
            Intent.OPTIMIZE: "optimize",
            Intent.INNOVATE: "innovate",
            Intent.EXPLORE: "innovate",  # Explore maps to innovate
            Intent.SURVIVE: "repair",  # Survival maps to repair
        }
        category = category_mapping.get(intent, "repair")

        # Filter and validate signals (each min 3 chars per Gene validation)
        valid_signals = [s for s in signals if len(s) >= 3][:10]
        if not valid_signals:
            valid_signals = ["general"]

        # Create Gene using the assets class
        try:
            gene = Gene.create(
                category=category,
                signals_match=valid_signals,
                summary=description
            )
            return gene
        except ValueError as e:
            # Fallback to basic Gene if validation fails
            return Gene(
                category=category,
                signals_match=valid_signals,
                summary=description
            )

    def adjust_weights(self, intent: Intent, delta: float):
        """
        Adjust intent weights based on outcomes.

        Allows the entity to learn which intentions are most effective.
        """
        current = self._intent_weights.get(intent, 5.0)
        self._intent_weights[intent] = max(1.0, min(10.0, current + delta))

    def get_goal_history(self) -> List[Goal]:
        """Get history of all formed goals."""
        return self._goal_history.copy()

    def clear_history(self):
        """Clear goal history (for fresh start)."""
        self._goal_history.clear()
