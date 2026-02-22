# Personal Finance Tracker (Full-Stack)

A lightweight full-stack personal finance tracker that supports:
- User registration + login (bcrypt password hashing)
- CRUD for transactions (income/expenses)
- Budgets per category + budget alerts
- Dashboard charts via JSON API + Chart.js
- SQLite storage with indexes for faster queries
- Basic automated tests (pytest)

## Tech Stack (SWE Internship-Friendly)
- Python, Flask
- SQL (SQLite)
- HTML/CSS, JavaScript
- bcrypt (secure password hashing)
- pytest (tests)

## Quick Start
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open: http://127.0.0.1:5000

## How it works (high-level)
- Flask routes handle pages and forms (register/login/transactions/budgets).
- The DB is SQLite; tables are created from `schema.sql`.
- Transactions are stored as: positive = income, negative = expense.
- The dashboard calls JSON endpoints and renders charts in the browser (Chart.js).
- Passwords are salted + hashed with bcrypt (no plaintext passwords).

## Resume Bullets (copy/paste)
**Personal Finance Tracker** | Python, Flask, SQL (SQLite), JavaScript  
- Built a full-stack finance tracker with secure authentication (bcrypt), transaction CRUD, and budget alerts.  
- Designed relational schemas and optimized queries with indexes for category and time-based analytics.  
- Implemented REST-style JSON endpoints powering an interactive dashboard (Chart.js) for trends and category breakdowns.  
- Added automated tests using pytest to validate authentication and core routes.

## Tests
```bash
pytest -q
```
