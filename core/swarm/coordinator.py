"""
Coordinator

Handles task distribution, conflict resolution, and swarm coordination.
"""

import asyncio
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, TYPE_CHECKING
import logging

from .agent import Agent, AgentState

if TYPE_CHECKING:
    from .swarm import Swarm

logger = logging.getLogger(__name__)


class CoordinationStrategy(Enum):
    """Coordination strategies for task distribution."""
    ROUND_ROBIN = "round_robin"
    PRIORITY_BASED = "priority_based"
    CAPABILITY_MATCH = "capability_match"
    LEAST_LOADED = "least_loaded"


@dataclass
class CoordinatorConfig:
    """Coordinator configuration."""
    strategy: CoordinationStrategy = CoordinationStrategy.CAPABILITY_MATCH
    conflict_resolution: str = "priority"  # "priority", "vote", "consensus"
    max_retries: int = 3
    retry_delay: float = 1.0


class Coordinator:
    """Coordinates agent activities in the swarm."""

    def __init__(self, config: CoordinatorConfig):
        """Initialize coordinator.

        Args:
            config: Coordinator configuration
        """
        self.config = config
        self._running = False
        self._round_robin_index = 0

        # Metrics
        self.metrics = {
            "tasks_coordinated": 0,
            "conflicts_resolved": 0,
            "retries_attempted": 0,
        }

    async def start(self) -> None:
        """Start the coordinator."""
        self._running = True
        logger.info("Coordinator started")

    async def stop(self) -> None:
        """Stop the coordinator."""
        self._running = False
        logger.info("Coordinator stopped")

    async def coordinate(self, swarm: "Swarm") -> None:
        """Perform coordination cycle.

        Args:
            swarm: Swarm to coordinate
        """
        if not self._running:
            return

        # Check for conflicts
        await self._resolve_conflicts(swarm)

        # Auto-scale if needed
        if swarm.config.auto_scale:
            await self._auto_scale(swarm)

        # Update metrics
        self.metrics["tasks_coordinated"] += len(swarm._active_tasks)

    async def _resolve_conflicts(self, swarm: "Swarm") -> None:
        """Detect and resolve conflicts.

        Args:
            swarm: Swarm to check for conflicts
        """
        # Simple conflict detection: multiple agents working on similar tasks
        active_tasks = list(swarm._active_tasks.values())

        for i, task1 in enumerate(active_tasks):
            for task2 in active_tasks[i + 1:]:
                if self._are_conflicting(task1, task2):
                    await self._resolve_task_conflict(swarm, task1, task2)

    def _are_conflicting(self, task1, task2) -> bool:
        """Check if two tasks conflict.

        Args:
            task1: First task
            task2: Second task

        Returns:
            True if tasks conflict
        """
        # Simple heuristic: similar descriptions
        words1 = set(task1.description.lower().split())
        words2 = set(task2.description.lower().split())

        overlap = len(words1 & words2) / max(len(words1 | words2), 1)

        return overlap > 0.5  # More than 50% word overlap

    async def _resolve_task_conflict(
        self,
        swarm: "Swarm",
        task1,
        task2,
    ) -> None:
        """Resolve a conflict between two tasks.

        Args:
            swarm: Containing swarm
            task1: First conflicting task
            task2: Second conflicting task
        """
        self.metrics["conflicts_resolved"] += 1

        if self.config.conflict_resolution == "priority":
            # Higher priority wins
            if task1.priority >= task2.priority:
                task2.status = "cancelled"
            else:
                task1.status = "cancelled"

        logger.info(f"Resolved conflict between {task1.id} and {task2.id}")

    async def _auto_scale(self, swarm: "Swarm") -> None:
        """Auto-scale agent count based on load.

        Args:
            swarm: Swarm to scale
        """
        # Count idle agents
        idle_count = sum(
            1 for agent in swarm.agents.values()
            if agent.state == AgentState.IDLE
        )

        # Scale down if too many idle
        if idle_count > swarm.config.min_idle_agents + 2:
            # Remove an idle agent
            for agent in swarm.agents.values():
                if agent.state == AgentState.IDLE and len(swarm.agents) > 1:
                    await swarm.remove_agent(agent.id)
                    break

        # Scale up if too many pending tasks
        elif len(swarm._pending_tasks) > idle_count + 3:
            if len(swarm.agents) < swarm.config.max_agents:
                # Add a new worker agent
                from .agent import AgentConfig, AgentRole
                config = AgentConfig(
                    name=f"auto_agent_{len(swarm.agents)}",
                    role=AgentRole.WORKER,
                )
                await swarm.add_agent(config)

    async def select_agent(
        self,
        swarm: "Swarm",
        task,
    ) -> Optional[Agent]:
        """Select an agent for a task based on strategy.

        Args:
            swarm: Swarm to select from
            task: Task to assign

        Returns:
            Selected agent or None
        """
        strategy = self.config.strategy
        available_agents = [
            agent for agent in swarm.agents.values()
            if agent.can_handle(task)
        ]

        if not available_agents:
            return None

        if strategy == CoordinationStrategy.ROUND_ROBIN:
            agent = available_agents[
                self._round_robin_index % len(available_agents)
            ]
            self._round_robin_index += 1
            return agent

        elif strategy == CoordinationStrategy.PRIORITY_BASED:
            # Select agent with best performance
            return max(
                available_agents,
                key=lambda a: a.stats["tasks_completed"],
            )

        elif strategy == CoordinationStrategy.CAPABILITY_MATCH:
            # Find best capability match
            return max(
                available_agents,
                key=lambda a: len(a.config.capabilities),
            )

        elif strategy == CoordinationStrategy.LEAST_LOADED:
            # Select agent with fewest tasks
            return min(
                available_agents,
                key=lambda a: len(a._current_tasks),
            )

        return available_agents[0]

    def get_metrics(self) -> Dict[str, Any]:
        """Get coordinator metrics.

        Returns:
            Metrics dictionary
        """
        return self.metrics.copy()
