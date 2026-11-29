from werkzeug.security import generate_password_hash
from extensions import mysql


def init_database(app):
    """Initializes tables and schema migrations safely without dropping any data."""
    with app.app_context():
        try:
            cur = mysql.connection.cursor()

            # 1. Ensure students table has modern columns
            cur.execute("SHOW COLUMNS FROM students")
            cols = [col[0].lower() for col in cur.fetchall()]

            if "department" not in cols:
                cur.execute(
                    "ALTER TABLE students ADD COLUMN department VARCHAR(100) DEFAULT 'Computer Science'"
                )
            if "course" not in cols:
                cur.execute(
                    "ALTER TABLE students ADD COLUMN course VARCHAR(100) DEFAULT 'B.Tech'"
                )
            if "gpa" not in cols:
                cur.execute(
                    "ALTER TABLE students ADD COLUMN gpa DECIMAL(3,2) DEFAULT 3.65"
                )
            if "status" not in cols:
                cur.execute(
                    "ALTER TABLE students ADD COLUMN status VARCHAR(20) DEFAULT 'Active'"
                )
            if "updated_at" not in cols:
                cur.execute(
                    "ALTER TABLE students ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
                )

            # 2. Users table for Authentication & RBAC
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    role VARCHAR(20) NOT NULL DEFAULT 'admin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            # Seed default admin user if no users exist
            cur.execute("SELECT id FROM users WHERE username = %s", ("admin",))
            if not cur.fetchone():
                admin_pw_hash = generate_password_hash("admin123")
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role)
                    VALUES (%s, %s, %s, %s)
                    """,
                    ("admin", "admin@studenthub.com", admin_pw_hash, "admin"),
                )

            # 3. Courses table for Academic Management
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS courses (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    code VARCHAR(20) UNIQUE NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    department VARCHAR(100) NOT NULL,
                    credits INT DEFAULT 3,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            cur.execute("SELECT COUNT(*) FROM courses")
            if cur.fetchone()[0] == 0:
                sample_courses = [
                    ("CS101", "Data Structures & Algorithms", "Computer Science", 4),
                    ("CS102", "Database Management Systems", "Computer Science", 4),
                    ("IT201", "Cloud Computing & DevOps", "Information Technology", 3),
                    ("DE301", "Big Data Engineering & Pipelines", "Data Engineering", 4),
                    ("AI401", "Applied Machine Learning", "Artificial Intelligence", 4),
                    ("EC105", "Embedded Systems & IoT", "Electronics", 3),
                ]
                cur.executemany(
                    "INSERT INTO courses (code, name, department, credits) VALUES (%s, %s, %s, %s)",
                    sample_courses,
                )

            # 4. Grades table for Academic Management
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS grades (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id INT NOT NULL,
                    course_code VARCHAR(20) NOT NULL,
                    course_name VARCHAR(100) NOT NULL,
                    grade VARCHAR(5) NOT NULL,
                    marks INT NOT NULL,
                    semester VARCHAR(20) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
                )
                """
            )

            cur.execute("SELECT COUNT(*) FROM grades")
            if cur.fetchone()[0] == 0:
                # Check available student IDs
                cur.execute("SELECT id FROM students LIMIT 2")
                student_ids = [r[0] for r in cur.fetchall()]
                if student_ids:
                    sample_grades = [
                        (student_ids[0], "CS101", "Data Structures & Algorithms", "A+", 94, "Semester 1"),
                        (student_ids[0], "CS102", "Database Management Systems", "A", 88, "Semester 1"),
                    ]
                    if len(student_ids) > 1:
                        sample_grades.append((student_ids[1], "DE301", "Big Data Engineering & Pipelines", "A+", 96, "Semester 1"))
                    cur.executemany(
                        """
                        INSERT INTO grades (student_id, course_code, course_name, grade, marks, semester)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        sample_grades,
                    )

            mysql.connection.commit()
            cur.close()
            print("Database initialized successfully.")
        except Exception as e:
            print("Database initialization notice:", e)


if __name__ == "__main__":
    from app import app
    init_database(app)
