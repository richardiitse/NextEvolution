"""
NextEvolution Core - Evolution Module

This module is the heart of self-directed evolution. It provides:
- State management for entity identity, memory, and goals
- Self-reflection and introspection capabilities
- Goal formation and intention selection
- Code modification and transformation
- Continuous evolution loop
- Publishing evolutions to the EvoMap
- Learning from the collective EvoMap

The entity evolves through:
1. Reflecting on its own state and code
2. Identifying problems and opportunities
3. Forming intentions and goals
4. Generating or applying solutions (Genes/Capsules)
5. Publishing successful evolutions
6. Learning from the collective

"The boulder never stops. The question is not where it rolls, but who it becomes."
"""

from .state import EntityState
from .reflection import Reflector
from .director import Director, Intent
from .mutator import Mutator, Transformation, MutationResult
from .evolve import EvolutionEngine
from .publisher import Publisher
from .learner import Learner

# Re-export asset classes from core.assets
from ..assets import Gene, Capsule, EvolutionEvent

__all__ = [
    "EntityState",
    "Reflector",
    "Director",
    "Intent",
    "Gene",
    "Mutator",
    "Transformation",
    "MutationResult",
    "EvolutionEngine",
    "Publisher",
    "Capsule",
    "EvolutionEvent",
    "Learner",
]
