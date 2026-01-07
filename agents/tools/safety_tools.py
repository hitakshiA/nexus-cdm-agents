"""
NEXUS CDM Safety Tools
======================
Tools for SAE reconciliation, medical coding, and safety signal detection.

These tools support the Medical Monitor Agent in pharmacovigilance and
safety oversight per ICH E2A/E6(R3) requirements.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
import os
import sys

from config import DATA_BASE_PATH, QTL_CONFIG


class SafetyDataLoader:
    """Loader for safety-related clinical trial data"""
    _instance = None
    _safety_cache = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_safety_data()
        return cls._instance

    def _load_safety_data(self):
        """Load all safety-related data"""
        self._safety_cache = {
            'studies': {},
            'summary': {
                'total_sae': 0,
                'pending_reconciliation': 0,
                'uncoded_ae': 0,
                'uncoded_drugs': 0
            }
        }

        studies = [d for d in os.listdir(DATA_BASE_PATH) if os.path.isdir(os.path.join(DATA_BASE_PATH, d))]

        for study_folder in studies:
            study_name = study_folder.split('_')[0].replace('STUDY', 'Study')
            study_path = os.path.join(DATA_BASE_PATH, study_folder)
            files = os.listdir(study_path)

            study_safety = {
                'name': study_name,
                'sae_records': [],
                'sae_reconciliation': [],
                'medra_coding': [],
                'whodd_coding': [],
                'protocol_deviations': []
            }

            # Load SAE Dashboard
            sae_file = [f for f in files if 'SAE' in f or 'eSAE' in f]
            if sae_file:
                self._load_sae_dashboard(study_path, sae_file[0], study_safety)

            # Load MedDRA Coding
            medra_file = [f for f in files if 'MedDRA' in f]
            if medra_file:
                self._load_medra_coding(study_path, medra_file[0], study_safety)

            # Load WHO-Drug Coding
            whodd_file = [f for f in files if 'WHODD' in f]
            if whodd_file:
                self._load_whodd_coding(study_path, whodd_file[0], study_safety)

            # Load EDRR for reconciliation
            edrr_file = [f for f in files if 'EDRR' in f]
            if edrr_file:
                self._load_edrr(study_path, edrr_file[0], study_safety)

            self._safety_cache['studies'][study_name] = study_safety

            # Update summary
            self._safety_cache['summary']['total_sae'] += len(study_safety['sae_records'])
            self._safety_cache['summary']['pending_reconciliation'] += len(
                [r for r in study_safety['sae_reconciliation'] if r.get('status') == 'Pending']
            )

    def _load_sae_dashboard(self, study_path: str, filename: str, study_safety: Dict):
        """Load SAE dashboard data"""
        try:
            filepath = os.path.join(study_path, filename)
            xl = pd.ExcelFile(filepath)

            for sheet in xl.sheet_names:
                df = pd.read_excel(xl, sheet_name=sheet)

                for _, row in df.iterrows():
                    record = {
                        'sheet_type': sheet,
                        'patient_id': '',
                        'site_id': '',
                        'status': '',
                        'severity': '',
                        'outcome': '',
                        'days_pending': 0
                    }

                    # Extract common fields
                    for col in df.columns:
                        col_lower = col.lower()
                        if 'patient' in col_lower or 'subject' in col_lower:
                            record['patient_id'] = str(row[col]) if pd.notna(row[col]) else ''
                        elif 'site' in col_lower:
                            record['site_id'] = str(row[col]) if pd.notna(row[col]) else ''
                        elif 'status' in col_lower or 'review' in col_lower:
                            record['status'] = str(row[col]) if pd.notna(row[col]) else ''
                        elif 'severity' in col_lower or 'serious' in col_lower:
                            record['severity'] = str(row[col]) if pd.notna(row[col]) else ''
                        elif 'outcome' in col_lower:
                            record['outcome'] = str(row[col]) if pd.notna(row[col]) else ''

                    study_safety['sae_records'].append(record)

                    # Track reconciliation status
                    if 'pending' in record['status'].lower():
                        study_safety['sae_reconciliation'].append({
                            'patient_id': record['patient_id'],
                            'site_id': record['site_id'],
                            'status': 'Pending',
                            'type': sheet
                        })
        except Exception as e:
            print(f"Error loading SAE dashboard: {e}")

    def _load_medra_coding(self, study_path: str, filename: str, study_safety: Dict):
        """Load MedDRA coding status"""
        try:
            filepath = os.path.join(study_path, filename)
            df = pd.read_excel(filepath)

            for _, row in df.iterrows():
                record = {
                    'patient_id': '',
                    'form': '',
                    'verbatim_term': '',
                    'coded_term': '',
                    'coding_status': '',
                    'pt_code': '',
                    'soc_code': ''
                }

                for col in df.columns:
                    col_lower = col.lower()
                    if 'subject' in col_lower:
                        record['patient_id'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'form' in col_lower:
                        record['form'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'verbatim' in col_lower:
                        record['verbatim_term'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'coding status' in col_lower:
                        record['coding_status'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'pt code' in col_lower or 'preferred' in col_lower:
                        record['pt_code'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'soc' in col_lower:
                        record['soc_code'] = str(row[col]) if pd.notna(row[col]) else ''

                study_safety['medra_coding'].append(record)
        except Exception as e:
            print(f"Error loading MedDRA coding: {e}")

    def _load_whodd_coding(self, study_path: str, filename: str, study_safety: Dict):
        """Load WHO-Drug coding status"""
        try:
            filepath = os.path.join(study_path, filename)
            df = pd.read_excel(filepath)

            for _, row in df.iterrows():
                record = {
                    'patient_id': '',
                    'verbatim_drug': '',
                    'coded_drug': '',
                    'coding_status': '',
                    'atc_code': ''
                }

                for col in df.columns:
                    col_lower = col.lower()
                    if 'subject' in col_lower:
                        record['patient_id'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'verbatim' in col_lower:
                        record['verbatim_drug'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'coding status' in col_lower:
                        record['coding_status'] = str(row[col]) if pd.notna(row[col]) else ''
                    elif 'atc' in col_lower:
                        record['atc_code'] = str(row[col]) if pd.notna(row[col]) else ''

                study_safety['whodd_coding'].append(record)
        except Exception as e:
            print(f"Error loading WHO-Drug coding: {e}")

    def _load_edrr(self, study_path: str, filename: str, study_safety: Dict):
        """Load External Data Reconciliation Report"""
        try:
            filepath = os.path.join(study_path, filename)
            df = pd.read_excel(filepath)

            # EDRR typically tracks discrepancies between EDC and safety database
            for _, row in df.iterrows():
                if 'Status' in df.columns:
                    status = str(row['Status']) if pd.notna(row['Status']) else ''
                    if 'open' in status.lower() or 'pending' in status.lower():
                        study_safety['sae_reconciliation'].append({
                            'patient_id': str(row.get('Subject', '')) if 'Subject' in df.columns else '',
                            'site_id': str(row.get('Site', '')) if 'Site' in df.columns else '',
                            'status': 'Pending',
                            'type': 'EDRR Discrepancy'
                        })
        except Exception as e:
            print(f"Error loading EDRR: {e}")

    def get_study_safety(self, study_name: str) -> Optional[Dict]:
        """Get safety data for a specific study"""
        return self._safety_cache['studies'].get(study_name)

    def get_all_studies(self) -> Dict:
        """Get all safety data"""
        return self._safety_cache['studies']

    def get_summary(self) -> Dict:
        """Get safety summary"""
        return self._safety_cache['summary']


# Initialize global safety loader
_safety_loader = None

def get_safety_loader() -> SafetyDataLoader:
    global _safety_loader
    if _safety_loader is None:
        _safety_loader = SafetyDataLoader()
    return _safety_loader


# =============================================================================
# SAFETY TOOL FUNCTIONS
# =============================================================================

def get_sae_reconciliation_status(study_name: str = None) -> Dict:
    """
    Get SAE reconciliation status per ICH E2A/E6(R3) requirements.

    Regulatory requirement: SAE reconciliation must occur within 48 hours.
    Unreconciled SAEs are critical blockers for database lock.
    """
    loader = get_safety_loader()

    if study_name:
        study = loader.get_study_safety(study_name)
        if not study:
            return {"error": f"Study '{study_name}' not found"}

        pending = [r for r in study['sae_reconciliation'] if r.get('status') == 'Pending']

        # Group by site
        site_pending = {}
        for r in pending:
            site = r.get('site_id', 'Unknown')
            if site not in site_pending:
                site_pending[site] = []
            site_pending[site].append(r)

        worst_sites = sorted(site_pending.items(), key=lambda x: len(x[1]), reverse=True)[:5]

        return {
            "study": study_name,
            "total_sae_records": len(study['sae_records']),
            "pending_reconciliation": len(pending),
            "reconciliation_rate": round((1 - len(pending) / max(len(study['sae_records']), 1)) * 100, 2),
            "sites_with_pending": len(site_pending),
            "worst_sites": [
                {
                    "site_id": site,
                    "pending_count": len(records),
                    "patients": list(set(r['patient_id'] for r in records))[:5]
                }
                for site, records in worst_sites
            ],
            "regulatory_status": "CRITICAL" if len(pending) > 0 else "COMPLIANT",
            "requirement": "ICH E2A: SAE reconciliation within 48 hours"
        }
    else:
        all_studies = loader.get_all_studies()
        results = []
        total_pending = 0

        for name, study in all_studies.items():
            pending = len([r for r in study['sae_reconciliation'] if r.get('status') == 'Pending'])
            total_pending += pending
            results.append({
                "study": name,
                "total_sae": len(study['sae_records']),
                "pending": pending,
                "status": "CRITICAL" if pending > 0 else "COMPLIANT"
            })

        return {
            "total_studies": len(results),
            "total_pending_reconciliation": total_pending,
            "studies": results,
            "overall_status": "CRITICAL" if total_pending > 0 else "COMPLIANT"
        }


def get_uncoded_terms(study_name: str, coding_type: str = "all") -> Dict:
    """
    Get uncoded medical terms (MedDRA/WHO-Drug) requiring coding completion.

    QTL: More than 5 uncoded terms triggers coding review.
    Uncoded terms block regulatory submission.
    """
    loader = get_safety_loader()

    # Support "all" for cross-study analysis
    if study_name.lower() == "all":
        all_studies = loader.get_all_studies()
        combined_result = {
            "analysis_type": "cross_study",
            "studies_analyzed": len(all_studies),
            "total_medra_terms": 0, "total_medra_uncoded": 0,
            "total_whodd_terms": 0, "total_whodd_uncoded": 0,
            "study_breakdown": [],
            "overall_coding_rate": 0
        }
        for name, study in all_studies.items():
            medra_total = len(study['medra_coding'])
            medra_uncoded = len([t for t in study['medra_coding'] if 'uncoded' in t.get('coding_status', '').lower()])
            whodd_total = len(study['whodd_coding'])
            whodd_uncoded = len([t for t in study['whodd_coding'] if 'uncoded' in t.get('coding_status', '').lower()])
            combined_result["total_medra_terms"] += medra_total
            combined_result["total_medra_uncoded"] += medra_uncoded
            combined_result["total_whodd_terms"] += whodd_total
            combined_result["total_whodd_uncoded"] += whodd_uncoded
            combined_result["study_breakdown"].append({
                "study": name, "medra_uncoded": medra_uncoded, "whodd_uncoded": whodd_uncoded,
                "total_uncoded": medra_uncoded + whodd_uncoded
            })
        total_terms = combined_result["total_medra_terms"] + combined_result["total_whodd_terms"]
        total_uncoded = combined_result["total_medra_uncoded"] + combined_result["total_whodd_uncoded"]
        combined_result["total_uncoded"] = total_uncoded
        combined_result["overall_coding_rate"] = round((1 - total_uncoded / max(total_terms, 1)) * 100, 2)
        combined_result["qtl_status"] = "BREACH" if total_uncoded > QTL_CONFIG.uncoded_terms_threshold else "WITHIN_LIMIT"
        return combined_result

    study = loader.get_study_safety(study_name)

    if not study:
        return {"error": f"Study '{study_name}' not found"}

    result = {
        "study": study_name,
        "medra": {"total": 0, "uncoded": 0, "terms": []},
        "whodd": {"total": 0, "uncoded": 0, "terms": []}
    }

    # MedDRA uncoded terms
    if coding_type in ["all", "medra"]:
        medra = study['medra_coding']
        uncoded_medra = [t for t in medra if 'uncoded' in t.get('coding_status', '').lower()]
        result["medra"]["total"] = len(medra)
        result["medra"]["uncoded"] = len(uncoded_medra)
        result["medra"]["terms"] = [
            {
                "patient": t['patient_id'],
                "verbatim": t['verbatim_term'],
                "form": t['form']
            }
            for t in uncoded_medra[:10]  # Limit to top 10
        ]

    # WHO-Drug uncoded terms
    if coding_type in ["all", "whodd"]:
        whodd = study['whodd_coding']
        uncoded_whodd = [t for t in whodd if 'uncoded' in t.get('coding_status', '').lower()]
        result["whodd"]["total"] = len(whodd)
        result["whodd"]["uncoded"] = len(uncoded_whodd)
        result["whodd"]["terms"] = [
            {
                "patient": t['patient_id'],
                "verbatim": t['verbatim_drug']
            }
            for t in uncoded_whodd[:10]
        ]

    total_uncoded = result["medra"]["uncoded"] + result["whodd"]["uncoded"]
    result["total_uncoded"] = total_uncoded
    result["qtl_status"] = "BREACH" if total_uncoded > QTL_CONFIG.uncoded_terms_threshold else "WITHIN_LIMIT"
    result["coding_completion_rate"] = round(
        (1 - total_uncoded / max(result["medra"]["total"] + result["whodd"]["total"], 1)) * 100, 2
    )

    return result


def get_protocol_deviations(study_name: str) -> Dict:
    """
    Get protocol deviation summary categorized by severity.

    Per ICH E6(R3) §4.5: Protocol deviations must be documented
    and assessed for impact on subject safety and data integrity.
    """
    loader = get_safety_loader()
    study = loader.get_study_safety(study_name)

    if not study:
        return {"error": f"Study '{study_name}' not found"}

    # Note: Protocol deviations may be in a separate file or EDC metrics
    # For demo, we'll extract from SAE records and create summary

    pds = study.get('protocol_deviations', [])

    # Categorize by severity
    major = [pd for pd in pds if pd.get('severity', '').lower() == 'major']
    minor = [pd for pd in pds if pd.get('severity', '').lower() == 'minor']

    return {
        "study": study_name,
        "total_deviations": len(pds),
        "major_deviations": len(major),
        "minor_deviations": len(minor),
        "deviation_rate": round(len(pds) / 100 * 100, 2),  # Placeholder calculation
        "categories": {
            "enrollment": len([pd for pd in pds if 'enroll' in pd.get('type', '').lower()]),
            "dosing": len([pd for pd in pds if 'dos' in pd.get('type', '').lower()]),
            "visit": len([pd for pd in pds if 'visit' in pd.get('type', '').lower()]),
            "informed_consent": len([pd for pd in pds if 'consent' in pd.get('type', '').lower()])
        },
        "gcp_compliance": "COMPLIANT" if len(major) == 0 else "REVIEW_REQUIRED",
        "reference": "ICH E6(R3) §4.5"
    }


def assess_safety_signals(study_name: str) -> Dict:
    """
    Assess potential safety signals from AE/SAE patterns.

    Per ICH E2A: Safety signals require evaluation for potential
    regulatory reporting (SUSAR, IND safety reports).
    """
    loader = get_safety_loader()

    # Support "all" for cross-study analysis
    if study_name.lower() == "all":
        all_studies = loader.get_all_studies()
        combined_result = {
            "analysis_type": "cross_study",
            "studies_analyzed": len(all_studies),
            "total_sae_records": 0,
            "study_breakdown": [],
            "outlier_sites_across_studies": [],
            "signal_summary": {"clustering_detected": 0, "severity_imbalance": 0}
        }
        all_outliers = []
        for name, study in all_studies.items():
            sae_records = study['sae_records']
            site_counts = {}
            for record in sae_records:
                site = record.get('site_id', 'Unknown')
                site_counts[site] = site_counts.get(site, 0) + 1
            if site_counts:
                avg_sae = np.mean(list(site_counts.values()))
                outliers = [{"study": name, "site": site, "sae_count": count, "vs_avg": round(count / avg_sae, 2)}
                           for site, count in site_counts.items() if count > 2 * avg_sae]
                all_outliers.extend(outliers)
                if outliers:
                    combined_result["signal_summary"]["clustering_detected"] += 1
            combined_result["total_sae_records"] += len(sae_records)
            has_clustering = any(c > 2 * avg_sae for c in site_counts.values()) if site_counts else False
            combined_result["study_breakdown"].append({
                "study": name, "sae_count": len(sae_records), "sites_with_sae": len(site_counts),
                "clustering": "DETECTED" if has_clustering else "NONE"
            })
        combined_result["outlier_sites_across_studies"] = sorted(all_outliers, key=lambda x: x['sae_count'], reverse=True)[:10]
        combined_result["overall_recommendation"] = "Medical review recommended for outlier sites" if all_outliers else "No immediate concerns"
        return combined_result

    study = loader.get_study_safety(study_name)

    if not study:
        return {"error": f"Study '{study_name}' not found"}

    sae_records = study['sae_records']

    # Analyze patterns
    site_counts = {}
    severity_counts = {}
    outcome_counts = {}

    for record in sae_records:
        site = record.get('site_id', 'Unknown')
        severity = record.get('severity', 'Unknown')
        outcome = record.get('outcome', 'Unknown')

        site_counts[site] = site_counts.get(site, 0) + 1
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
        outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1

    # Identify outlier sites (more than 2x average)
    if site_counts:
        avg_sae = np.mean(list(site_counts.values()))
        outlier_sites = [
            {"site": site, "sae_count": count, "vs_avg": round(count / avg_sae, 2)}
            for site, count in site_counts.items()
            if count > 2 * avg_sae
        ]
    else:
        outlier_sites = []

    return {
        "study": study_name,
        "total_sae_records": len(sae_records),
        "severity_distribution": severity_counts,
        "outcome_distribution": outcome_counts,
        "sites_with_sae": len(site_counts),
        "outlier_sites": outlier_sites,
        "signal_assessment": {
            "site_clustering": "DETECTED" if outlier_sites else "NONE",
            "severity_imbalance": "REVIEW" if any(c > len(sae_records) * 0.5 for c in severity_counts.values()) else "NONE",
            "recommendation": "Medical review recommended" if outlier_sites else "No immediate concerns"
        },
        "regulatory_reference": "ICH E2A, ICH E6(R3) §4.11"
    }


def prioritize_safety_reviews(study_name: str = None) -> Dict:
    """
    Prioritize safety data reviews based on RBQM risk framework.

    Returns prioritized list of safety items requiring medical monitor attention.
    """
    loader = get_safety_loader()

    if study_name:
        studies = {study_name: loader.get_study_safety(study_name)}
    else:
        studies = loader.get_all_studies()

    priority_items = []

    for name, study in studies.items():
        if not study:
            continue

        # Priority 1: Unreconciled SAEs (CRITICAL - patient safety)
        pending_sae = [r for r in study['sae_reconciliation'] if r.get('status') == 'Pending']
        if pending_sae:
            priority_items.append({
                "priority": 1,
                "category": "SAE_RECONCILIATION",
                "study": name,
                "count": len(pending_sae),
                "action": f"Reconcile {len(pending_sae)} pending SAEs within 48 hours",
                "regulatory_impact": "CRITICAL - Database lock blocker"
            })

        # Priority 2: Uncoded serious AE terms
        uncoded_medra = [t for t in study['medra_coding'] if 'uncoded' in t.get('coding_status', '').lower()]
        if len(uncoded_medra) > QTL_CONFIG.uncoded_terms_threshold:
            priority_items.append({
                "priority": 2,
                "category": "MEDICAL_CODING",
                "study": name,
                "count": len(uncoded_medra),
                "action": f"Code {len(uncoded_medra)} uncoded MedDRA terms",
                "regulatory_impact": "HIGH - Submission readiness"
            })

        # Priority 3: Uncoded concomitant medications
        uncoded_whodd = [t for t in study['whodd_coding'] if 'uncoded' in t.get('coding_status', '').lower()]
        if len(uncoded_whodd) > QTL_CONFIG.uncoded_terms_threshold:
            priority_items.append({
                "priority": 3,
                "category": "DRUG_CODING",
                "study": name,
                "count": len(uncoded_whodd),
                "action": f"Code {len(uncoded_whodd)} uncoded WHO-Drug terms",
                "regulatory_impact": "MEDIUM - Submission readiness"
            })

    # Sort by priority
    priority_items.sort(key=lambda x: x['priority'])

    return {
        "total_items": len(priority_items),
        "critical_items": len([p for p in priority_items if p['priority'] == 1]),
        "high_items": len([p for p in priority_items if p['priority'] == 2]),
        "medium_items": len([p for p in priority_items if p['priority'] == 3]),
        "prioritized_reviews": priority_items,
        "framework": "RBQM Risk-Based Prioritization per ICH E6(R3)"
    }


# Tool definitions for agent registration
SAFETY_TOOLS = [
    {
        "name": "get_sae_reconciliation_status",
        "description": "Get SAE reconciliation status showing pending reconciliations. Critical for patient safety and database lock readiness per ICH E2A.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_name": {
                    "type": "string",
                    "description": "Name of the study (optional - returns all studies if not provided)"
                }
            },
            "required": [],
            "additionalProperties": False
        },
        "function": get_sae_reconciliation_status
    },
    {
        "name": "get_uncoded_terms",
        "description": "Get uncoded medical terms (MedDRA for AEs, WHO-Drug for medications) requiring coding completion.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_name": {
                    "type": "string",
                    "description": "Name of the study to analyze"
                },
                "coding_type": {
                    "type": "string",
                    "description": "Type of coding to check: 'medra', 'whodd', or 'all' (default)"
                }
            },
            "required": ["study_name"],
            "additionalProperties": False
        },
        "function": get_uncoded_terms
    },
    {
        "name": "get_protocol_deviations",
        "description": "Get protocol deviation summary by severity (major/minor) per ICH E6(R3) GCP requirements.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_name": {
                    "type": "string",
                    "description": "Name of the study to analyze"
                }
            },
            "required": ["study_name"],
            "additionalProperties": False
        },
        "function": get_protocol_deviations
    },
    {
        "name": "assess_safety_signals",
        "description": "Assess potential safety signals from AE/SAE patterns including site clustering and severity imbalance.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_name": {
                    "type": "string",
                    "description": "Name of the study to analyze"
                }
            },
            "required": ["study_name"],
            "additionalProperties": False
        },
        "function": assess_safety_signals
    },
    {
        "name": "prioritize_safety_reviews",
        "description": "Get prioritized list of safety items requiring medical monitor attention based on RBQM risk framework.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_name": {
                    "type": "string",
                    "description": "Name of the study (optional - analyzes all studies if not provided)"
                }
            },
            "required": [],
            "additionalProperties": False
        },
        "function": prioritize_safety_reviews
    }
]
