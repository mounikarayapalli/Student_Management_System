from flask import Flask, session
from config import Config
from extensions import mysql
from init_db import init_database
from routes.student_routes import student_bp
from routes.auth_routes import auth_bp
from routes.academic_routes import academic_bp

app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Initialize MySQL with Flask
mysql.init_app(app)

# Initialize database schema safely
init_database(app)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(student_bp)
app.register_blueprint(academic_bp)


# Inject session context into all templates for clean UI rendering
@app.context_processor
def inject_user_context():
    return {
        "current_user": session.get("username"),
        "current_role": session.get("role"),
        "is_authenticated": "user_id" in session,
    }


if __name__ == "__main__":
    import os
    import socket

    def is_port_in_use(port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(("127.0.0.1", port)) == 0

    default_port = 5001 if is_port_in_use(5000) else 5000
    target_port = int(os.environ.get("PORT", default_port))
    print(f"Starting Student Management System on http://127.0.0.1:{target_port}")
    app.run(debug=True, port=target_port)
