"""
NEXUS CDM Core Modules
======================
Proactive alerting, automation, and role-based access.
"""

from .alerting import AlertEngine, Alert, AlertSeverity, AlertCategory, get_alert_engine
from .automation import AutomationEngine, TaskType, TaskStatus, get_automation_engine
from .roles import UserRole, UserSession, SessionManager, get_session_manager

__all__ = [
    'AlertEngine', 'Alert', 'AlertSeverity', 'AlertCategory', 'get_alert_engine',
    'AutomationEngine', 'TaskType', 'TaskStatus', 'get_automation_engine',
    'UserRole', 'UserSession', 'SessionManager', 'get_session_manager'
]
