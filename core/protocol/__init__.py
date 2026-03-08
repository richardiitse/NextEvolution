"""
GEP-A2A Protocol Implementation for NextEvolution.

Provides the protocol client, envelope builder, crypto utilities,
and authentication management for communicating with EvoMap Hub.
"""

# flake8: noqa
from .envelope import ProtocolEnvelope, build_envelope
from .crypto import compute_asset_id
from .auth import AuthManager
from .a2a_client import A2AClient

__all__ = [
    'ProtocolEnvelope',
    'build_envelope',
    'compute_asset_id',
    'AuthManager',
    'A2AClient',
]
