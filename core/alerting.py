"""
NEXUS CDM Proactive Alerting System
====================================
Real-time KRI monitoring with automatic alert generation.

This module implements PROACTIVE detection of data quality issues
and operational inefficiencies - a key differentiator from reactive dashboards.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
import sys


from config import QTL_CONFIG


class AlertSeverity(Enum):
    """Alert severity levels per RBQM framework"""
    CRITICAL = "CRITICAL"  # Immediate action required - patient safety
    HIGH = "HIGH"          # Action within 24 hours
    MEDIUM = "MEDIUM"      # Action within 1 week
    LOW = "LOW"            # Informational


class AlertCategory(Enum):
    """Categories of alerts aligned with problem statement"""
    DATA_QUALITY = "Data Quality"
    OPERATIONAL = "Operational Efficiency"
    SAFETY = "Patient Safety"
    COMPLIANCE = "Regulatory Compliance"
    ENROLLMENT = "Enrollment"


@dataclass
class Alert:
    """Individual alert with full context"""
    id: str
    timestamp: datetime
    severity: AlertSeverity
    category: AlertCategory
    title: str
    description: str
    study: str
    site_id: Optional[str] = None
    patient_id: Optional[str] = None
    kri_name: str = ""
    kri_value: float = 0.0
    threshold: float = 0.0
    recommended_action: str = ""
    auto_actionable: bool = False  # Can this be auto-resolved?
    acknowledged: bool = False
    resolved: bool = False
    assigned_to: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "category": self.category.value,
            "title": self.title,
            "description": self.description,
            "study": self.study,
            "site_id": self.site_id,
            "patient_id": self.patient_id,
            "kri_name": self.kri_name,
            "kri_value": self.kri_value,
            "threshold": self.threshold,
            "recommended_action": self.recommended_action,
            "auto_actionable": self.auto_actionable,
            "acknowledged": self.acknowledged,
            "resolved": self.resolved,
            "assigned_to": self.assigned_to
        }


@dataclass
class KRIDefinition:
    """Key Risk Indicator definition with thresholds"""
    name: str
    description: str
    category: AlertCategory
    warning_threshold: float
    critical_threshold: float
    comparison: str  # "greater_than", "less_than", "equals"
    unit: str = ""
    auto_actionable: bool = False
    action_template: str = ""


class AlertEngine:
    """
    Proactive Alert Engine - monitors KRIs and generates alerts automatically.

    This is what differentiates us from a reactive dashboard:
    - Continuously monitors data against thresholds
    - Generates alerts BEFORE users ask
    - Supports auto-remediation actions
    - Tracks alert lifecycle (new → acknowledged → resolved)
    """

    def __init__(self):
        self.alerts: List[Alert] = []
        self.alert_counter = 0
        self.kri_definitions = self._initialize_kris()
        self.subscribers: List[Callable] = []
        self._monitoring_active = False

    def _initialize_kris(self) -> Dict[str, KRIDefinition]:
        """Initialize KRI definitions based on RBQM framework"""
        return {
            "query_aging_critical": KRIDefinition(
                name="Query Aging (Critical)",
                description="Queries open more than 30 days",
                category=AlertCategory.DATA_QUALITY,
                warning_threshold=15,
                critical_threshold=30,
                comparison="greater_than",
                unit="days",
                auto_actionable=True,
                action_template="Generate escalation email to site for query resolution"
            ),
            "query_rate": KRIDefinition(
                name="Query Rate per CRF",
                description="Ratio of queries to CRF pages",
                category=AlertCategory.DATA_QUALITY,
                warning_threshold=0.03,
                critical_threshold=0.05,
                comparison="greater_than",
                unit="%",
                auto_actionable=False,
                action_template="Schedule data quality training for site"
            ),
            "missing_page_rate": KRIDefinition(
                name="Missing CRF Page Rate",
                description="Percentage of expected pages missing",
                category=AlertCategory.DATA_QUALITY,
                warning_threshold=0.02,
                critical_threshold=0.05,
                comparison="greater_than",
                unit="%",
                auto_actionable=True,
                action_template="Generate missing page reminder to site"
            ),
            "sae_reconciliation": KRIDefinition(
                name="SAE Reconciliation Pending",
                description="SAEs pending reconciliation beyond 48 hours",
                category=AlertCategory.SAFETY,
                warning_threshold=1,
                critical_threshold=1,  # Any pending SAE is critical
                comparison="greater_than",
                unit="count",
                auto_actionable=False,
                action_template="URGENT: Escalate to Medical Monitor immediately"
            ),
            "site_dqi": KRIDefinition(
                name="Site Data Quality Index",
                description="Overall site DQI score",
                category=AlertCategory.DATA_QUALITY,
                warning_threshold=85,
                critical_threshold=70,
                comparison="less_than",
                unit="%",
                auto_actionable=False,
                action_template="Schedule focused monitoring visit"
            ),
            "enrollment_rate": KRIDefinition(
                name="Enrollment Rate",
                description="Subjects enrolled vs target",
                category=AlertCategory.ENROLLMENT,
                warning_threshold=0.8,
                critical_threshold=0.5,
                comparison="less_than",
                unit="ratio",
                auto_actionable=False,
                action_template="Review site feasibility and recruitment strategy"
            ),
            "uncoded_terms": KRIDefinition(
                name="Uncoded Medical Terms",
                description="Terms awaiting MedDRA/WHO-Drug coding",
                category=AlertCategory.COMPLIANCE,
                warning_threshold=5,
                critical_threshold=10,
                comparison="greater_than",
                unit="count",
                auto_actionable=True,
                action_template="Queue terms for auto-coding review"
            ),
            "protocol_deviation_rate": KRIDefinition(
                name="Protocol Deviation Rate",
                description="Major protocol deviations per subject",
                category=AlertCategory.COMPLIANCE,
                warning_threshold=0.1,
                critical_threshold=0.2,
                comparison="greater_than",
                unit="rate",
                auto_actionable=False,
                action_template="Initiate protocol compliance review at site"
            )
        }

    def _generate_alert_id(self) -> str:
        """Generate unique alert ID"""
        self.alert_counter += 1
        return f"ALT-{datetime.now().strftime('%Y%m%d')}-{self.alert_counter:04d}"

    def check_kri(
        self,
        kri_name: str,
        value: float,
        study: str,
        site_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        context: Dict = None
    ) -> Optional[Alert]:
        """
        Check a KRI value against thresholds and generate alert if breached.

        This is the core of PROACTIVE monitoring.
        """
        if kri_name not in self.kri_definitions:
            return None

        kri = self.kri_definitions[kri_name]
        severity = None

        # Check thresholds based on comparison type
        if kri.comparison == "greater_than":
            if value >= kri.critical_threshold:
                severity = AlertSeverity.CRITICAL
            elif value >= kri.warning_threshold:
                severity = AlertSeverity.HIGH
        elif kri.comparison == "less_than":
            if value <= kri.critical_threshold:
                severity = AlertSeverity.CRITICAL
            elif value <= kri.warning_threshold:
                severity = AlertSeverity.HIGH

        if severity is None:
            return None  # No alert needed

        # Generate alert
        alert = Alert(
            id=self._generate_alert_id(),
            timestamp=datetime.now(),
            severity=severity,
            category=kri.category,
            title=f"{kri.name} threshold breached",
            description=f"{kri.description}. Current value: {value}{kri.unit}, Threshold: {kri.critical_threshold if severity == AlertSeverity.CRITICAL else kri.warning_threshold}{kri.unit}",
            study=study,
            site_id=site_id,
            patient_id=patient_id,
            kri_name=kri_name,
            kri_value=value,
            threshold=kri.critical_threshold if severity == AlertSeverity.CRITICAL else kri.warning_threshold,
            recommended_action=kri.action_template,
            auto_actionable=kri.auto_actionable
        )

        self.alerts.append(alert)
        self._notify_subscribers(alert)

        return alert

    def run_full_scan(self, data_loader, safety_loader) -> List[Alert]:
        """
        Scan all data and generate alerts for any KRI breaches.

        This simulates real-time monitoring by checking all thresholds.
        """
        new_alerts = []

        all_studies = data_loader.get_all_studies()
        all_safety = safety_loader.get_all_studies()

        for study_name, study in all_studies.items():
            # Check query aging
            for query in study['queries']:
                if query['status'] == 'Open' and query['days_open'] > 15:
                    alert = self.check_kri(
                        "query_aging_critical",
                        query['days_open'],
                        study_name,
                        site_id=query['site_id'],
                        patient_id=query['patient_id']
                    )
                    if alert:
                        new_alerts.append(alert)

            # Check site-level KRIs
            for site_id, site_data in study['sites'].items():
                num_patients = len(site_data['patients'])
                if num_patients == 0:
                    continue

                # Site DQI
                issues = site_data['open_queries'] + site_data['missing_pages'] + site_data['lab_issues']
                dqi = max(0, 100 - (issues / num_patients) * 20)

                alert = self.check_kri("site_dqi", dqi, study_name, site_id=site_id)
                if alert:
                    new_alerts.append(alert)

                # Missing page rate
                missing_rate = site_data['missing_pages'] / (num_patients * 10)  # Assume 10 pages per patient
                alert = self.check_kri("missing_page_rate", missing_rate, study_name, site_id=site_id)
                if alert:
                    new_alerts.append(alert)

            # Check safety KRIs
            if study_name in all_safety:
                safety = all_safety[study_name]

                # SAE reconciliation
                pending_sae = len([r for r in safety['sae_reconciliation'] if r.get('status') == 'Pending'])
                if pending_sae > 0:
                    alert = self.check_kri("sae_reconciliation", pending_sae, study_name)
                    if alert:
                        new_alerts.append(alert)

                # Uncoded terms
                uncoded = len([t for t in safety['medra_coding'] if 'uncoded' in t.get('coding_status', '').lower()])
                alert = self.check_kri("uncoded_terms", uncoded, study_name)
                if alert:
                    new_alerts.append(alert)

        return new_alerts

    def get_alerts(
        self,
        severity: Optional[AlertSeverity] = None,
        category: Optional[AlertCategory] = None,
        study: Optional[str] = None,
        unresolved_only: bool = True
    ) -> List[Alert]:
        """Get filtered list of alerts"""
        filtered = self.alerts

        if severity:
            filtered = [a for a in filtered if a.severity == severity]
        if category:
            filtered = [a for a in filtered if a.category == category]
        if study:
            filtered = [a for a in filtered if a.study == study]
        if unresolved_only:
            filtered = [a for a in filtered if not a.resolved]

        return sorted(filtered, key=lambda x: (
            0 if x.severity == AlertSeverity.CRITICAL else
            1 if x.severity == AlertSeverity.HIGH else
            2 if x.severity == AlertSeverity.MEDIUM else 3,
            x.timestamp
        ), reverse=True)

    def acknowledge_alert(self, alert_id: str, user: str) -> bool:
        """Acknowledge an alert"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.acknowledged = True
                alert.assigned_to = user
                return True
        return False

    def resolve_alert(self, alert_id: str, resolution_note: str = "") -> bool:
        """Resolve an alert"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.resolved = True
                return True
        return False

    def subscribe(self, callback: Callable[[Alert], None]):
        """Subscribe to new alerts (for real-time notifications)"""
        self.subscribers.append(callback)

    def _notify_subscribers(self, alert: Alert):
        """Notify all subscribers of new alert"""
        for callback in self.subscribers:
            try:
                callback(alert)
            except Exception as e:
                print(f"Error notifying subscriber: {e}")

    def get_summary(self) -> Dict:
        """Get alert summary statistics"""
        unresolved = [a for a in self.alerts if not a.resolved]

        return {
            "total_alerts": len(self.alerts),
            "unresolved": len(unresolved),
            "by_severity": {
                "CRITICAL": len([a for a in unresolved if a.severity == AlertSeverity.CRITICAL]),
                "HIGH": len([a for a in unresolved if a.severity == AlertSeverity.HIGH]),
                "MEDIUM": len([a for a in unresolved if a.severity == AlertSeverity.MEDIUM]),
                "LOW": len([a for a in unresolved if a.severity == AlertSeverity.LOW])
            },
            "by_category": {
                cat.value: len([a for a in unresolved if a.category == cat])
                for cat in AlertCategory
            },
            "auto_actionable": len([a for a in unresolved if a.auto_actionable])
        }


# Global alert engine instance
_alert_engine = None

def get_alert_engine() -> AlertEngine:
    global _alert_engine
    if _alert_engine is None:
        _alert_engine = AlertEngine()
    return _alert_engine
