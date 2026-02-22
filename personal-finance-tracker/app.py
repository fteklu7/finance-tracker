from __future__ import annotations

import os
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask, redirect, render_template, request, session, url_for, jsonify, flash
)

from db import get_db, close_db, init_db
from security import hash_password, verify_password


def create_app() -> Flask:
    app = Flask(__name__)
    # In production, ALWAYS set a strong secret key via environment variable.
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # Initialize DB tables if needed
    with app.app_context():
        init_db()

    # Ensure DB connections are closed cleanly
    app.teardown_appcontext(close_db)

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.get("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.get("/register")
    def register():
        return render_template("register.html")

    @app.post("/register")
    def register_post():
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Username and password are required.", "error")
            return redirect(url_for("register"))
        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
            return redirect(url_for("register"))
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, hash_password(password), datetime.utcnow().isoformat()),
            )
            db.commit()
            flash("Account created — please log in.", "success")
            return redirect(url_for("login"))
        except Exception:
            flash("That username is taken. Try another.", "error")
            return redirect(url_for("register"))

    @app.get("/login")
    def login():
        return render_template("login.html")

    @app.post("/login")
    def login_post():
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        db = get_db()
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if not user or not verify_password(password, user["password_hash"]):
            flash("Invalid username or password.", "error")
            return redirect(url_for("login"))

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash("Logged in successfully.", "success")
        return redirect(url_for("dashboard"))

    @app.get("/logout")
    def logout():
        session.clear()
        flash("Logged out.", "success")
        return redirect(url_for("login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        return render_template("dashboard.html", username=session.get("username"))

    @app.get("/transactions")
    @login_required
    def transactions():
        db = get_db()
        rows = db.execute(
            """
            SELECT id, amount, category, date, note
            FROM transactions
            WHERE user_id = ?
            ORDER BY date DESC, id DESC
            """,
            (session["user_id"],),
        ).fetchall()
        return render_template("transactions.html", rows=rows)

    @app.post("/transactions/add")
    @login_required
    def transactions_add():
        amount_raw = (request.form.get("amount") or "").strip()
        category = (request.form.get("category") or "").strip()
        date_raw = (request.form.get("date") or "").strip()
        note = (request.form.get("note") or "").strip()

        try:
            amount = float(amount_raw)
        except ValueError:
            flash("Amount must be a number (use negative for expenses).", "error")
            return redirect(url_for("transactions"))

        if not category:
            flash("Category is required.", "error")
            return redirect(url_for("transactions"))

        if not date_raw:
            tx_date = date.today().isoformat()
        else:
            try:
                datetime.strptime(date_raw, "%Y-%m-%d")
                tx_date = date_raw
            except ValueError:
                flash("Date must be YYYY-MM-DD.", "error")
                return redirect(url_for("transactions"))

        db = get_db()
        db.execute(
            """
            INSERT INTO transactions (user_id, amount, category, date, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session["user_id"], amount, category, tx_date, note, datetime.utcnow().isoformat()),
        )
        db.commit()
        flash("Transaction added.", "success")
        return redirect(url_for("transactions"))

    @app.post("/transactions/delete/<int:tx_id>")
    @login_required
    def transactions_delete(tx_id: int):
        db = get_db()
        db.execute(
            "DELETE FROM transactions WHERE id = ? AND user_id = ?",
            (tx_id, session["user_id"]),
        )
        db.commit()
        flash("Transaction deleted.", "success")
        return redirect(url_for("transactions"))

    # -------------------------
    # JSON API endpoints (for charts)
    # -------------------------
    @app.get("/api/spending_by_category")
    @login_required
    def api_spending_by_category():
        db = get_db()
        rows = db.execute(
            """
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM transactions
            WHERE user_id = ?
            GROUP BY category
            ORDER BY total ASC
            """,
            (session["user_id"],),
        ).fetchall()
        return jsonify({
            "labels": [r["category"] for r in rows],
            "values": [r["total"] for r in rows],
        })

    @app.get("/api/monthly_trend")
    @login_required
    def api_monthly_trend():
        db = get_db()
        rows = db.execute(
            """
            SELECT SUBSTR(date, 1, 7) AS month, ROUND(SUM(amount), 2) AS total
            FROM transactions
            WHERE user_id = ?
            GROUP BY SUBSTR(date, 1, 7)
            ORDER BY month ASC
            """,
            (session["user_id"],),
        ).fetchall()
        return jsonify({
            "labels": [r["month"] for r in rows],
            "values": [r["total"] for r in rows],
        })

    @app.get("/api/budget_alerts")
    @login_required
    def api_budget_alerts():
        month = request.args.get("month") or date.today().strftime("%Y-%m")
        db = get_db()

        budgets = db.execute(
            "SELECT category, budget_amount FROM budgets WHERE user_id = ?",
            (session["user_id"],),
        ).fetchall()
        budget_map = {b["category"]: float(b["budget_amount"]) for b in budgets}

        spend_rows = db.execute(
            """
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM transactions
            WHERE user_id = ? AND SUBSTR(date, 1, 7) = ?
            GROUP BY category
            """,
            (session["user_id"], month),
        ).fetchall()

        alerts = []
        for r in spend_rows:
            cat = r["category"]
            total = float(r["total"])
            # Expenses are negative. Alert when expense magnitude exceeds budget.
            if cat in budget_map and total <= -abs(budget_map[cat]):
                alerts.append({
                    "category": cat,
                    "month": month,
                    "budget": budget_map[cat],
                    "spent": abs(total),
                    "message": f"Budget exceeded for {cat} ({month})."
                })

        return jsonify({"month": month, "alerts": alerts})

    @app.get("/budgets")
    @login_required
    def budgets():
        db = get_db()
        rows = db.execute(
            "SELECT category, budget_amount FROM budgets WHERE user_id = ? ORDER BY category ASC",
            (session["user_id"],),
        ).fetchall()
        return render_template("budgets.html", rows=rows)

    @app.post("/budgets/upsert")
    @login_required
    def budgets_upsert():
        category = (request.form.get("category") or "").strip()
        budget_raw = (request.form.get("budget") or "").strip()
        try:
            budget = float(budget_raw)
        except ValueError:
            flash("Budget must be a number.", "error")
            return redirect(url_for("budgets"))

        if not category:
            flash("Category is required.", "error")
            return redirect(url_for("budgets"))

        db = get_db()
        db.execute(
            """
            INSERT INTO budgets (user_id, category, budget_amount)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, category) DO UPDATE SET budget_amount = excluded.budget_amount
            """,
            (session["user_id"], category, budget),
        )
        db.commit()
        flash("Budget saved.", "success")
        return redirect(url_for("budgets"))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
