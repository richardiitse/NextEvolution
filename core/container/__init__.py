"""
NextEvolution Container Module

Container isolation for running agents in isolated environments.
"""

from .manager import ContainerManager
from .config import ContainerConfig, PlatformType
from .runner import ContainerRunner

__all__ = [
    "ContainerManager",
    "ContainerConfig",
    "PlatformType",
    "ContainerRunner",
]
