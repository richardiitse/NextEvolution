"""
Authentication Management for GEP-A2A Protocol

This module handles node secret management and authorization header generation
for authenticated requests to the A2A hub.
"""

from typing import Optional
import pathlib


# Persistent node secret storage path
_NODE_SECRET_PATH = pathlib.Path(".omc/evomap/node_secret")


class AuthManager:
    """
    Manages authentication state for A2A protocol communication.

    The AuthManager handles:
    - Extracting and storing node_secret from hello responses
    - Providing Authorization headers for authenticated requests
    - Persistent storage of credentials across sessions
    """

    def __init__(self):
        self._node_secret: Optional[str] = None
        self._load()

    def _load(self) -> None:
        """Load node secret from persistent storage if available."""
        if _NODE_SECRET_PATH.exists():
            self._node_secret = _NODE_SECRET_PATH.read_text().strip()

    def _save(self, secret: str) -> None:
        """Persist node secret to storage."""
        _NODE_SECRET_PATH.parent.mkdir(parents=True, exist_ok=True)
        _NODE_SECRET_PATH.write_text(secret)
        self._node_secret = secret

    def extract_and_store_secret(self, hello_response: dict) -> str:
        """
        Extract node_secret from hello response and store it persistently.

        Args:
            hello_response: Response dict from hello endpoint containing 'node_secret'

        Returns:
            str: The extracted node_secret

        Raises:
            KeyError: If node_secret is not present in the response
        """
        if "node_secret" not in hello_response:
            raise KeyError("node_secret not found in hello response")

        secret = hello_response["node_secret"]
        self._save(secret)
        return secret

    def get_auth_header(self) -> dict:
        """
        Get the Authorization header for authenticated requests.

        Returns:
            dict: Headers dict with 'Authorization: Bearer <secret>' if secret is set,
                  empty dict otherwise

        Raises:
            ValueError: If no node secret is available (not authenticated)
        """
        if not self._node_secret:
            raise ValueError(
                "No node secret available. Call hello() first or load credentials."
            )

        return {"Authorization": f"Bearer {self._node_secret}"}

    @property
    def is_authenticated(self) -> bool:
        """Check if authentication credentials are available."""
        return self._node_secret is not None

    @property
    def node_secret(self) -> Optional[str]:
        """Get the current node secret (or None if not set)."""
        return self._node_secret

    def clear(self) -> None:
        """Clear stored authentication credentials."""
        self._node_secret = None
        if _NODE_SECRET_PATH.exists():
            _NODE_SECRET_PATH.unlink()
