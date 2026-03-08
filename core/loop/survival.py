"""Survival Status Tracking for NextEvolution.

This module monitors the node's survival status based on credit balance
and activity levels from heartbeat responses.
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from ..protocol.client import GEPClient


logger = logging.getLogger(__name__)


class SurvivalStatus(Enum):
    """Node survival status categories."""

    ALIVE = "alive"
    AT_RISK = "at_risk"
    DORMANT = "dormant"


class SurvivalTracker:
    """Tracks and monitors the node's survival status.

    Survival status is determined by:
    - alive: credit_balance > 0 OR recent activity
    - at_risk: credit_balance low but > 0
    - dormant: credit_balance = 0 AND 30+ days inactive
    """

    DORMANT_THRESHOLD_DAYS = 30
    LOW_CREDIT_THRESHOLD = 10  # Credits below this are considered "at risk"

    def __init__(self, client: Optional[GEPClient] = None):
        """Initialize the survival tracker.

        Args:
            client: Optional GEP client for additional queries
        """
        self.client = client

        self._current_status = SurvivalStatus.ALIVE
        self._credit_balance = 0
        self._last_activity: Optional[datetime] = None
        self._status_changed_at = datetime.utcnow()

    @property
    def current_status(self) -> SurvivalStatus:
        """Get the current survival status."""
        return self._current_status

    @property
    def credit_balance(self) -> int:
        """Get the current credit balance."""
        return self._credit_balance

    @property
    def last_activity(self) -> Optional[datetime]:
        """Get the timestamp of last recorded activity."""
        return self._last_activity

    @property
    def status_duration(self) -> timedelta:
        """Get how long the current status has been active."""
        return datetime.utcnow() - self._status_changed_at

    def track_status(self, heartbeat_response: dict) -> SurvivalStatus:
        """Update survival status from heartbeat response.

        Args:
            heartbeat_response: Response dictionary from heartbeat containing:
                - credit_balance: Current credit balance
                - status: Server-provided status (active/at_risk/dormant)
                - timestamp: Optional activity timestamp

        Returns:
            The current SurvivalStatus after update
        """
        # Extract information from heartbeat response
        credit_balance = heartbeat_response.get('credit_balance', 0)
        server_status = heartbeat_response.get('status', 'active')
        timestamp = heartbeat_response.get('timestamp')

        # Update internal state
        old_status = self._current_status
        self._credit_balance = credit_balance

        if timestamp:
            try:
                self._last_activity = datetime.fromisoformat(
                    timestamp.replace('Z', '+00:00')
                )
            except (ValueError, AttributeError):
                pass

        # Determine new status
        new_status = self._determine_status(credit_balance, server_status)

        # Log status changes
        if new_status != old_status:
            logger.warning(
                f"Survival status changed: {old_status.value} -> {new_status.value} "
                f"(credits: {credit_balance})"
            )
            self._current_status = new_status
            self._status_changed_at = datetime.utcnow()

        return self._current_status

    def _determine_status(
        self,
        credit_balance: int,
        server_status: str,
    ) -> SurvivalStatus:
        """Determine survival status from credit balance and server status.

        Args:
            credit_balance: Current credit balance
            server_status: Status provided by server

        Returns:
            Determined SurvivalStatus
        """
        # Check for dormant status
        if credit_balance == 0:
            if self._is_dormant():
                return SurvivalStatus.DORMANT

        # Check for at_risk status
        if 0 < credit_balance <= self.LOW_CREDIT_THRESHOLD:
            return SurvivalStatus.AT_RISK

        # Default to alive
        return SurvivalStatus.ALIVE

    def _is_dormant(self) -> bool:
        """Check if node should be considered dormant.

        Returns:
            True if credit_balance is 0 AND 30+ days inactive
        """
        if self._last_activity is None:
            # No activity recorded, assume dormant if no credits
            return self._credit_balance == 0

        days_since_activity = (datetime.utcnow() - self._last_activity).days
        return days_since_activity >= self.DORMANT_THRESHOLD_DAYS

    def get_status(self) -> dict[str, any]:
        """Get comprehensive status information.

        Returns:
            Dictionary containing:
                - status: Current survival status (alive/at_risk/dormant)
                - credit_balance: Current credit balance
                - last_activity: Timestamp of last activity (if available)
                - days_inactive: Days since last activity (if available)
                - status_duration: How long current status has been active
        """
        result = {
            'status': self._current_status.value,
            'credit_balance': self._credit_balance,
            'status_duration_seconds': self.status_duration.total_seconds(),
        }

        if self._last_activity:
            result['last_activity'] = self._last_activity.isoformat()
            result['days_inactive'] = (
                datetime.utcnow() - self._last_activity
            ).days
        else:
            result['last_activity'] = None
            result['days_inactive'] = None

        return result

    def is_alive(self) -> bool:
        """Check if node is considered alive."""
        return self._current_status == SurvivalStatus.ALIVE

    def is_at_risk(self) -> bool:
        """Check if node is at risk (low credits)."""
        return self._current_status == SurvivalStatus.AT_RISK

    def is_dormant(self) -> bool:
        """Check if node is dormant (no credits and inactive)."""
        return self._current_status == SurvivalStatus.DORMANT

    def __str__(self) -> str:
        """String representation of survival status."""
        status_info = self.get_status()
        return (
            f"SurvivalTracker(status={status_info['status']}, "
            f"credits={status_info['credit_balance']}, "
            f"days_inactive={status_info['days_inactive']})"
        )
