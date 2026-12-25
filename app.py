import os
import secrets
import sqlite3
from datetime import date, datetime
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE = os.environ.get("DATABASE_PATH", str(BASE_DIR / "pennywise.db"))
CATEGORIES = ["Food", "Travel", "Shopping", "Bills", "Salary", "Freelance", "Health", "Entertainment", "Education", "Other"]
TYPES = {"income", "expense"}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('income', 'expense')),
            amount REAL NOT NULL CHECK(amount > 0),
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            transaction_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_transactions_user_date
            ON transactions(user_id, transaction_date);
    """)
    db.commit()
    db.close()


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def validate_csrf():
    supplied = request.form.get("_csrf", "")
    if not supplied or not secrets.compare_digest(supplied, session.get("_csrf", "")):
        abort(400, description="Invalid or missing security token. Refresh and try again.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    @app.before_request
    def load_user():
        g.user = None
        if session.get("user_id"):
            g.user = get_db().execute(
                "SELECT id, username, email FROM users WHERE id = ?", (session["user_id"],)
            ).fetchone()

    @app.teardown_appcontext
    def close_db(error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.context_processor
    def inject_globals():
        return {"csrf_token": csrf_token, "categories": CATEGORIES}

    @app.route("/")
    def index():
        return redirect(url_for("dashboard") if g.user else url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            validate_csrf()
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if len(username) < 3 or len(username) > 40:
                flash("Username must be between 3 and 40 characters.", "error")
            elif "@" not in email or len(email) > 120:
                flash("Enter a valid email address.", "error")
            elif len(password) < 8:
                flash("Password must contain at least 8 characters.", "error")
            else:
                try:
                    cur = get_db().execute(
                        "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                        (username, email, generate_password_hash(password, method="pbkdf2:sha256"))
                    )
                    get_db().commit()
                    session.clear()
                    session["user_id"] = cur.lastrowid
                    flash("Your PennyWise account is ready!", "success")
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    flash("That username or email is already registered.", "error")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            validate_csrf()
            identity = request.form.get("identity", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE lower(username) = ? OR email = ?",
                (identity, identity)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                flash("Welcome back!", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username/email or password.", "error")
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        validate_csrf()
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()
        user_id = g.user["id"]
        totals = db.execute("""
            SELECT
              COALESCE(SUM(CASE WHEN kind='income' THEN amount END), 0) AS income,
              COALESCE(SUM(CASE WHEN kind='expense' THEN amount END), 0) AS expenses
            FROM transactions WHERE user_id=?
        """, (user_id,)).fetchone()
        recent = db.execute("""
            SELECT * FROM transactions WHERE user_id=?
            ORDER BY transaction_date DESC, id DESC LIMIT 6
        """, (user_id,)).fetchall()
        monthly = db.execute("""
            SELECT strftime('%Y-%m', transaction_date) AS month,
              SUM(CASE WHEN kind='income' THEN amount ELSE 0 END) AS income,
              SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END) AS expenses
            FROM transactions WHERE user_id=? AND transaction_date >= date('now','-5 months','start of month')
            GROUP BY month ORDER BY month
        """, (user_id,)).fetchall()
        category = db.execute("""
            SELECT category, SUM(amount) AS total FROM transactions
            WHERE user_id=? AND kind='expense'
            GROUP BY category ORDER BY total DESC
        """, (user_id,)).fetchall()
        return render_template("dashboard.html", totals=totals, recent=recent,
                               monthly=monthly, category=category,
                               balance=totals["income"] - totals["expenses"])

    def transaction_form_values():
        kind = request.form.get("kind", "")
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()[:120]
        raw_amount = request.form.get("amount", "").strip()
        txn_date = request.form.get("transaction_date", "")
        try:
            amount = float(raw_amount)
        except ValueError:
            amount = 0
        try:
            datetime.strptime(txn_date, "%Y-%m-%d")
            valid_date = True
        except ValueError:
            valid_date = False
        if kind not in TYPES or category not in CATEGORIES or amount <= 0 or amount > 1_000_000_000 or not valid_date:
            raise ValueError("Enter a valid type, category, positive amount and date.")
        return kind, amount, category, description, txn_date

    @app.route("/transactions")
    @login_required
    def transactions():
        rows = get_db().execute("""
            SELECT * FROM transactions WHERE user_id=?
            ORDER BY transaction_date DESC, id DESC
        """, (g.user["id"],)).fetchall()
        return render_template("transactions.html", transactions=rows)

    @app.route("/transactions/add", methods=["GET", "POST"])
    @login_required
    def add_transaction():
        if request.method == "POST":
            validate_csrf()
            try:
                values = transaction_form_values()
                get_db().execute("""
                    INSERT INTO transactions (user_id, kind, amount, category, description, transaction_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (g.user["id"], *values))
                get_db().commit()
                flash("Transaction added.", "success")
                return redirect(url_for("transactions"))
            except ValueError as exc:
                flash(str(exc), "error")
        return render_template("transaction_form.html", transaction=None, today=date.today().isoformat())

    @app.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_transaction(transaction_id):
        db = get_db()
        txn = db.execute("SELECT * FROM transactions WHERE id=? AND user_id=?",
                         (transaction_id, g.user["id"])).fetchone()
        if txn is None:
            abort(404)
        if request.method == "POST":
            validate_csrf()
            try:
                values = transaction_form_values()
                db.execute("""
                    UPDATE transactions SET kind=?, amount=?, category=?, description=?, transaction_date=?
                    WHERE id=? AND user_id=?
                """, (*values, transaction_id, g.user["id"]))
                db.commit()
                flash("Transaction updated.", "success")
                return redirect(url_for("transactions"))
            except ValueError as exc:
                flash(str(exc), "error")
        return render_template("transaction_form.html", transaction=txn, today=date.today().isoformat())

    @app.post("/transactions/<int:transaction_id>/delete")
    @login_required
    def delete_transaction(transaction_id):
        validate_csrf()
        cur = get_db().execute("DELETE FROM transactions WHERE id=? AND user_id=?",
                               (transaction_id, g.user["id"]))
        get_db().commit()
        flash("Transaction deleted." if cur.rowcount else "Transaction not found.", "info")
        return redirect(url_for("transactions"))

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="That page or transaction could not be found."), 404

    return app


app = create_app()
if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
