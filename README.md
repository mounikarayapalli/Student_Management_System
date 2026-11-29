# StudentHub — Comprehensive Student Management & Academic Analytics System

StudentHub is a modern, responsive web application built with **Flask**, **MySQL**, and **Bootstrap 5**. Designed for educational institutions and academic departments, it streamlines student records management, course enrollment, grade tracking, and bulk data operations, paired with real-time interactive analytical dashboards.

---

## 🌟 Key Features

### 1. Core Student Lifecycle Management
* **Full CRUD Operations**: Register, view, update, and manage student profiles seamlessly.
* **Academic Profiles**: Track departments, degree programs, GPA, enrollment status (`Active` / `Inactive`), and contact information.
* **Smart Search & Multi-Criteria Filtering**: Filter by department or status, search across names, emails, and phone numbers in real time, with server-side pagination.

### 2. Academic & Curriculum Management
* **Course Catalog**: Maintain course codes, titles, academic departments, and credit hours.
* **Grade Book & Performance History**: Record and calculate subject marks (0–100) and letter grades (`A+`, `A`, `B+`, `B`, `C`) per semester.
* **Student Academic Records**: View consolidated academic transcripts with grades linked directly to student profiles.

### 3. Data Engineering & Bulk Operations
* **CSV Ingestion Pipeline**: Ingest student rosters in bulk from UTF-8 `.csv` files with validation and automatic duplicate email skipping.
* **Data Extraction & Export**: Download structured `.csv` snapshots of all or filtered student records for external reporting in Excel, Pandas, or BI tools.
* **Sample CSV Template**: Built-in template generator to ensure hassle-free data preparation.

### 4. Role-Based Access Control (RBAC) & Security
* **User Authentication**: Secure session-based authentication backed by `Werkzeug` cryptographic password hashing.
* **Hierarchical Roles**:
  * **Admin**: Complete system control — user management, course addition/deletion, bulk imports, and record deletions.
  * **Faculty**: Student review, grade entry, and curriculum exploration.
  * **Student**: Profile inspection and performance tracking.
* **Zero Hardcoded Secrets**: Fully environment-variable-driven configuration for safe deployment.

### 5. Interactive Analytics & Dashboard Visualizations
* **Chart.js Powered Insights**:
  * **Department Distribution (Doughnut Chart)**: Visual representation of enrollment across engineering departments.
  * **Status Distribution (Bar Chart)**: Active vs. inactive academic standing overview.
  * **Grade Distribution & Popular Courses**: Deep analytics module showing institutional performance trends.
* **Live KPI Counters**: Real-time stats for total enrolled students, active standing count, total active courses, and mean GPA.

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.12+, Flask 3.x, Flask-MySQLdb, mysqlclient |
| **Database** | MySQL 8.x / MariaDB |
| **Frontend** | HTML5, Jinja2 Templates, Bootstrap 5.3, Custom CSS |
| **Data Visualizations** | Chart.js |
| **Security & Utilities** | Werkzeug Security, Python-Dotenv, Native CSV Streaming |

---

## 🗄️ Database Architecture

The application automatically checks and updates your database schema on startup via `init_db.py`.

```
┌──────────────┐          ┌──────────────┐
│    users     │          │   courses    │
├──────────────┤          ├──────────────┤
│ id (PK)      │          │ id (PK)      │
│ username     │          │ code (UK)    │
│ email (UK)   │          │ name         │
│ password_hash│          │ department   │
│ role         │          │ credits      │
│ created_at   │          │ created_at   │
└──────────────┘          └──────────────┘
                                  │
┌──────────────┐          ┌───────▼──────┐
│   students   │ 1      N │    grades    │
├──────────────┼──────────┤──────────────┤
│ id (PK)      │          │ id (PK)      │
│ name         │          │ student_id   │
│ email (UK)   │          │ course_code  │
│ phone        │          │ course_name  │
│ department   │          │ grade        │
│ course       │          │ marks        │
│ gpa          │          │ semester     │
│ status       │          │ created_at   │
│ created_at   │          └──────────────┘
│ updated_at   │
└──────────────┘
```

---

## 🚀 Getting Started (Local Setup)

### Prerequisites
* **Python 3.10+** installed
* **MySQL Server** installed and running locally or remotely

### 1. Clone Repository
```bash
git clone https://github.com/mounikarayapalli/Student_Management_System.git
cd Student_Management_System
```

### 2. Create and Activate Virtual Environment
* **On Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
* **On macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy the example environment file and customize your database credentials:
```bash
cp .env.example .env
```

Open `.env` in any text editor:
```ini
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=STUDENT_MANAGEMENT_DB
SECRET_KEY=change-this-to-a-secure-random-string
PORT=5000
```

### 5. Create Database (If Not Already Created)
In your MySQL client:
```sql
CREATE DATABASE IF NOT EXISTS STUDENT_MANAGEMENT_DB;
```
*(The tables and default seed data are initialized automatically when you start the Flask application).*

### 6. Run the Application
```bash
python app.py
```
Open your browser and navigate to **`http://127.0.0.1:5000`** (or the port specified in console output).

---

## 🔑 Default Credentials

A default administrator account is generated automatically on initial startup:

| Role | Username | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin` | `admin123` |

> *Tip: You can also register additional accounts with specific roles (Admin, Faculty, Student) at `/register`.*

---

## 🌐 Production & Cloud Deployment Guide

When deploying to platforms like **Render**, **Railway**, **Heroku**, or **AWS EC2**, set the following environment variables in your deployment dashboard:

### Required Environment Variables

| Variable | Description | Example / Recommended Value |
| :--- | :--- | :--- |
| `MYSQL_HOST` | Hostname of your managed MySQL server | `aws.rds.amazonaws.com` |
| `MYSQL_USER` | MySQL database user | `db_user` |
| `MYSQL_PASSWORD` | MySQL database password | *(Your secure password)* |
| `MYSQL_DB` | Database schema name | `STUDENT_MANAGEMENT_DB` |
| `SECRET_KEY` | Cryptographic session signing key | *(Generated via `python -c "import secrets; print(secrets.token_hex(24))"`)* |
| `PORT` | Web server port (assigned automatically by host) | `5000` or `$PORT` |

### Production WSGI Server
For Linux containers, run using **Gunicorn**:
```bash
pip install gunicorn
gunicorn --bind 0.0.0.0:$PORT app:app
```

---

## 📁 Repository Structure

```text
Student_Management_System/
├── app.py                     # Application entrypoint & Blueprint registration
├── config.py                  # Environment-driven configuration loader
├── extensions.py              # Centralized MySQL instance
├── init_db.py                 # Non-destructive schema migration & seed manager
├── requirements.txt           # Python package requirements
├── .env.example               # Template for environment configuration
├── .gitignore                 # Excludes local caches, secrets, and venv
├── README.md                  # Comprehensive documentation
├── routes/
│   ├── auth_routes.py         # Login, Registration, Logout & RBAC guards
│   ├── student_routes.py      # Student CRUD, Search, Pagination & CSV Pipelines
│   └── academic_routes.py     # Course catalog, Academic grades & Analytics
├── static/
│   └── css/style.css          # Unified styling for layout, charts, badges & tables
└── templates/
    ├── index.html             # Dashboard with Chart.js analytics & directory
    ├── student_detail.html    # Profile view, transcript table & Add Grade modal
    ├── student_form.html      # Responsive Add/Edit student form
    ├── courses.html           # Academic curriculum catalog & course creation
    ├── analytics.html         # In-depth institutional performance charts
    ├── bulk_operations.html   # CSV upload pipeline & export management
    ├── login.html             # Authentication sign-in portal
    └── register.html          # New user registration portal
```

---

## 🛡️ License

This project is licensed under the MIT License. Feel free to adapt and expand for your academic or institutional needs.
