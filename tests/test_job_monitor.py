"""
tests/test_job_monitor.py
-------------------------
Unit tests for the COBOL batch job monitor.
Run with:  pytest tests/
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from job_monitor import parse_spool_log, check_sla_breaches, STATUS_MAP


SAMPLE_LOG = "sample_data/sample_spool.log"


def test_parse_returns_list():
    jobs = parse_spool_log(SAMPLE_LOG)
    assert isinstance(jobs, list)
    assert len(jobs) > 0


def test_parse_fields_present():
    jobs = parse_spool_log(SAMPLE_LOG)
    required = {"job_number", "job_name", "step", "return_code", "status", "elapsed_seconds"}
    for job in jobs:
        assert required.issubset(job.keys()), f"Missing fields in: {job}"


def test_status_mapping():
    jobs = parse_spool_log(SAMPLE_LOG)
    for job in jobs:
        rc = job["return_code"]
        expected_status = STATUS_MAP.get(rc, "UNKNOWN")
        assert job["status"] == expected_status


def test_sla_breach_detection():
    jobs = parse_spool_log(SAMPLE_LOG)
    breaches = check_sla_breaches(jobs, sla_seconds=300)
    # CUSTMNT (560s) and ARCHIVEJ (400s) should breach
    breach_names = {j["job_name"] for j in breaches}
    assert "CUSTMNT" in breach_names
    assert "ARCHIVEJ" in breach_names


def test_no_breach_below_threshold():
    jobs = parse_spool_log(SAMPLE_LOG)
    breaches = check_sla_breaches(jobs, sla_seconds=9999)
    assert len(breaches) == 0


def test_failed_jobs_rc_gte_8():
    jobs = parse_spool_log(SAMPLE_LOG)
    failed = [j for j in jobs if j["return_code"] >= 8]
    assert len(failed) >= 2  # INVUPDT RC=8, RPTGEN RC=12


def test_missing_log_returns_empty():
    jobs = parse_spool_log("nonexistent/path.log")
    assert jobs == []
