from flask import Blueprint, flash, redirect, render_template, request, url_for
from extensions import mysql
from routes.auth_routes import login_required, admin_required

academic_bp = Blueprint("academic", __name__)


@academic_bp.route("/courses")
@login_required
def courses():
    cur = mysql.connection.cursor()
    cur.execute(
        """
        SELECT c.id, c.code, c.name, c.department, c.credits,
               COUNT(g.id) as enrollment_count
        FROM courses c
        LEFT JOIN grades g ON c.code = g.course_code
        GROUP BY c.id, c.code, c.name, c.department, c.credits
        ORDER BY c.department, c.code
        """
    )
    all_courses = cur.fetchall()

    cur.execute("SELECT DISTINCT department FROM courses ORDER BY department")
    departments = [row[0] for row in cur.fetchall()]
    cur.close()

    return render_template(
        "courses.html",
        courses=all_courses,
        departments=departments,
    )


@academic_bp.route("/courses/add", methods=["POST"])
@admin_required
def add_course():
    code = request.form.get("code", "").strip().upper()
    name = request.form.get("name", "").strip()
    department = request.form.get("department", "").strip()
    credits = request.form.get("credits", 3, type=int)

    if not code or not name or not department:
        flash("Course code, name, and department are required.", "danger")
        return redirect(url_for("academic.courses"))

    cur = mysql.connection.cursor()
    try:
        cur.execute(
            """
            INSERT INTO courses (code, name, department, credits)
            VALUES (%s, %s, %s, %s)
            """,
            (code, name, department, credits),
        )
        mysql.connection.commit()
        flash(f"Course {code} added successfully!", "success")
    except Exception as e:
        flash(f"Error adding course: {e}", "danger")
    finally:
        cur.close()

    return redirect(url_for("academic.courses"))


@academic_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
@admin_required
def delete_course(course_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM courses WHERE id = %s", (course_id,))
    mysql.connection.commit()
    cur.close()
    flash("Course deleted successfully.", "info")
    return redirect(url_for("academic.courses"))


@academic_bp.route("/analytics")
@login_required
def analytics():
    cur = mysql.connection.cursor()

    # 1. Total students & average GPA
    cur.execute("SELECT COUNT(*), COALESCE(AVG(gpa), 0) FROM students")
    total_students, avg_gpa = cur.fetchone()

    # 2. Department counts
    cur.execute(
        """
        SELECT department, COUNT(*)
        FROM students
        GROUP BY department
        ORDER BY COUNT(*) DESC
        """
    )
    dept_distribution = cur.fetchall()

    # 3. Status counts
    cur.execute(
        """
        SELECT status, COUNT(*)
        FROM students
        GROUP BY status
        """
    )
    status_distribution = cur.fetchall()

    # 4. Grade distribution
    cur.execute(
        """
        SELECT grade, COUNT(*)
        FROM grades
        GROUP BY grade
        ORDER BY grade
        """
    )
    grade_distribution = cur.fetchall()

    # 5. Course enrollments
    cur.execute(
        """
        SELECT course_code, course_name, COUNT(*)
        FROM grades
        GROUP BY course_code, course_name
        ORDER BY COUNT(*) DESC
        LIMIT 5
        """
    )
    popular_courses = cur.fetchall()

    cur.close()

    return render_template(
        "analytics.html",
        total_students=total_students,
        avg_gpa=round(float(avg_gpa), 2),
        dept_distribution=dept_distribution,
        status_distribution=status_distribution,
        grade_distribution=grade_distribution,
        popular_courses=popular_courses,
    )
