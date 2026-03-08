"""
Container Configuration

Configuration for containerized agent execution.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class PlatformType(Enum):
    """Supported container platforms."""
    DOCKER = "docker"
    PODMAN = "podman"
    APPLE_CONTAINER = "apple_container"
    WSL2 = "wsl2"


@dataclass
class MountConfig:
    """Filesystem mount configuration."""
    source: Path
    target: Path
    read_only: bool = False


@dataclass
class NetworkConfig:
    """Network configuration."""
    enabled: bool = True
    isolated: bool = True
    port_mappings: Dict[int, int] = field(default_factory=dict)


@dataclass
class ResourceConfig:
    """Resource limits."""
    memory_mb: Optional[int] = None
    cpu_cores: Optional[float] = None
    timeout_seconds: int = 300


@dataclass
class ContainerConfig:
    """Container configuration."""

    name: str
    image: str = "python:3.12-slim"
    platform: PlatformType = PlatformType.DOCKER
    command: List[str] = field(default_factory=list)

    # Environment
    environment: Dict[str, str] = field(default_factory=dict)

    # Filesystem
    mounts: List[MountConfig] = field(default_factory=list)
    work_dir: Path = Path("/workspace")

    # Network
    network: NetworkConfig = field(default_factory=NetworkConfig)

    # Resources
    resources: ResourceConfig = field(default_factory=ResourceConfig)

    # Lifecycle
    auto_remove: bool = True
    detach: bool = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "image": self.image,
            "platform": self.platform.value,
            "command": self.command,
            "environment": self.environment,
            "mounts": [
                {
                    "source": str(m.source),
                    "target": str(m.target),
                    "read_only": m.read_only,
                }
                for m in self.mounts
            ],
            "work_dir": str(self.work_dir),
            "network": {
                "enabled": self.network.enabled,
                "isolated": self.network.isolated,
                "port_mappings": self.network.port_mappings,
            },
            "resources": {
                "memory_mb": self.resources.memory_mb,
                "cpu_cores": self.resources.cpu_cores,
                "timeout_seconds": self.resources.timeout_seconds,
            },
            "auto_remove": self.auto_remove,
            "detach": self.detach,
        }
