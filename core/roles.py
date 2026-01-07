"""
NEXUS CDM Role-Based Access and Views
======================================
Different stakeholder personas with tailored views.

This addresses: "enable intelligent collaboration between CTT, CRAs, and sites"
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Optional, Set
import sys



class UserRole(Enum):
    """User roles aligned with problem statement stakeholders"""
    CTT = "Clinical Trial Team"           # Executive/portfolio view
    CRA = "Clinical Research Associate"   # Site monitoring view
    DM = "Data Manager"                   # Data quality/query view
    MM = "Medical Monitor"                # Safety/SAE view
    SITE = "Investigational Site"         # Site self-service view
    REGULATORY = "Regulatory Affairs"     # Compliance view


@dataclass
class RolePermissions:
    """Permissions for each role"""
    can_view_all_studies: bool = False
    can_view_all_sites: bool = False
    can_view_patient_data: bool = False
    can_view_safety_data: bool = False
    can_generate_queries: bool = False
    can_resolve_queries: bool = False
    can_acknowledge_alerts: bool = False
    can_generate_reports: bool = False
    can_export_data: bool = False
    can_modify_thresholds: bool = False
    assigned_studies: List[str] = None
    assigned_sites: List[str] = None


class RoleConfiguration:
    """Configuration for role-based access"""

    ROLE_PERMISSIONS = {
        UserRole.CTT: RolePermissions(
            can_view_all_studies=True,
            can_view_all_sites=True,
            can_view_patient_data=False,  # Aggregated only
            can_view_safety_data=True,
            can_generate_queries=False,
            can_resolve_queries=False,
            can_acknowledge_alerts=True,
            can_generate_reports=True,
            can_export_data=True,
            can_modify_thresholds=True
        ),
        UserRole.CRA: RolePermissions(
            can_view_all_studies=False,  # Only assigned studies
            can_view_all_sites=False,    # Only assigned sites
            can_view_patient_data=True,
            can_view_safety_data=True,
            can_generate_queries=True,
            can_resolve_queries=False,   # Site resolves
            can_acknowledge_alerts=True,
            can_generate_reports=True,
            can_export_data=True,
            can_modify_thresholds=False
        ),
        UserRole.DM: RolePermissions(
            can_view_all_studies=True,
            can_view_all_sites=True,
            can_view_patient_data=True,
            can_view_safety_data=False,  # MM handles safety
            can_generate_queries=True,
            can_resolve_queries=False,
            can_acknowledge_alerts=True,
            can_generate_reports=True,
            can_export_data=True,
            can_modify_thresholds=False
        ),
        UserRole.MM: RolePermissions(
            can_view_all_studies=True,
            can_view_all_sites=True,
            can_view_patient_data=True,
            can_view_safety_data=True,
            can_generate_queries=False,
            can_resolve_queries=False,
            can_acknowledge_alerts=True,
            can_generate_reports=True,
            can_export_data=True,
            can_modify_thresholds=False
        ),
        UserRole.SITE: RolePermissions(
            can_view_all_studies=False,
            can_view_all_sites=False,   # Own site only
            can_view_patient_data=True,
            can_view_safety_data=True,
            can_generate_queries=False,
            can_resolve_queries=True,   # Can respond to queries
            can_acknowledge_alerts=False,
            can_generate_reports=False,
            can_export_data=False,
            can_modify_thresholds=False
        ),
        UserRole.REGULATORY: RolePermissions(
            can_view_all_studies=True,
            can_view_all_sites=True,
            can_view_patient_data=False,
            can_view_safety_data=True,
            can_generate_queries=False,
            can_resolve_queries=False,
            can_acknowledge_alerts=True,
            can_generate_reports=True,
            can_export_data=True,
            can_modify_thresholds=False
        )
    }

    # Dashboard widgets per role
    ROLE_WIDGETS = {
        UserRole.CTT: [
            "portfolio_overview",
            "study_comparison",
            "risk_heatmap",
            "enrollment_trends",
            "executive_alerts",
            "regulatory_timeline"
        ],
        UserRole.CRA: [
            "my_sites_overview",
            "site_risk_scores",
            "upcoming_visits",
            "query_aging",
            "action_items",
            "site_comparison"
        ],
        UserRole.DM: [
            "query_dashboard",
            "data_completeness",
            "edit_check_failures",
            "coding_status",
            "lock_readiness",
            "automation_queue"
        ],
        UserRole.MM: [
            "safety_dashboard",
            "sae_reconciliation",
            "signal_detection",
            "coding_review",
            "protocol_deviations",
            "safety_alerts"
        ],
        UserRole.SITE: [
            "my_performance",
            "my_queries",
            "my_patients",
            "action_items",
            "training_reminders",
            "contact_sponsor"
        ],
        UserRole.REGULATORY: [
            "compliance_overview",
            "submission_timeline",
            "audit_readiness",
            "essential_documents",
            "inspection_prep",
            "regulatory_alerts"
        ]
    }

    # AI assistant prompts per role
    ROLE_AI_PROMPTS = {
        UserRole.CTT: """You are assisting a Clinical Trial Team member who needs portfolio-level insights.
Focus on: executive summaries, cross-study comparisons, risk trends, and strategic recommendations.
Avoid: patient-level details, individual site issues (unless escalated).
Language: Executive-friendly, quantified impact, strategic implications.""",

        UserRole.CRA: """You are assisting a Clinical Research Associate responsible for site monitoring.
Focus on: site performance, query resolution, monitoring visit preparation, site-specific issues.
Provide: actionable items, site comparisons, specific recommendations.
Language: Operational, site-focused, action-oriented.""",

        UserRole.DM: """You are assisting a Data Manager responsible for data quality.
Focus on: query management, data cleaning, edit checks, coding completion, lock readiness.
Provide: detailed data quality metrics, prioritized action lists, automation suggestions.
Language: Technical, data-focused, process-oriented.""",

        UserRole.MM: """You are assisting a Medical Monitor responsible for patient safety.
Focus on: SAE reconciliation, safety signals, protocol deviations, medical coding.
Provide: safety-prioritized insights, regulatory compliance status, urgent escalations.
Language: Clinical, safety-first, regulatory-aware.""",

        UserRole.SITE: """You are assisting an Investigational Site coordinator.
Focus on: their site's queries, their patients, their action items.
Provide: clear instructions, deadline reminders, performance feedback.
Language: Simple, clear, supportive, non-technical.""",

        UserRole.REGULATORY: """You are assisting a Regulatory Affairs specialist.
Focus on: submission readiness, compliance status, audit preparation, regulatory timelines.
Provide: compliance checklists, gap analysis, regulatory references.
Language: Regulatory-precise, reference-heavy, compliance-focused."""
    }


@dataclass
class UserSession:
    """User session with role and context"""
    user_id: str
    name: str
    role: UserRole
    permissions: RolePermissions
    assigned_studies: List[str]
    assigned_sites: List[str]
    preferences: Dict = None

    def can_view_study(self, study_name: str) -> bool:
        """Check if user can view a specific study"""
        if self.permissions.can_view_all_studies:
            return True
        return study_name in self.assigned_studies

    def can_view_site(self, study_name: str, site_id: str) -> bool:
        """Check if user can view a specific site"""
        if not self.can_view_study(study_name):
            return False
        if self.permissions.can_view_all_sites:
            return True
        return site_id in self.assigned_sites

    def get_widgets(self) -> List[str]:
        """Get dashboard widgets for this user's role"""
        return RoleConfiguration.ROLE_WIDGETS.get(self.role, [])

    def get_ai_prompt(self) -> str:
        """Get AI assistant prompt for this user's role"""
        return RoleConfiguration.ROLE_AI_PROMPTS.get(self.role, "")


class SessionManager:
    """Manages user sessions"""

    def __init__(self):
        self.sessions: Dict[str, UserSession] = {}

    def create_session(
        self,
        user_id: str,
        name: str,
        role: UserRole,
        assigned_studies: List[str] = None,
        assigned_sites: List[str] = None
    ) -> UserSession:
        """Create a new user session"""
        permissions = RoleConfiguration.ROLE_PERMISSIONS.get(
            role,
            RolePermissions()
        )

        session = UserSession(
            user_id=user_id,
            name=name,
            role=role,
            permissions=permissions,
            assigned_studies=assigned_studies or [],
            assigned_sites=assigned_sites or []
        )

        self.sessions[user_id] = session
        return session

    def get_session(self, user_id: str) -> Optional[UserSession]:
        """Get existing session"""
        return self.sessions.get(user_id)

    def get_demo_sessions(self) -> Dict[str, UserSession]:
        """Create demo sessions for each role"""
        demo_sessions = {}

        # CTT Executive
        demo_sessions['ctt_demo'] = self.create_session(
            user_id='ctt_demo',
            name='Sarah Chen (CTT Lead)',
            role=UserRole.CTT,
            assigned_studies=['Study 1', 'Study 10', 'Study 11', 'Study 13', 'Study 14', 'Study 15', 'Study 16']
        )

        # CRA
        demo_sessions['cra_demo'] = self.create_session(
            user_id='cra_demo',
            name='Michael Torres (CRA)',
            role=UserRole.CRA,
            assigned_studies=['Study 1', 'Study 11'],
            assigned_sites=['Site 101', 'Site 102', 'Site 155', 'Site 476']
        )

        # Data Manager
        demo_sessions['dm_demo'] = self.create_session(
            user_id='dm_demo',
            name='Jennifer Kim (Data Manager)',
            role=UserRole.DM,
            assigned_studies=['Study 1', 'Study 10', 'Study 11', 'Study 13', 'Study 14', 'Study 15', 'Study 16']
        )

        # Medical Monitor
        demo_sessions['mm_demo'] = self.create_session(
            user_id='mm_demo',
            name='Dr. Robert Singh (Medical Monitor)',
            role=UserRole.MM,
            assigned_studies=['Study 1', 'Study 10', 'Study 11', 'Study 13', 'Study 14', 'Study 15', 'Study 16']
        )

        # Site
        demo_sessions['site_demo'] = self.create_session(
            user_id='site_demo',
            name='Site 155 Coordinator',
            role=UserRole.SITE,
            assigned_studies=['Study 11'],
            assigned_sites=['Site 155']
        )

        # Regulatory
        demo_sessions['reg_demo'] = self.create_session(
            user_id='reg_demo',
            name='Amanda Wilson (Regulatory Affairs)',
            role=UserRole.REGULATORY,
            assigned_studies=['Study 1', 'Study 10', 'Study 11', 'Study 13', 'Study 14', 'Study 15', 'Study 16']
        )

        return demo_sessions


# Global session manager
_session_manager = None

def get_session_manager() -> SessionManager:
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
