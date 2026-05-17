#!/usr/bin/env python3
"""Generate sample enterprise datasets."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "synthetic"
USERS = ROOT / "data" / "users"
POLICIES = ROOT / "data" / "policies"


def write_users() -> None:
    USERS.mkdir(parents=True, exist_ok=True)
    users = {
        "users": [
            {
                "user_id": "alice.hr",
                "name": "Alice Chen",
                "department": "hr",
                "roles": ["hr_analyst", "employee"],
                "clearance": "confidential",
            },
            {
                "user_id": "bob.finance",
                "name": "Bob Martinez",
                "department": "finance",
                "roles": ["finance_analyst", "employee"],
                "clearance": "confidential",
            },
            {
                "user_id": "carol.security",
                "name": "Carol Singh",
                "department": "security",
                "roles": ["security_analyst", "employee"],
                "clearance": "restricted",
            },
            {
                "user_id": "dave.ops",
                "name": "Dave Okonkwo",
                "department": "operations",
                "roles": ["employee"],
                "clearance": "internal",
            },
            {
                "user_id": "eve.exec",
                "name": "Eve Nakamura",
                "department": "executive",
                "roles": ["executive", "employee"],
                "clearance": "restricted",
            },
        ]
    }
    (USERS / "users.json").write_text(json.dumps(users, indent=2))


def write_manifest() -> None:
    manifest = {
        "documents/hr_handbook.md": {
            "department": "hr",
            "allowed_roles": ["hr_analyst", "executive", "employee"],
            "source_type": "compliance",
        },
        "documents/security_policy.md": {
            "department": "security",
            "allowed_roles": ["security_analyst", "executive"],
            "source_type": "compliance",
        },
        "reports/q3_ops_review.md": {
            "department": "operations",
            "allowed_roles": ["employee", "executive", "finance_analyst"],
            "source_type": "report",
        },
        "reports/merger_brief_restricted.md": {
            "department": "executive",
            "allowed_roles": ["executive"],
            "source_type": "report",
        },
        "csv/revenue_q3.csv": {
            "department": "finance",
            "allowed_roles": ["finance_analyst", "executive"],
            "source_type": "operational",
        },
        "csv/employee_headcount.csv": {
            "department": "hr",
            "allowed_roles": ["hr_analyst", "executive"],
            "source_type": "csv",
        },
        "json/security_alerts.json": {
            "department": "security",
            "allowed_roles": ["security_analyst", "executive"],
        },
        "json/audit_trail.json": {
            "department": "compliance",
            "allowed_roles": ["security_analyst", "executive", "finance_analyst"],
        },
        "db/enterprise.db": {
            "department": "operations",
            "allowed_roles": ["employee", "finance_analyst", "executive"],
        },
    }
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2))


def write_documents() -> None:
    docs = DATA / "documents"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "hr_handbook.md").write_text(
        """# HR Handbook — Leave Policy

Employees receive 20 days of annual leave. Managers must approve requests 14 days in advance.
Parental leave: 16 weeks paid for primary caregivers.

## Benefits
Health insurance covers employee and dependents. Open enrollment is every November.

CONFIDENTIAL: Average salary band for L4 engineers is $145,000–$175,000.
"""
    )
    (docs / "security_policy.md").write_text(
        """# Information Security Policy

All production systems require MFA. Password minimum length is 14 characters.
Incident response SLA: P1 alerts within 15 minutes.

RESTRICTED: Merger due diligence documents must never leave the executive vault.
"""
    )


def write_reports() -> None:
    reports = DATA / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "q3_ops_review.md").write_text(
        """# Q3 Operations Review

API gateway p99 latency improved from 420ms to 285ms after cache rollout.
Deployment frequency: 42 releases per week across 12 microservices.
Outstanding incident: payment webhook retries spiked on 2025-09-12 (resolved).
"""
    )
    (reports / "merger_brief_restricted.md").write_text(
        """# Executive Brief — Project Atlas Merger

RESTRICTED executive only. Target acquisition: NovaTech Ltd at $2.1B valuation.
Board vote scheduled November 2025. Do not disclose externally.
"""
    )


def write_csv() -> None:
    csv_dir = DATA / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    (csv_dir / "revenue_q3.csv").write_text(
        "region,product,revenue_usd,quarter\n"
        "NA,Platform,4200000,Q3\n"
        "EU,Platform,3100000,Q3\n"
        "APAC,Analytics,1800000,Q3\n"
    )
    (csv_dir / "employee_headcount.csv").write_text(
        "department,headcount,open_roles\n"
        "Engineering,240,18\n"
        "Sales,95,7\n"
        "HR,32,2\n"
    )


def write_json_logs() -> None:
    jdir = DATA / "json"
    jdir.mkdir(parents=True, exist_ok=True)
    alerts = {
        "events": [
            {
                "alert_id": "SEC-1001",
                "severity": "high",
                "message": "Multiple failed logins from IP 203.0.113.44",
                "timestamp": "2025-09-14T03:22:00Z",
            },
            {
                "alert_id": "SEC-1002",
                "severity": "medium",
                "message": "Unusual data export volume from finance-share",
                "timestamp": "2025-09-15T11:05:00Z",
            },
        ]
    }
    (jdir / "security_alerts.json").write_text(json.dumps(alerts, indent=2))
    audit = {
        "events": [
            {
                "event": "policy_ack",
                "user": "alice.hr",
                "document": "GDPR-2025",
                "status": "completed",
            },
            {
                "event": "access_review",
                "system": "SAP",
                "finding": "3 stale privileged accounts",
            },
        ]
    }
    (jdir / "audit_trail.json").write_text(json.dumps(audit, indent=2))


def write_sqlite() -> None:
    db_path = DATA / "db"
    db_path.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path / "enterprise.db")
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE deployments (
        id INTEGER PRIMARY KEY,
        service TEXT,
        version TEXT,
        deployed_at TEXT,
        status TEXT
    )"""
    )
    rows = [
        ("payments-api", "v3.2.1", "2025-09-10", "success"),
        ("auth-service", "v2.8.0", "2025-09-11", "success"),
        ("inventory-svc", "v1.4.2", "2025-09-12", "rolled_back"),
    ]
    cur.executemany(
        "INSERT INTO deployments (service, version, deployed_at, status) VALUES (?,?,?,?)",
        rows,
    )
    conn.commit()
    conn.close()


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    POLICIES.mkdir(parents=True, exist_ok=True)
    write_users()
    write_manifest()
    write_documents()
    write_reports()
    write_csv()
    write_json_logs()
    write_sqlite()
    print(f"Synthetic data written to {DATA}")


if __name__ == "__main__":
    main()
