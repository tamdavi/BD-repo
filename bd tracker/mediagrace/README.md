# MediGrace BD Tracker — Setup Guide

A production-grade Business Development Tracker built with Python (Flask) + SQLite.

---

## Requirements

- Python 3.9 or higher
- pip (Python package manager)

No database server needed — SQLite is built into Python.

---

## Quick Start (3 steps)

### Step 1 — Install dependencies

Open your terminal/command prompt in this folder and run:

```bash
pip install -r requirements.txt
```

### Step 2 — Start the server

```bash
python app.py
```

### Step 3 — Open in your browser

Go to: **http://localhost:5000**

---

## Default Login Credentials

| Role  | Username  | Password          |
|-------|-----------|-------------------|
| Admin | `admin`   | `mediagrace2026`  |
| Staff | `bdstaff` | `staff2026`       |

**Change these immediately after first login** via Admin → User Management.

---

## Features

- **Dashboard** — Live KPIs, pipeline stages, follow-up alerts, recent activity
- **Company Directory** — Full CRUD with search, edit, industry tagging
- **Pipeline** — Stage filtering, deal tracking, days-idle counter, owner assignment
- **Activity Log** — Timeline view of every call, email, meeting, LinkedIn, WhatsApp
- **Proposals** — Full register with weighted value calculations and status tracking
- **Follow-Ups** — Overdue, this week, and upcoming (30 days) — auto-populated from Pipeline
- **Print Reports** — Weekly / Monthly / Quarterly / Annual — print or save as PDF
- **User Management** — Admin can create, edit, activate/deactivate users
- **CSV Export** — Export Companies, Pipeline, Proposals to CSV
- **Role-based access** — Admin, Manager, Staff roles with appropriate permissions

---

## User Roles

| Permission              | Staff | Manager | Admin |
|-------------------------|-------|---------|-------|
| View all data           | ✓     | ✓       | ✓     |
| Add records             | ✓     | ✓       | ✓     |
| Edit records            | ✓     | ✓       | ✓     |
| Delete records          | ✗     | ✓       | ✓     |
| Manage users            | ✗     | ✗       | ✓     |

---

## Data Storage

All data is stored in `mediagrace.db` — a SQLite database file in the same folder.

**Back up this file regularly.** Copy it to Google Drive, Dropbox, or a USB drive.

To back up:
```bash
cp mediagrace.db mediagrace_backup_$(date +%Y%m%d).db
```

---

## Deployment Options

### Option A — Run on your office computer (simplest)
Run `python app.py` and access at http://localhost:5000. Only works on that one machine.

### Option B — Run on a shared office server (recommended for teams)
1. Install Python on any always-on PC or server on your network
2. Run `python app.py`
3. Access from any office device at `http://<server-ip>:5000`

### Option C — Deploy to the internet (Railway.app — free tier)
1. Push this folder to a GitHub repository
2. Go to [railway.app](https://railway.app) and connect your GitHub repo
3. Set environment variable: `SECRET_KEY=your-long-random-secret-here`
4. Railway auto-detects Python and runs the app — you get a public URL

---

## Security Checklist (Before Going Live)

1. Change the default passwords for `admin` and `bdstaff`
2. Set a strong SECRET_KEY environment variable (don't use the default)
3. If exposing to the internet, put it behind HTTPS (Railway handles this automatically)
4. Set up automated daily backups of `mediagrace.db`

---

## Updating the App

When new features are available:
1. Replace `app.py` and the files in `templates/`
2. Restart the server: stop it (Ctrl+C) and run `python app.py` again
3. Your data in `mediagrace.db` is preserved — updates never touch the database

---

## Troubleshooting

**Port already in use:**
```bash
# Use a different port
PORT=5001 python app.py
```

**Module not found:**
```bash
pip install -r requirements.txt
```

**Database reset (deletes all data — careful!):**
```bash
rm mediagrace.db
python app.py
```

---

## Support

For questions or issues, contact your system administrator or the person who set this up.

MediGrace Medical Centre &bull; BD Tracker v1.0 &bull; 2026
