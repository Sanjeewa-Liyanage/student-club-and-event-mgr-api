"""Database connectivity probe used by the health-check endpoint."""

from __future__ import annotations

import logging

from django.db import DatabaseError, connections

logger = logging.getLogger(__name__)


def is_database_available(alias: str = "default") -> bool:
    """Return True if a trivial query succeeds on the given connection."""
    try:
        with connections[alias].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        logger.warning("Database health check failed", exc_info=False)
        return False
    return True
