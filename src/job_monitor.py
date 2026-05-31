"""
job_monitor.py
--------------
Monitors simulated COBOL batch job output logs and triggers alerts
via Slack and/or email when jobs fail, exceed SLA thresholds, or
produce unexpected return codes.

Designed to mirror real mainframe JES2/JES3 spool output parsing
as used in IBM z/OS environments.
"""

import os
import re
import smtplib
import logging
import json
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

import requests

# ── Logging setup ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/monitor.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)


# ── Config loader ─────────────────────────────────────────────────────────────
def load_config(path: str = "config/config.json") -> dict:
    with open(path) as f:
        return json.load(f)


# ── JCL / spool log parser ────────────────────────────────────────────────────
JCL_JOB_PATTERN = re.compile(
    r"JOB(?P<jobnum>\d+)\s+(?P<jobname>\w+)\s+(?P<step>\w+)\s+"
    r"RC=(?P<rc>\d+)\s+(?P<elapsed>\d+)s"
)

STATUS_MAP = {
    0: "SUCCESS",
    4: "WARNING",
    8: "ERROR",
    12: "SEVERE",
    16: "ABEND",
}


def parse_spool_log(log_path: str) -> list[dict]:
    """Parse a simulated JES spool log and return structured job records."""
    jobs = []
    path = Path(log_path)
    if not path.exists():
        log.warning(f"Spool log not found: {log_path}")
        return jobs

    with open(path) as f:
        for line in f:
            m = JCL_JOB_PATTERN.search(line)
            if m:
                rc = int(m.group("rc"))
                jobs.append(
                    {
                        "job_number": m.group("jobnum"),
                        "job_name": m.group("jobname"),
                        "step": m.group("step"),
                        "return_code": rc,
                        "status": STATUS_MAP.get(rc, "UNKNOWN"),
                        "elapsed_seconds": int(m.group("elapsed")),
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )
    log.info(f"Parsed {len(jobs)} job records from {log_path}")
    return jobs


# ── SLA checker ───────────────────────────────────────────────────────────────
def check_sla_breaches(jobs: list[dict], sla_seconds: int = 300) -> list[dict]:
    """Flag jobs that exceeded the SLA runtime threshold."""
    breaches = [j for j in jobs if j["elapsed_seconds"] > sla_seconds]
    if breaches:
        log.warning(f"{len(breaches)} job(s) breached SLA of {sla_seconds}s")
    return breaches


# ── Alert builders ────────────────────────────────────────────────────────────
def _job_summary_text(job: dict) -> str:
    return (
        f"Job:     {job['job_name']} (#{job['job_number']})\n"
        f"Step:    {job['step']}\n"
        f"RC:      {job['return_code']} — {job['status']}\n"
        f"Elapsed: {job['elapsed_seconds']}s\n"
        f"Time:    {job['timestamp']}"
    )


def send_slack_alert(webhook_url: str, job: dict, reason: str) -> bool:
    """POST a structured alert to a Slack Incoming Webhook."""
    colour = "#ff0000" if job["return_code"] >= 8 else "#ffaa00"
    payload = {
        "attachments": [
            {
                "color": colour,
                "title": f"⚠️ COBOL Batch Alert — {reason}",
                "text": f"```{_job_summary_text(job)}```",
                "footer": "Mainframe-to-Cloud Bridge Monitor",
                "ts": int(datetime.utcnow().timestamp()),
            }
        ]
    }
    try:
        resp = requests.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
        log.info(f"Slack alert sent for {job['job_name']}")
        return True
    except requests.RequestException as e:
        log.error(f"Slack alert failed: {e}")
        return False


def send_email_alert(cfg: dict, job: dict, reason: str) -> bool:
    """Send an alert email via SMTP (supports Gmail / Office 365)."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[COBOL Monitor] {reason} — {job['job_name']}"
    msg["From"] = cfg["email_from"]
    msg["To"] = cfg["email_to"]

    body = f"""
COBOL Batch Job Alert
=====================
Reason:  {reason}

{_job_summary_text(job)}

-- Mainframe-to-Cloud Bridge Monitor
"""
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"]) as server:
            server.starttls()
            server.login(cfg["smtp_user"], cfg["smtp_password"])
            server.sendmail(cfg["email_from"], cfg["email_to"], msg.as_string())
        log.info(f"Email alert sent for {job['job_name']}")
        return True
    except Exception as e:
        log.error(f"Email alert failed: {e}")
        return False


# ── Main orchestrator ─────────────────────────────────────────────────────────
def run_monitor(config_path: str = "config/config.json"):
    cfg = load_config(config_path)
    log.info("=== COBOL Batch Monitor starting ===")

    jobs = parse_spool_log(cfg.get("spool_log_path", "sample_data/sample_spool.log"))

    alert_jobs = []

    # Flag failed jobs (RC >= 8)
    for job in jobs:
        if job["return_code"] >= 8:
            alert_jobs.append((job, f"RC={job['return_code']} {job['status']}"))

    # Flag SLA breaches
    for job in check_sla_breaches(jobs, cfg.get("sla_seconds", 300)):
        alert_jobs.append((job, "SLA Breach"))

    if not alert_jobs:
        log.info("All jobs completed within thresholds. No alerts needed.")
        return

    for job, reason in alert_jobs:
        if cfg.get("slack_webhook_url"):
            send_slack_alert(cfg["slack_webhook_url"], job, reason)
        if cfg.get("email_alerts_enabled"):
            send_email_alert(cfg, job, reason)

    # Write structured report
    report_path = Path("logs/report.json")
    with open(report_path, "w") as f:
        json.dump([j for j, _ in alert_jobs], f, indent=2)
    log.info(f"Alert report written to {report_path}")


if __name__ == "__main__":
    run_monitor()
