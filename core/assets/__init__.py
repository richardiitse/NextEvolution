"""
NextEvolution Assets Module

Defines the core asset structures for evolution operations:
- Gene: Reusable evolution patterns
- Capsule: Concrete applications of genes
- EvolutionEvent: Complete evolution operation records
- Bundle: Complete evolution packages
"""

from .gene import Gene
from .capsule import Capsule
from .event import EvolutionEvent
from .bundle import Bundle, BundleBuilder

__all__ = [
    'Gene',
    'Capsule',
    'EvolutionEvent',
    'Bundle',
    'BundleBuilder',
]

__version__ = "1.5.0"
