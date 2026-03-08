"""GEP-A2A Protocol Client for NextEvolution.

This module provides the HTTP client for interacting with the GEP-A2A protocol endpoints.
"""

import asyncio
from typing import Any, Optional
from datetime import datetime

import httpx


class GEPClient:
    """HTTP client for GEP-A2A protocol communication.

    This class is aliased as A2AClient for backward compatibility.
    """
    """HTTP client for GEP-A2A protocol communication."""

    def __init__(
        self,
        base_url: str,
        node_id: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        """Initialize the GEP client.

        Args:
            base_url: Base URL for the GEP-A2A server (e.g., https://api.example.com)
            node_id: Unique identifier for this node
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.node_id = node_id
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._headers = {}
        if api_key:
            self._headers['Authorization'] = f'Bearer {api_key}'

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
                base_url=self.base_url,
                headers=self._headers,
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
            raise RuntimeError("GEPClient not started. Call await start() or use async context manager.")
        return self._client

    async def send_heartbeat(
        self,
        worker_status: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Send heartbeat to the GEP-A2A server.

        Args:
            worker_status: Optional worker pool status information

        Returns:
            Response dictionary containing:
                - next_heartbeat_ms: Time until next heartbeat in milliseconds
                - credit_balance: Current credit balance
                - available_work: Number of available work items
                - status: Node status (active/at_risk/dormant)
        """
        client = self._ensure_client()

        payload = {
            'node_id': self.node_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
        }

        if worker_status:
            payload['worker_status'] = worker_status

        response = await client.post('/a2a/heartbeat', json=payload)
        response.raise_for_status()
        return response.json()

    async def claim_work(self, bundle_id: str) -> dict[str, Any]:
        """Claim a work bundle.

        Args:
            bundle_id: ID of the bundle to claim

        Returns:
            Claim response with bundle details
        """
        client = self._ensure_client()

        payload = {
            'node_id': self.node_id,
            'bundle_id': bundle_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
        }

        response = await client.post('/a2a/work/claim', json=payload)
        response.raise_for_status()
        return response.json()

    async def submit_result(
        self,
        bundle_id: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        """Submit work result.

        Args:
            bundle_id: ID of the completed bundle
            result: Result data

        Returns:
            Submission response
        """
        client = self._ensure_client()

        payload = {
            'node_id': self.node_id,
            'bundle_id': bundle_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'result': result,
        }

        response = await client.post('/a2a/work/result', json=payload)
        response.raise_for_status()
        return response.json()

# Add alias at the end of client.py
A2AClient = GEPClient

