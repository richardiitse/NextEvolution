"""
NextEvolution Swarm Module

Multi-agent collaboration system for complex task execution.
"""

from .agent import Agent, AgentState, AgentRole
from .swarm import Swarm, SwarmConfig
from .coordinator import Coordinator

__all__ = [
    "Agent",
    "AgentState",
    "AgentRole",
    "Swarm",
    "SwarmConfig",
    "Coordinator",
]
