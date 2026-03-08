"""
Container Manager

Manages container lifecycle for agent isolation.
"""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .config import ContainerConfig, PlatformType, MountConfig
from .runner import ContainerRunner, create_runner

logger = logging.getLogger(__name__)


class ContainerManager:
    """Manages containerized agent execution."""

    def __init__(self, workspace: Path):
        """Initialize container manager.

        Args:
            workspace: Root workspace directory
        """
        self.workspace = workspace
        self._containers: Dict[str, ContainerRunner] = {}
        self._running = False

    async def start(self) -> None:
        """Start the container manager."""
        self._running = True
        logger.info("ContainerManager started")

    async def stop(self) -> None:
        """Stop all containers."""
        self._running = False

        # Stop all containers
        for container_id, runner in list(self._containers.items()):
            try:
                await runner.stop()
            except Exception as e:
                logger.error(f"Failed to stop container {container_id}: {e}")

        self._containers.clear()
        logger.info("ContainerManager stopped")

    async def create_container(
        self,
        name: str,
        config: Optional[ContainerConfig] = None,
    ) -> str:
        """Create and start a new container.

        Args:
            name: Container name
            config: Container configuration (auto-generated if None)

        Returns:
            Container ID
        """
        if config is None:
            config = self._default_config(name)

        runner = create_runner(config)
        container_id = await runner.start()

        self._containers[container_id] = runner
        return container_id

    async def remove_container(self, container_id: str) -> None:
        """Remove a container.

        Args:
            container_id: Container ID to remove
        """
        if container_id in self._containers:
            await self._containers[container_id].stop()
            del self._containers[container_id]

    async def execute_in_container(
        self,
        container_id: str,
        command: str,
    ) -> List[str]:
        """Execute a command in a container.

        Args:
            container_id: Container ID
            command: Command to execute

        Returns:
            Command output lines
        """
        if container_id not in self._containers:
            raise ValueError(f"Container {container_id} not found")

        runner = self._containers[container_id]
        output = []

        async for line in runner.execute(command):
            output.append(line)
            logger.debug(f"[{container_id[:8]}] {line}")

        return output

    async def run_agent(
        self,
        agent_name: str,
        code: str,
        timeout: int = 300,
    ) -> Dict[str, any]:
        """Run an agent in an isolated container.

        Args:
            agent_name: Name of the agent
            code: Python code to execute
            timeout: Execution timeout in seconds

        Returns:
            Execution result with output and status
        """
        # Create container
        container_id = await self.create_container(agent_name)

        try:
            # Write code to file
            await self.execute_in_container(
                container_id,
                f"cat > /workspace/agent.py << 'EOF'\n{code}\nEOF",
            )

            # Run the code
            output = []
            start_time = asyncio.get_event_loop().time()

            try:
                async for line in self._containers[container_id].execute(
                    f"timeout {timeout} python /workspace/agent.py"
                ):
                    output.append(line)

                duration = asyncio.get_event_loop().time() - start_time

                return {
                    "status": "success",
                    "output": "\n".join(output),
                    "duration": duration,
                    "container_id": container_id,
                }

            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e),
                    "output": "\n".join(output),
                    "container_id": container_id,
                }

        finally:
            # Clean up container
            await self.remove_container(container_id)

    def _default_config(self, name: str) -> ContainerConfig:
        """Generate default container configuration.

        Args:
            name: Container name

        Returns:
            Default configuration
        """
        return ContainerConfig(
            name=name,
            image="python:3.12-slim",
            platform=PlatformType.DOCKER,
            mounts=[
                MountConfig(
                    source=self.workspace,
                    target=Path("/workspace"),
                    read_only=False,
                ),
            ],
            environment={
                "PYTHONUNBUFFERED": "1",
                "TERM": "xterm-256color",
            },
        )

    async def get_status(self) -> Dict[str, any]:
        """Get manager status.

        Returns:
            Status dictionary
        """
        containers = []
        for container_id, runner in self._containers.items():
            containers.append({
                "id": container_id,
                "name": runner.config.name,
                "running": runner.is_running,
                "platform": runner.config.platform.value,
            })

        return {
            "running": self._running,
            "container_count": len(self._containers),
            "containers": containers,
        }

    def __repr__(self) -> str:
        """String representation."""
        return f"ContainerManager(containers={len(self._containers)})"
