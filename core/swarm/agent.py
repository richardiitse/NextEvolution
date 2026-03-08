"""
Agent

Individual AI agent with state, capabilities, and task execution.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import uuid
import logging

logger = logging.getLogger(__name__)


class AgentState(Enum):
    """Agent lifecycle states."""
    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    ERROR = "error"
    DONE = "done"


class AgentRole(Enum):
    """Agent roles in swarm."""
    WORKER = "worker"           # Standard task executor
    SPECIALIST = "specialist"   # Domain expert
    COORDINATOR = "coordinator" # Task coordinator
    OBSERVER = "observer"       # Monitoring only
    CRITIC = "critic"           # Quality reviewer


@dataclass
class Task:
    """Task definition for agents."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    context: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    deadline: Optional[datetime] = None
    dependencies: List[str] = field(default_factory=list)
    status: str = "pending"
    result: Optional[Any] = None
    error: Optional[str] = None


@dataclass
class AgentConfig:
    """Agent configuration."""
    name: str
    role: AgentRole = AgentRole.WORKER
    capabilities: List[str] = field(default_factory=list)
    max_concurrent_tasks: int = 1
    timeout: int = 300  # seconds


class Agent:
    """Individual AI agent in the swarm."""

    def __init__(self, config: AgentConfig):
        """Initialize agent.

        Args:
            config: Agent configuration
        """
        self.id = str(uuid.uuid4())
        self.config = config
        self.state = AgentState.IDLE

        # Task management
        self._current_tasks: Dict[str, Task] = {}
        self._completed_tasks: List[Task] = []
        self._task_queue: asyncio.Queue[Task] = asyncio.Queue()

        # Worker task
        self._worker_task: Optional[asyncio.Task] = None
        self._running = False

        # Stats
        self.stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_duration": 0.0,
        }

    async def start(self) -> None:
        """Start the agent."""
        if self._running:
            return

        self._running = True
        self._worker_task = asyncio.create_task(self._work_loop())
        logger.info(f"Agent {self.config.name} started")

    async def stop(self) -> None:
        """Stop the agent."""
        self._running = False

        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

        logger.info(f"Agent {self.config.name} stopped")

    async def assign_task(self, task: Task) -> bool:
        """Assign a task to this agent.

        Args:
            task: Task to assign

        Returns:
            True if task was accepted
        """
        if len(self._current_tasks) >= self.config.max_concurrent_tasks:
            return False

        await self._task_queue.put(task)
        return True

    async def get_status(self) -> Dict[str, Any]:
        """Get agent status.

        Returns:
            Status dictionary
        """
        return {
            "id": self.id,
            "name": self.config.name,
            "role": self.config.role.value,
            "state": self.state.value,
            "current_tasks": len(self._current_tasks),
            "queued_tasks": self._task_queue.qsize(),
            "stats": self.stats,
        }

    async def _work_loop(self) -> None:
        """Main worker loop."""
        while self._running:
            try:
                # Wait for task or timeout
                task = await asyncio.wait_for(
                    self._task_queue.get(),
                    timeout=1.0
                )

                await self._execute_task(task)

            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in work loop: {e}")
                self.state = AgentState.ERROR

    async def _execute_task(self, task: Task) -> None:
        """Execute a single task.

        Args:
            task: Task to execute
        """
        self.state = AgentState.WORKING
        self._current_tasks[task.id] = task
        task.status = "running"

        start_time = datetime.now()

        try:
            # Execute with timeout
            result = await asyncio.wait_for(
                self._process_task(task),
                timeout=self.config.timeout
            )

            task.result = result
            task.status = "completed"
            self.stats["tasks_completed"] += 1

        except asyncio.TimeoutError:
            task.status = "failed"
            task.error = "Timeout"
            self.stats["tasks_failed"] += 1
            logger.warning(f"Task {task.id} timed out")

        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            self.stats["tasks_failed"] += 1
            logger.error(f"Task {task.id} failed: {e}")

        finally:
            duration = (datetime.now() - start_time).total_seconds()
            self.stats["total_duration"] += duration
            self._completed_tasks.append(task)
            del self._current_tasks[task.id]
            self.state = AgentState.IDLE

    async def _process_task(self, task: Task) -> Any:
        """Process a task (override in subclasses).

        Args:
            task: Task to process

        Returns:
            Task result
        """
        # Default implementation: echo the description
        await asyncio.sleep(0.1)  # Simulate work
        return f"Processed: {task.description}"

    def can_handle(self, task: Task) -> bool:
        """Check if agent can handle a task.

        Args:
            task: Task to check

        Returns:
            True if agent can handle the task
        """
        # Check if at capacity
        if len(self._current_tasks) >= self.config.max_concurrent_tasks:
            return False

        # Check capabilities
        if self.config.capabilities:
            # Simple keyword matching
            for capability in self.config.capabilities:
                if capability.lower() in task.description.lower():
                    return True
            return False

        return True

    def __repr__(self) -> str:
        """String representation."""
        return f"Agent(id={self.id[:8]}..., name={self.config.name}, state={self.state.value})"
