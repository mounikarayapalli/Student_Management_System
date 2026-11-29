import csv
import io
from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from extensions import mysql
from routes.auth_routes import login_required, admin_required

student_bp = Blueprint("students", __name__)


@student_bp.route("/")
@login_required
def home():
    search = request.args.get("search", "").strip()
    selected_dept = request.args.get("department", "").strip()
    selected_status = request.args.get("status", "").strip()
    sort_by = request.args.get("sort_by", "id")
    order = request.args.get("order", "desc").lower()

    # Pagination parameters
    page = max(1, request.args.get("page", 1, type=int))
    per_page = max(1, min(100, request.args.get("per_page", 6, type=int)))
    offset = (page - 1) * per_page

    # Allowed sorting columns to prevent SQL injection
    valid_sorts = {
        "id": "id",
        "name": "name",
        "email": "email",
        "phone": "phone",
        "department": "department",
        "gpa": "gpa",
        "status": "status",
    }
    sort_column = valid_sorts.get(sort_by, "id")
    sort_direction = "ASC" if order == "asc" else "DESC"

    cur = mysql.connection.cursor()

    # Query distinct departments for filtering
    cur.execute("SELECT DISTINCT department FROM students WHERE department IS NOT NULL AND department != '' ORDER BY department")
    departments = [row[0] for row in cur.fetchall()]

    # Build dynamic WHERE clause
    conditions = []
    params = []

    if search:
        search_term = f"%{search}%"
        conditions.append("(name LIKE %s OR email LIKE %s OR phone LIKE %s)")
        params.extend([search_term, search_term, search_term])

    if selected_dept:
        conditions.append("department = %s")
        params.append(selected_dept)

    if selected_status:
        conditions.append("status = %s")
        params.append(selected_status)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # Count total records matching filters
    count_sql = f"SELECT COUNT(*) FROM students {where_clause}"
    cur.execute(count_sql, tuple(params))
    total_matching = cur.fetchone()[0]

    # Fetch paginated students
    query_sql = f"""
        SELECT id, name, email, phone, department, course, gpa, status, created_at
        FROM students
        {where_clause}
        ORDER BY {sort_column} {sort_direction}
        LIMIT %s OFFSET %s
    """
    cur.execute(query_sql, tuple(params + [per_page, offset]))
    students = cur.fetchall()

    # Summary statistics for dashboard cards
    cur.execute("SELECT COUNT(*) FROM students")
    total_students = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM students WHERE status = 'Active'")
    active_students = cur.fetchone()[0]

    cur.execute("SELECT COALESCE(AVG(gpa), 0) FROM students")
    avg_gpa = round(float(cur.fetchone()[0]), 2)

    cur.execute("SELECT COUNT(*) FROM courses")
    total_courses = cur.fetchone()[0]

    # Analytics for Chart.js (department breakdown)
    cur.execute(
        """
        SELECT department, COUNT(*)
        FROM students
        WHERE department IS NOT NULL AND department != ''
        GROUP BY department
        ORDER BY COUNT(*) DESC
        """
    )
    dept_chart_data = cur.fetchall()
    dept_labels = [row[0] for row in dept_chart_data]
    dept_counts = [row[1] for row in dept_chart_data]

    # Status distribution for Chart.js
    cur.execute("SELECT status, COUNT(*) FROM students GROUP BY status")
    status_chart_data = cur.fetchall()
    status_labels = [row[0] for row in status_chart_data]
    status_counts = [row[1] for row in status_chart_data]

    cur.close()

    total_pages = max(1, (total_matching + per_page - 1) // per_page)

    return render_template(
        "index.html",
        students=students,
        total_students=total_students,
        total_matching=total_matching,
        active_students=active_students,
        avg_gpa=avg_gpa,
        total_courses=total_courses,
        search=search,
        selected_dept=selected_dept,
        selected_status=selected_status,
        departments=departments,
        sort_by=sort_by,
        order=order,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        dept_labels=dept_labels,
        dept_counts=dept_counts,
        status_labels=status_labels,
        status_counts=status_counts,
    )


@student_bp.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    cur = mysql.connection.cursor()
    cur.execute("SELECT DISTINCT department FROM courses ORDER BY department")
    departments = [row[0] for row in cur.fetchall()]
    cur.execute("SELECT code, name FROM courses ORDER BY name")
    courses = cur.fetchall()
    cur.close()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "Computer Science").strip()
        course = request.form.get("course", "B.Tech").strip()
        gpa = request.form.get("gpa", 3.5, type=float)
        status = request.form.get("status", "Active").strip()

        if not name or not email or not phone:
            flash("Name, email, and phone are required fields.", "danger")
            return (
                render_template(
                    "student_form.html",
                    student=request.form,
                    departments=departments,
                    courses=courses,
                    action_title="Add New Student",
                ),
                400,
            )

        cur = mysql.connection.cursor()
        try:
            cur.execute(
                """
                INSERT INTO students (name, email, phone, department, course, gpa, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (name, email, phone, department, course, gpa, status),
            )
            mysql.connection.commit()
            flash(f"Student '{name}' added successfully!", "success")
            cur.close()
            return redirect(url_for("students.home"))
        except Exception as e:
            mysql.connection.rollback()
            cur.close()
            flash(f"Error adding student: {e}", "danger")
            return (
                render_template(
                    "student_form.html",
                    student=request.form,
                    departments=departments,
                    courses=courses,
                    action_title="Add New Student",
                ),
                400,
            )

    return render_template(
        "student_form.html",
        student={},
        departments=departments,
        courses=courses,
        action_title="Add New Student",
    )


@student_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT DISTINCT department FROM courses ORDER BY department")
    departments = [row[0] for row in cur.fetchall()]
    cur.execute("SELECT code, name FROM courses ORDER BY name")
    courses = cur.fetchall()

    cur.execute(
        """
        SELECT id, name, email, phone, department, course, gpa, status
        FROM students
        WHERE id = %s
        """,
        (student_id,),
    )
    student = cur.fetchone()

    if not student:
        cur.close()
        flash("Student not found.", "warning")
        return redirect(url_for("students.home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "Computer Science").strip()
        course = request.form.get("course", "B.Tech").strip()
        gpa = request.form.get("gpa", 3.5, type=float)
        status = request.form.get("status", "Active").strip()

        if not name or not email or not phone:
            cur.close()
            flash("Name, email, and phone are required fields.", "danger")
            return render_template(
                "student_form.html",
                student=request.form,
                departments=departments,
                courses=courses,
                is_edit=True,
                student_id=student_id,
                action_title="Edit Student Information",
            )

        try:
            cur.execute(
                """
                UPDATE students
                SET name = %s, email = %s, phone = %s, department = %s,
                    course = %s, gpa = %s, status = %s
                WHERE id = %s
                """,
                (name, email, phone, department, course, gpa, status, student_id),
            )
            mysql.connection.commit()
            cur.close()
            flash(f"Student #{student_id} updated successfully!", "success")
            return redirect(url_for("students.view_student", student_id=student_id))
        except Exception as e:
            mysql.connection.rollback()
            cur.close()
            flash(f"Error updating student: {e}", "danger")
            return render_template(
                "student_form.html",
                student=request.form,
                departments=departments,
                courses=courses,
                is_edit=True,
                student_id=student_id,
                action_title="Edit Student Information",
            )

    student_dict = {
        "id": student[0],
        "name": student[1],
        "email": student[2],
        "phone": student[3],
        "department": student[4],
        "course": student[5],
        "gpa": student[6],
        "status": student[7],
    }
    cur.close()

    return render_template(
        "student_form.html",
        student=student_dict,
        departments=departments,
        courses=courses,
        is_edit=True,
        student_id=student_id,
        action_title="Edit Student Information",
    )


@student_bp.route("/students/<int:student_id>")
@login_required
def view_student(student_id):
    cur = mysql.connection.cursor()
    cur.execute(
        """
        SELECT id, name, email, phone, department, course, gpa, status, created_at, updated_at
        FROM students
        WHERE id = %s
        """,
        (student_id,),
    )
    student = cur.fetchone()

    if student is None:
        cur.close()
        flash("Student not found.", "warning")
        return redirect(url_for("students.home"))

    # Fetch academic grades for this student
    cur.execute(
        """
        SELECT id, course_code, course_name, grade, marks, semester, created_at
        FROM grades
        WHERE student_id = %s
        ORDER BY id DESC
        """,
        (student_id,),
    )
    grades = cur.fetchall()

    # Fetch available courses for adding new grade
    cur.execute("SELECT code, name FROM courses ORDER BY code")
    available_courses = cur.fetchall()

    cur.close()

    return render_template(
        "student_detail.html",
        student=student,
        grades=grades,
        available_courses=available_courses,
    )


@student_bp.route("/students/<int:student_id>/add-grade", methods=["POST"])
@login_required
def add_grade(student_id):
    course_code = request.form.get("course_code", "").strip()
    grade = request.form.get("grade", "A").strip()
    marks = request.form.get("marks", 85, type=int)
    semester = request.form.get("semester", "Semester 1").strip()

    cur = mysql.connection.cursor()
    cur.execute("SELECT name FROM courses WHERE code = %s", (course_code,))
    course_row = cur.fetchone()
    course_name = course_row[0] if course_row else course_code

    cur.execute(
        """
        INSERT INTO grades (student_id, course_code, course_name, grade, marks, semester)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (student_id, course_code, course_name, grade, marks, semester),
    )
    mysql.connection.commit()
    cur.close()

    flash("Academic grade added successfully!", "success")
    return redirect(url_for("students.view_student", student_id=student_id))


@student_bp.route("/students/<int:student_id>/delete", methods=["POST"])
@admin_required
def delete_student(student_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM students WHERE id = %s", (student_id,))
    mysql.connection.commit()
    cur.close()

    flash(f"Student #{student_id} was removed.", "info")
    return redirect(url_for("students.home"))


# -------------------------------------------------------------
# Data Engineering & Bulk Operations (Export & Import)
# -------------------------------------------------------------

@student_bp.route("/bulk-operations")
@login_required
def bulk_operations():
    return render_template("bulk_operations.html")


@student_bp.route("/students/export/csv")
@login_required
def export_csv():
    search = request.args.get("search", "").strip()
    selected_dept = request.args.get("department", "").strip()

    cur = mysql.connection.cursor()
    conditions = []
    params = []

    if search:
        search_term = f"%{search}%"
        conditions.append("(name LIKE %s OR email LIKE %s OR phone LIKE %s)")
        params.extend([search_term, search_term, search_term])

    if selected_dept:
        conditions.append("department = %s")
        params.append(selected_dept)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    sql = f"""
        SELECT id, name, email, phone, department, course, gpa, status, created_at
        FROM students
        {where_clause}
        ORDER BY id ASC
    """
    cur.execute(sql, tuple(params))
    rows = cur.fetchall()
    cur.close()

    # Build CSV output in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID",
        "Name",
        "Email",
        "Phone",
        "Department",
        "Course",
        "GPA",
        "Status",
        "Created At",
    ])

    for row in rows:
        writer.writerow(row)

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=students_export.csv"},
    )


@student_bp.route("/students/import/csv", methods=["POST"])
@admin_required
def import_csv():
    file = request.files.get("csv_file")
    if not file or not file.filename.endswith(".csv"):
        flash("Please upload a valid .csv file.", "danger")
        return redirect(url_for("students.bulk_operations"))

    try:
        stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
        reader = csv.DictReader(stream)

        # Normalize header keys to lowercase stripped
        if reader.fieldnames:
            reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]

        cur = mysql.connection.cursor()
        inserted_count = 0
        skipped_count = 0

        for row in reader:
            name = (row.get("name") or "").strip()
            email = (row.get("email") or "").strip()
            phone = (row.get("phone") or "").strip()
            department = (row.get("department") or "Computer Science").strip()
            course = (row.get("course") or "B.Tech").strip()
            gpa = float(row.get("gpa") or 3.5)
            status = (row.get("status") or "Active").strip()

            if not name or not email or not phone:
                skipped_count += 1
                continue

            # Check duplicate email
            cur.execute("SELECT id FROM students WHERE email = %s", (email,))
            if cur.fetchone():
                skipped_count += 1
                continue

            cur.execute(
                """
                INSERT INTO students (name, email, phone, department, course, gpa, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (name, email, phone, department, course, gpa, status),
            )
            inserted_count += 1

        mysql.connection.commit()
        cur.close()

        flash(
            f"Bulk import completed! Inserted {inserted_count} student records (Skipped: {skipped_count}).",
            "success" if inserted_count > 0 else "warning",
        )
    except Exception as e:
        flash(f"Error processing CSV file: {e}", "danger")

    return redirect(url_for("students.bulk_operations"))


@student_bp.route("/students/template/csv")
@login_required
def download_template():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Email", "Phone", "Department", "Course", "GPA", "Status"])
    writer.writerow(["Alex Johnson", "alex.j@example.com", "9876543210", "Computer Science", "B.Tech", 3.85, "Active"])
    writer.writerow(["Sarah Miller", "sarah.m@example.com", "9123456780", "Data Engineering", "B.Tech", 3.92, "Active"])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=students_import_template.csv"},
    )


@student_bp.route("/db-test")
def db_test():
    cur = mysql.connection.cursor()
    cur.execute("SELECT DATABASE()")
    database_name = cur.fetchone()[0]
    cur.close()
    return f"Connected successfully to: {database_name}"
