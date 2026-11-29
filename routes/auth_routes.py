import functools
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from extensions import mysql

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Decorator to require login for a view."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    """Decorator to require admin role for a view."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if session.get("role") != "admin":
            flash("Access denied: Admin privileges required.", "danger")
            return redirect(url_for("students.home"))
        return view(**kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username_or_email = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username_or_email or not password:
            flash("Username/Email and password are required.", "danger")
            return render_template("login.html")

        cur = mysql.connection.cursor()
        cur.execute(
            """
            SELECT id, username, email, password_hash, role
            FROM users
            WHERE username = %s OR email = %s
            LIMIT 1
            """,
            (username_or_email, username_or_email),
        )
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[3], password):
            session.clear()
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["email"] = user[2]
            session["role"] = user[4]
            flash(f"Welcome back, {user[1]} ({user[4].capitalize()})!", "success")
            next_url = request.args.get("next")
            return redirect(next_url or url_for("students.home"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "faculty").strip().lower()

        if role not in ["admin", "faculty", "student"]:
            role = "faculty"

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s",
            (username, email),
        )
        existing = cur.fetchone()

        if existing:
            cur.close()
            flash("Username or email already exists.", "danger")
            return render_template("register.html")

        hashed = generate_password_hash(password)
        cur.execute(
            """
            INSERT INTO users (username, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            """,
            (username, email, hashed, role),
        )
        mysql.connection.commit()
        cur.close()

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
