"""Heartbeat Loop for NextEvolution.

This module implements the asynchronous heartbeat loop that maintains
connection with the GEP-A2A server and reports node status.
"""

import asyncio
import logging
from typing import Any, Optional
from datetime import datetime

from ..protocol.a2a_client import A2AClient


logger = logging.getLogger(__name__)


class HeartbeatLoop:
    """Asynchronous heartbeat loop for GEP-A2A protocol.

    Maintains periodic heartbeats to the server, tracking available work
    and node status. Respects the next_heartbeat_ms from server responses.
    """

    DEFAULT_INTERVAL_MS = 15 * 60 * 1000  # 15 minutes

    def __init__(
        self,
        client: A2AClient,
        worker_enabled: bool = False,
        default_interval_ms: int = DEFAULT_INTERVAL_MS,
    ):
        """Initialize the heartbeat loop.

        Args:
            client: A2AClient protocol client instance
            worker_enabled: Whether worker pool status should be included
            default_interval_ms: Default interval if server doesn't specify
        """
        self.client = client
        self.worker_enabled = worker_enabled
        self.default_interval_ms = default_interval_ms

        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

        # Track latest state
        self._available_work = 0
        self._last_heartbeat: Optional[datetime] = None
        self._next_heartbeat_ms = default_interval_ms

    @property
    def available_work(self) -> int:
        """Get the count of available work items from last heartbeat."""
        return self._available_work

    @property
    def last_heartbeat(self) -> Optional[datetime]:
        """Get the timestamp of the last successful heartbeat."""
        return self._last_heartbeat

    @property
    def is_running(self) -> bool:
        """Check if the heartbeat loop is currently running."""
        return self._running

    async def start(self):
        """Start the heartbeat loop.

        Creates an async task that sends periodic heartbeats.
        """
        if self._running:
            logger.warning("Heartbeat loop already running")
            return

        logger.info("Starting heartbeat loop")
        self._running = True
        self._stop_event.clear()
        self._task = asyncio.create_task(self._heartbeat_loop())

    async def stop(self):
        """Stop the heartbeat loop gracefully.

        Waits for the current heartbeat to complete before stopping.
        """
        if not self._running:
            return

        logger.info("Stopping heartbeat loop")
        self._running = False
        self._stop_event.set()

        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=5.0)
            except asyncio.TimeoutError:
                logger.warning("Heartbeat loop did not stop gracefully, cancelling")
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
            finally:
                self._task = None

    async def _heartbeat_loop(self):
        """Main heartbeat loop.

        Sends heartbeats at intervals specified by the server (next_heartbeat_ms),
        falling back to the default interval if not specified.
        """
        try:
            while self._running:
                try:
                    # Prepare worker status if enabled
                    worker_status = None
                    if self.worker_enabled:
                        worker_status = await self._get_worker_status()

                    # Send heartbeat
                    response = await self.client.heartbeat(
                        worker_status=worker_status,
                    )

                    # Update state from response
                    self._update_state(response)

                    logger.info(
                        f"Heartbeat sent: status={response.get('status')}, "
                        f"credits={response.get('credit_balance')}, "
                        f"available_work={self._available_work}"
                    )

                except Exception as e:
                    logger.error(f"Heartbeat failed: {e}")

                # Wait for next heartbeat interval
                interval_ms = response.get('next_heartbeat_ms', self.default_interval_ms)
                self._next_heartbeat_ms = interval_ms
                interval_sec = interval_ms / 1000.0

                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(),
                        timeout=interval_sec,
                    )
                    # Stop event was set
                    break
                except asyncio.TimeoutError:
                    # Interval elapsed, continue loop
                    continue

        except asyncio.CancelledError:
            logger.info("Heartbeat loop cancelled")
            raise
        finally:
            logger.info("Heartbeat loop stopped")

    async def _get_worker_status(self) -> dict[str, Any]:
        """Get current worker pool status.

        Returns:
            Dictionary with worker status information
        """
        # This is a placeholder - actual implementation would query the worker pool
        return {
            'status': 'active',
            'capacity': 10,
            'active_tasks': 0,
        }

    def _update_state(self, response: dict[str, Any]):
        """Update internal state from heartbeat response.

        Args:
            response: Heartbeat response dictionary
        """
        self._last_heartbeat = datetime.utcnow()
        self._available_work = response.get('available_work', 0)

        # Update next heartbeat interval if specified
        if 'next_heartbeat_ms' in response:
            self._next_heartbeat_ms = response['next_heartbeat_ms']

    async def send_once(self) -> dict[str, Any]:
        """Send a single heartbeat without starting the loop.

        Useful for initial connection testing or manual heartbeats.

        Returns:
            Heartbeat response dictionary
        """
        worker_status = None
        if self.worker_enabled:
            worker_status = await self._get_worker_status()

        response = await self.client.heartbeat(
            worker_status=worker_status,
        )

        self._update_state(response)
        return response
