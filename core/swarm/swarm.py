"""
Swarm

Container for managing multiple collaborating agents.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
import logging

from .agent import Agent, AgentConfig, AgentRole, Task
from .coordinator import Coordinator, CoordinatorConfig

logger = logging.getLogger(__name__)


@dataclass
class SwarmConfig:
    """Swarm configuration."""
    name: str
    max_agents: int = 10
    coordinator_config: Optional[CoordinatorConfig] = None
    auto_scale: bool = False
    min_idle_agents: int = 1


class Swarm:
    """Manages a collection of collaborating agents."""

    def __init__(self, config: SwarmConfig):
        """Initialize swarm.

        Args:
            config: Swarm configuration
        """
        self.id = str(hash(config.name))
        self.config = config
        self.agents: Dict[str, Agent] = {}

        # Coordinator
        coordinator_config = config.coordinator_config or CoordinatorConfig()
        self.coordinator = Coordinator(coordinator_config)

        # Task tracking
        self._pending_tasks: List[Task] = []
        self._active_tasks: Dict[str, Task] = {}
        self._completed_tasks: List[Task] = []

        # Control
        self._running = False
        self._coordinator_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the swarm."""
        if self._running:
            return

        self._running = True

        # Start coordinator
        await self.coordinator.start()

        # Start all agents
        for agent in self.agents.values():
            await agent.start()

        # Start coordination loop
        self._coordinator_task = asyncio.create_task(self._coordination_loop())

        logger.info(f"Swarm {self.config.name} started with {len(self.agents)} agents")

    async def stop(self) -> None:
        """Stop the swarm."""
        self._running = False

        # Stop coordinator
        await self.coordinator.stop()

        # Stop all agents
        for agent in self.agents.values():
            await agent.stop()

        # Cancel coordination task
        if self._coordinator_task:
            self._coordinator_task.cancel()
            try:
                await self._coordinator_task
            except asyncio.CancelledError:
                pass

        logger.info(f"Swarm {self.config.name} stopped")

    async def add_agent(self, config: AgentConfig) -> Agent:
        """Add an agent to the swarm.

        Args:
            config: Agent configuration

        Returns:
            Created agent instance
        """
        if len(self.agents) >= self.config.max_agents:
            raise ValueError(f"Swarm at max capacity ({self.config.max_agents})")

        agent = Agent(config)
        self.agents[agent.id] = agent

        if self._running:
            await agent.start()

        logger.info(f"Added agent {config.name} to swarm")
        return agent

    async def remove_agent(self, agent_id: str) -> None:
        """Remove an agent from the swarm.

        Args:
            agent_id: ID of agent to remove
        """
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")

        agent = self.agents[agent_id]
        await agent.stop()
        del self.agents[agent_id]

        logger.info(f"Removed agent {agent_id} from swarm")

    async def submit_task(self, task: Task) -> None:
        """Submit a task to the swarm.

        Args:
            task: Task to execute
        """
        self._pending_tasks.append(task)
        logger.info(f"Submitted task {task.id}: {task.description}")

    async def get_status(self) -> Dict[str, Any]:
        """Get swarm status.

        Returns:
            Status dictionary
        """
        agent_statuses = []
        for agent in self.agents.values():
            status = await agent.get_status()
            agent_statuses.append(status)

        return {
            "id": self.id,
            "name": self.config.name,
            "agent_count": len(self.agents),
            "pending_tasks": len(self._pending_tasks),
            "active_tasks": len(self._active_tasks),
            "completed_tasks": len(self._completed_tasks),
            "agents": agent_statuses,
        }

    async def _coordination_loop(self) -> None:
        """Main coordination loop."""
        while self._running:
            try:
                # Assign pending tasks
                await self._assign_tasks()

                # Check for completed tasks
                await self._check_completed_tasks()

                # Coordinator decision making
                await self.coordinator.coordinate(self)

                await asyncio.sleep(0.1)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in coordination loop: {e}")

    async def _assign_tasks(self) -> None:
        """Assign pending tasks to available agents."""
        if not self._pending_tasks:
            return

        # Sort by priority
        self._pending_tasks.sort(key=lambda t: t.priority, reverse=True)

        # Try to assign each task
        remaining_tasks = []
        for task in self._pending_tasks:
            assigned = False

            # Check dependencies
            if task.dependencies:
                dependencies_met = all(
                    dep_id in self._completed_tasks
                    for dep_id in task.dependencies
                )
                if not dependencies_met:
                    remaining_tasks.append(task)
                    continue

            # Find available agent
            for agent in self.agents.values():
                if agent.can_handle(task):
                    if await agent.assign_task(task):
                        self._active_tasks[task.id] = task
                        task.status = "assigned"
                        assigned = True
                        break

            if not assigned:
                remaining_tasks.append(task)

        self._pending_tasks = remaining_tasks

    async def _check_completed_tasks(self) -> None:
        """Check for completed tasks and move to history."""
        completed = []

        for task_id, task in self._active_tasks.items():
            if task.status in ("completed", "failed"):
                completed.append(task_id)
                self._completed_tasks.append(task)

        for task_id in completed:
            del self._active_tasks[task_id]

    def __repr__(self) -> str:
        """String representation."""
        return f"Swarm(id={self.id[:8]}..., name={self.config.name}, agents={len(self.agents)})"
