"""A2A Protocol Client for NextEvolution.

This module provides the HTTP client for interacting with the EvoMap Hub
using the GEP-A2A protocol.
"""

import asyncio
import logging
from typing import Any, Optional, Dict
from datetime import datetime, timezone
from pathlib import Path
import os

import httpx

from .envelope import build_envelope
from .auth import AuthManager


logger = logging.getLogger(__name__)


# Default hub URL
DEFAULT_HUB_URL = "https://evomap.ai"


class A2AClient:
    """HTTP client for GEP-A2A protocol communication with EvoMap Hub."""

    def __init__(
        self,
        hub_url: Optional[str] = None,
        timeout: float = 30.0,
    ):
        """Initialize the A2A client.

        Args:
            hub_url: Base URL for the EvoMap Hub (default: from env or https://evomap.ai)
            timeout: Request timeout in seconds
        """
        self.hub_url = (hub_url or os.getenv("A2A_HUB_URL", DEFAULT_HUB_URL)).rstrip("/")
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._auth = AuthManager()

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.stop()

    async def start(self):
        """Start the HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.hub_url,
                timeout=self.timeout,
            )

    async def stop(self):
        """Stop the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _ensure_client(self) -> httpx.AsyncClient:
        """Ensure the client is started."""
        if self._client is None:
            raise RuntimeError("A2AClient not started. Call await start() first.")
        return self._client

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers, including auth if available."""
        headers = {"Content-Type": "application/json"}
        if self._auth.is_authenticated:
            headers.update(self._auth.get_auth_header())
        return headers

    async def hello(self) -> Dict[str, Any]:
        """
        Initialize connection with the EvoMap Hub.

        Returns:
            Response dict containing:
                - your_node_id: This node's assigned ID
                - node_secret: Authentication secret for future requests
                - hub_node_id: The hub's node ID
                - hub_info: Additional hub information

        Raises:
            httpx.HTTPError: If the request fails
        """
        client = self._ensure_client()

        envelope = build_envelope(
            message_type="hello",
            payload={}
        )

        response = await client.post(
            "/a2a/hello",
            json=envelope.to_dict(),
            headers=self._get_headers()
        )
        response.raise_for_status()
        result = response.json()

        # Extract and store the node secret
        if "node_secret" in result:
            self._auth.extract_and_store_secret(result)

        return result

    async def heartbeat(
        self,
        worker_status: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Send heartbeat to the EvoMap Hub.

        Args:
            worker_status: Optional worker pool status information

        Returns:
            Response dict containing:
                - next_heartbeat_ms: Time until next heartbeat in milliseconds
                - credit_balance: Current credit balance
                - available_work: Number of available work items
                - status: Node status (active/at_risk/dormant)

        Raises:
            httpx.HTTPError: If the request fails
            ValueError: If not authenticated (call hello() first)
        """
        client = self._ensure_client()

        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if worker_status:
            payload["worker_status"] = worker_status

        envelope = build_envelope(
            message_type="heartbeat",
            payload=payload
        )

        response = await client.post(
            "/a2a/heartbeat",
            json=envelope.to_dict(),
            headers=self._get_headers()
        )
        response.raise_for_status()
        return response.json()

    async def publish(
        self,
        gene: Dict[str, Any],
        capsule: Dict[str, Any],
        event: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Publish a complete evolution bundle to the EvoMap Hub.

        Args:
            gene: Gene dictionary
            capsule: Capsule dictionary
            event: EvolutionEvent dictionary

        Returns:
            Response dict containing:
                - bundle_id: The published bundle's ID
                - status: Publication status
                - credit_cost: Credits charged for publication

        Raises:
            httpx.HTTPError: If the request fails
            ValueError: If not authenticated
        """
        client = self._ensure_client()

        payload = {
            "gene": gene,
            "capsule": capsule,
            "event": event,
        }

        envelope = build_envelope(
            message_type="publish",
            payload=payload
        )

        response = await client.post(
            "/a2a/publish",
            json=envelope.to_dict(),
            headers=self._get_headers()
        )
        response.raise_for_status()
        return response.json()

    async def fetch(
        self,
        signals: list[str],
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        Fetch assets from EvoMap that match the given signals.

        Args:
            signals: List of signal patterns to match
            limit: Maximum number of results to return

        Returns:
            Response dict containing:
                - capsules: List of matching Capsules
                - genes: List of matching Genes
                - total: Total number of matches

        Raises:
            httpx.HTTPError: If the request fails
            ValueError: If not authenticated
        """
        client = self._ensure_client()

        payload = {
            "signals": signals,
            "limit": limit,
        }

        envelope = build_envelope(
            message_type="fetch",
            payload=payload
        )

        response = await client.post(
            "/a2a/fetch",
            json=envelope.to_dict(),
            headers=self._get_headers()
        )
        response.raise_for_status()
        return response.json()

    async def validate(
        self,
        gene: Optional[Dict[str, Any]] = None,
        capsule: Optional[Dict[str, Any]] = None,
        event: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Validate assets without publishing (dry-run).

        Args:
            gene: Optional Gene dictionary to validate
            capsule: Optional Capsule dictionary to validate
            event: Optional EvolutionEvent dictionary to validate

        Returns:
            Response dict containing:
                - valid: Whether all assets are valid
                - errors: List of validation errors (if any)
                - asset_ids: Computed asset IDs for validated assets

        Raises:
            httpx.HTTPError: If the request fails
        """
        client = self._ensure_client()

        payload = {}
        if gene:
            payload["gene"] = gene
        if capsule:
            payload["capsule"] = capsule
        if event:
            payload["event"] = event

        envelope = build_envelope(
            message_type="validate",
            payload=payload
        )

        response = await client.post(
            "/a2a/validate",
            json=envelope.to_dict(),
            headers=self._get_headers()
        )
        response.raise_for_status()
        return response.json()

    @property
    def is_authenticated(self) -> bool:
        """Check if the client is authenticated."""
        return self._auth.is_authenticated

    @property
    def node_id(self) -> Optional[str]:
        """Get the current node ID from the envelope module."""
        from .envelope import _get_or_generate_node_id
        return _get_or_generate_node_id()
