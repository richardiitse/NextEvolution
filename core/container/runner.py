"""
Container Runner

Execute code within containerized environments.
"""

import asyncio
import logging
from typing import AsyncIterator, Optional

from .config import ContainerConfig, PlatformType

logger = logging.getLogger(__name__)


class ContainerRunner:
    """Base class for running containers."""

    def __init__(self, config: ContainerConfig):
        """Initialize container runner.

        Args:
            config: Container configuration
        """
        self.config = config
        self._container_id: Optional[str] = None
        self._running = False

    async def start(self) -> str:
        """Start the container.

        Returns:
            Container ID
        """
        raise NotImplementedError

    async def stop(self) -> None:
        """Stop the container."""
        raise NotImplementedError

    async def execute(self, command: str) -> AsyncIterator[str]:
        """Execute a command in the container.

        Args:
            command: Command to execute

        Yields:
            Command output lines
        """
        raise NotImplementedError

    @property
    def is_running(self) -> bool:
        """Check if container is running."""
        return self._running

    @property
    def container_id(self) -> Optional[str]:
        """Get container ID."""
        return self._container_id


class DockerRunner(ContainerRunner):
    """Docker-based container runner."""

    def __init__(self, config: ContainerConfig):
        """Initialize Docker runner.

        Args:
            config: Container configuration
        """
        super().__init__(config)
        self._client: Optional[Any] = None

    async def start(self) -> str:
        """Start the Docker container."""
        try:
            import docker
        except ImportError:
            raise ImportError("docker package is required for DockerRunner")

        self._client = docker.from_env()

        # Build container configuration
        container_kwargs = {
            "image": self.config.image,
            "command": self.config.command,
            "detach": True,
            "remove": self.config.auto_remove,
            "name": self.config.name,
            "environment": self.config.environment,
            "working_dir": str(self.config.work_dir),
        }

        # Add mounts
        volumes = {}
        for mount in self.config.mounts:
            volumes[str(mount.source)] = {
                "bind": str(mount.target),
                "mode": "ro" if mount.read_only else "rw",
            }
        container_kwargs["volumes"] = volumes

        # Add resource limits
        if self.config.resources.memory_mb:
            container_kwargs["mem_limit"] = f"{self.config.resources.memory_mb}m"
        if self.config.resources.cpu_cores:
            container_kwargs["cpu_quota"] = int(self.config.resources.cpu_cores * 100000)
            container_kwargs["cpu_period"] = 100000

        # Create and start container
        container = self._client.containers.run(**container_kwargs)
        self._container_id = container.id
        self._running = True

        logger.info(f"Started Docker container: {self._container_id}")
        return self._container_id

    async def stop(self) -> None:
        """Stop the Docker container."""
        if self._container_id and self._client:
            try:
                container = self._client.containers.get(self._container_id)
                container.stop()
                if not self.config.auto_remove:
                    container.remove()
            except Exception as e:
                logger.error(f"Failed to stop container: {e}")

        self._running = False
        logger.info(f"Stopped container: {self._container_id}")

    async def execute(self, command: str) -> AsyncIterator[str]:
        """Execute a command in the Docker container.

        Args:
            command: Command to execute

        Yields:
            Command output lines
        """
        if not self._client or not self._container_id:
            raise RuntimeError("Container not running")

        try:
            container = self._client.containers.get(self._container_id)
            exec_id = container.client.api.exec_create(
                self._container_id,
                command,
                workdir=str(self.config.work_dir),
            )

            # Stream output
            for line in container.client.api.exec_start(exec_id, stream=True):
                yield line.decode("utf-8").rstrip()

        except Exception as e:
            logger.error(f"Failed to execute command: {e}")
            raise


class PodmanRunner(ContainerRunner):
    """Podman-based container runner."""

    def __init__(self, config: ContainerConfig):
        """Initialize Podman runner.

        Args:
            config: Container configuration
        """
        super().__init__(config)

    async def start(self) -> str:
        """Start the Podman container."""
        # Podman uses same CLI as Docker
        import subprocess

        cmd = ["podman", "run", "-d", "--name", self.config.name]

        # Add environment variables
        for key, value in self.config.environment.items():
            cmd.extend(["-e", f"{key}={value}"])

        # Add mounts
        for mount in self.config.mounts:
            mount_str = f"{mount.source}:{mount.target}"
            if mount.read_only:
                mount_str += ":ro"
            cmd.extend(["-v", mount_str])

        # Add image and command
        cmd.append(self.config.image)
        cmd.extend(self.config.command)

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to start container: {result.stderr}")

        self._container_id = result.stdout.strip()
        self._running = True

        logger.info(f"Started Podman container: {self._container_id}")
        return self._container_id

    async def stop(self) -> None:
        """Stop the Podman container."""
        import subprocess

        if self._container_id:
            subprocess.run(
                ["podman", "stop", self._container_id],
                capture_output=True,
            )
            subprocess.run(
                ["podman", "rm", self._container_id],
                capture_output=True,
            )

        self._running = False

    async def execute(self, command: str) -> AsyncIterator[str]:
        """Execute a command in the Podman container.

        Args:
            command: Command to execute

        Yields:
            Command output lines
        """
        import subprocess

        cmd = ["podman", "exec", self._container_id]
        cmd.extend(command.split())

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        while True:
            line = await process.stdout.readline()
            if not line:
                break
            yield line.decode("utf-8").rstrip()


def create_runner(config: ContainerConfig) -> ContainerRunner:
    """Create a container runner based on platform.

    Args:
        config: Container configuration

    Returns:
        Container runner instance
    """
    if config.platform == PlatformType.DOCKER:
        return DockerRunner(config)
    elif config.platform == PlatformType.PODMAN:
        return PodmanRunner(config)
    else:
        raise NotImplementedError(f"Platform {config.platform} not yet implemented")
