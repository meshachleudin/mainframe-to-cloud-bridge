# Mainframe-to-Cloud Bridge 🖥️→☁️

> Automated COBOL batch job monitoring with Python — real-time alerts via Slack & email.

---

## Overview

Enterprise mainframes running COBOL batch workloads generate thousands of job completion records per night. Traditionally, operators manually review JES spool output to catch failures — a slow, error-prone process that delays incident response.

This project automates that workflow:

1. **Parses** simulated IBM JES2/JES3 spool logs (the output format of z/OS batch jobs)
2. **Evaluates** each job's return code and runtime against configurable thresholds
3. **Alerts** on-call teams instantly via Slack and/or email when jobs fail or breach SLAs

This mirrors the kind of automation previously implemented for manual reporting workflows, extending the same principle — eliminate repetitive human checking with reliable, event-driven code — into a mainframe/cloud hybrid context.

---

## Architecture

```
┌──────────────────────┐     parse      ┌────────────────────┐
│  JES2 Spool Output   │ ─────────────► │  job_monitor.py    │
│  (COBOL batch jobs)  │                │                    │
└──────────────────────┘                │  ┌─────────────┐   │
                                        │  │ RC checker  │   │
                                        │  │ SLA checker │   │   alerts
                                        │  └──────┬──────┘   │ ─────────► Slack
                                        └─────────┼──────────┘
                                                  │            ─────────► Email
                                                  │
                                        ┌─────────▼──────────┐
                                        │   logs/report.json │
                                        └────────────────────┘
```

**Return Code Thresholds (IBM standard):**

| RC  | Status  | Action       |
|-----|---------|--------------|
| 0   | Success | None         |
| 4   | Warning | Log only     |
| 8   | Error   | Alert        |
| 12  | Severe  | Alert        |
| 16  | Abend   | Alert        |

---

## Project Structure

```
mainframe-to-cloud-bridge/
├── src/
│   └── job_monitor.py          # Core monitoring engine
├── config/
│   └── config.template.json    # Configuration template (copy → config.json)
├── sample_data/
│   └── sample_spool.log        # Simulated JES2 spool output for testing
├── tests/
│   └── test_job_monitor.py     # Pytest unit tests
├── logs/                       # Runtime logs and JSON alert reports
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone & install dependencies

```bash
git clone https://github.com/YOUR_USERNAME/mainframe-to-cloud-bridge.git
cd mainframe-to-cloud-bridge
pip install -r requirements.txt
```

### 2. Configure

```bash
cp config/config.template.json config/config.json
# Edit config/config.json with your Slack webhook URL and/or email settings
```

### 3. Run against the sample spool log

```bash
python src/job_monitor.py
```

Expected output:
```
2024-01-15 02:05:00 [INFO]  Parsed 10 job records from sample_data/sample_spool.log
2024-01-15 02:05:00 [WARNING] 2 job(s) breached SLA of 300s
2024-01-15 02:05:00 [INFO]  Slack alert sent for INVUPDT
2024-01-15 02:05:00 [INFO]  Slack alert sent for RPTGEN
2024-01-15 02:05:00 [INFO]  Alert report written to logs/report.json
```

### 4. Run tests

```bash
pytest tests/ -v
```

---

## Configuration Reference

| Key | Description | Example |
|-----|-------------|---------|
| `spool_log_path` | Path to JES spool log | `sample_data/sample_spool.log` |
| `sla_seconds` | Max allowed job runtime | `300` |
| `slack_webhook_url` | Slack Incoming Webhook URL | `https://hooks.slack.com/...` |
| `email_alerts_enabled` | Toggle email alerts | `true` / `false` |
| `smtp_host` | SMTP server | `smtp.gmail.com` |
| `smtp_port` | SMTP port | `587` |

> ⚠️ **Never commit `config.json`** — it's in `.gitignore` by default.

---

## Setting Up Slack Alerts

1. Go to **api.slack.com/apps** → Create App → From Scratch
2. Enable **Incoming Webhooks** → Add to a channel
3. Copy the webhook URL into `config/config.json`

---

## Extending This Project

- **Scheduler:** wrap `run_monitor()` with `schedule` or a cron job to run automatically after each batch window
- **Cloud ingestion:** replace the flat log file with an S3 bucket or Azure Blob Storage read
- **Dashboard:** pipe `logs/report.json` into a Grafana or PowerBI dashboard
- **Real JES2 integration:** connect to an IBM z/OSMF REST API for live spool data

---

## Skills Demonstrated

- Python automation of legacy mainframe workflows
- Log parsing with regex (JES2/JES3 spool format)
- REST API integration (Slack Webhooks)
- SMTP email alerting
- Configurable thresholds and structured JSON reporting
- Unit testing with pytest

---

## Background

This project grew from experience automating manual reporting processes in enterprise environments (including VBA-based automation at a major IT consultancy), and extends that pattern into a mainframe operations context — a common pain point in financial services, insurance, and public sector organisations running hybrid mainframe/cloud infrastructure.

---

*Built as part of a portfolio demonstrating mainframe modernisation and automation skills.*
