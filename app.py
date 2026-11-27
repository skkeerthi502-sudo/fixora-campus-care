"""
Fixora – Smart Campus Maintenance & Complaint Management System
Flask + MySQL.  Run with:  python app.py
"""
import os
import uuid
from datetime import datetime
from functools import wraps

import mysql.connector
from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.from_object("config")

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
CATEGORIES = [
    "Electrical Issues", "Classroom Issues", "Laboratory Issues",
    "Computer & Network Issues", "Water Supply Issues", "Furniture Issues",
    "Sanitation Issues", "Other Maintenance Issues",
]
CATEGORY_ICONS = {
    "Electrical Issues": "bi-lightning-charge",
    "Classroom Issues": "bi-easel",
    "Laboratory Issues": "bi-eyedropper",
    "Computer & Network Issues": "bi-pc-display",
    "Water Supply Issues": "bi-droplet",
    "Furniture Issues": "bi-box-seam",
    "Sanitation Issues": "bi-trash3",
    "Other Maintenance Issues": "bi-tools",
}
STATUSES = ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected"]
OPEN_STATUSES = ("Submitted", "Under Review", "Assigned", "In Progress")
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
ROLE_TABLE = {"student": "students", "admin": "admins", "staff": "staff"}
ROLE_HOME = {"student": "student_dashboard", "admin": "admin_dashboard", "staff": "staff_dashboard"}

COMPLAINT_SELECT = """
    SELECT c.*, s.name AS student_name, s.email AS student_email,
           s.roll_no, s.department, st.name AS staff_name
    FROM complaints c
    JOIN students s ON s.id = c.student_id
    LEFT JOIN staff st ON st.id = c.assigned_staff_id
"""


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------
def connect():
    return mysql.connector.connect(
        host=app.config["DB_HOST"], port=app.config["DB_PORT"],
        user=app.config["DB_USER"], password=app.config["DB_PASSWORD"],
        database=app.config["DB_NAME"], charset="utf8mb4",
    )


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None and db.is_connected():
        db.close()


def query(sql, args=(), one=False):
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    db = get_db()
    cur = db.cursor()
    cur.execute(sql, args)
    db.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id


def add_history(complaint_id, status, remarks, role, name):
    execute(
        "INSERT INTO complaint_history (complaint_id, status, remarks, changed_by_role, changed_by_name) "
        "VALUES (%s, %s, %s, %s, %s)",
        (complaint_id, status, remarks, role, name),
    )


def ensure_default_admin():
    """Create the default admin on first run (password is hashed)."""
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM admins")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO admins (name, email, password_hash) VALUES (%s, %s, %s)",
            (app.config["DEFAULT_ADMIN_NAME"], app.config["DEFAULT_ADMIN_EMAIL"],
             generate_password_hash(app.config["DEFAULT_ADMIN_PASSWORD"])),
        )
        conn.commit()
        print("[Fixora] Default admin account created successfully.")
    cur.close()
    conn.close()


# --------------------------------------------------------------------------
# Auth helpers, filters, context
# --------------------------------------------------------------------------
def login_required(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login", role=role))
            return view(*args, **kwargs)
        return wrapper
    return decorator


@app.template_filter("dt")
def fmt_datetime(value):
    if not value:
        return "—"
    return value.strftime("%d %b %Y, %I:%M %p") if isinstance(value, datetime) else str(value)


@app.template_filter("slug")
def slugify(value):
    return str(value).lower().replace(" ", "-")


@app.context_processor
def inject_globals():
    return dict(CATEGORIES=CATEGORIES, STATUSES=STATUSES, CATEGORY_ICONS=CATEGORY_ICONS,
                current_year=datetime.now().year)


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, title="We can't find that page",
                           message="The page or complaint you're looking for doesn't exist, or it isn't yours to view."), 404


@app.errorhandler(413)
def too_large(_e):
    flash("That image is too large. Please upload a file under 5 MB.", "danger")
    return redirect(request.referrer or url_for("index"))


@app.errorhandler(mysql.connector.Error)
def db_error(e):
    app.logger.exception("Database operation failed")
    return render_template(
        "error.html",
        code=500,
        title="Database connection problem",
        message="Something went wrong while connecting to the database. Please try again later."
    ), 500


# --------------------------------------------------------------------------
# Public pages: home, register, login, logout
# --------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        roll_no = f.get("roll_no", "").strip().upper()
        department = f.get("department", "").strip()
        phone = f.get("phone", "").strip()
        password = f.get("password", "")
        confirm = f.get("confirm_password", "")

        error = None
        if not all([name, email, roll_no, department, phone, password]):
            error = "Please fill in every field."
        elif "@" not in email or "." not in email:
            error = "Enter a valid email address."
        elif not (phone.isdigit() and len(phone) == 10):
            error = "Enter a 10-digit phone number."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif password != confirm:
            error = "Passwords do not match."
        elif query("SELECT id FROM students WHERE email=%s OR roll_no=%s", (email, roll_no), one=True):
            error = "An account with this email or roll number already exists."

        if error:
            flash(error, "danger")
            return render_template("register.html", form=f)

        execute(
            "INSERT INTO students (name, email, roll_no, department, phone, password_hash) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (name, email, roll_no, department, phone, generate_password_hash(password)),
        )
        flash("Account created! Log in to report your first issue.", "success")
        return redirect(url_for("login", role="student"))
    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    role = request.values.get("role", "student")
    if role not in ROLE_TABLE:
        role = "student"

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = query(f"SELECT * FROM {ROLE_TABLE[role]} WHERE email=%s", (email,), one=True)

        if user and check_password_hash(user["password_hash"], password):
            if role == "staff" and not user["is_active"]:
                flash("This staff account is deactivated. Contact the admin.", "danger")
                return render_template("login.html", role=role, email=email)
            session.clear()
            session["role"] = role
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash(f"Welcome back, {user['name'].split()[0]}!", "success")
            return redirect(url_for(ROLE_HOME[role]))

        flash("Incorrect email or password for the selected role.", "danger")
        return render_template("login.html", role=role, email=email)

    return render_template("login.html", role=role, email="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# --------------------------------------------------------------------------
# Student module
# --------------------------------------------------------------------------
@app.route("/student/dashboard")
@login_required("student")
def student_dashboard():
    uid = session["user_id"]
    rows = query("SELECT status, COUNT(*) AS n FROM complaints WHERE student_id=%s GROUP BY status", (uid,))
    by = {r["status"]: int(r["n"]) for r in rows}
    stats = {
        "total": sum(by.values()),
        "open": sum(by.get(s, 0) for s in OPEN_STATUSES),
        "resolved": by.get("Resolved", 0),
        "rejected": by.get("Rejected", 0),
    }
    recent = query(COMPLAINT_SELECT + " WHERE c.student_id=%s ORDER BY c.created_at DESC LIMIT 5", (uid,))
    return render_template("student/dashboard.html", stats=stats, recent=recent)


@app.route("/student/submit", methods=["GET", "POST"])
@login_required("student")
def submit_complaint():
    if request.method == "POST":
        f = request.form
        category = f.get("category", "")
        title = f.get("title", "").strip()
        location = f.get("location", "").strip()
        description = f.get("description", "").strip()
        image = request.files.get("image")

        error, filename = None, None
        if category not in CATEGORIES:
            error = "Please choose a complaint category."
        elif len(title) < 5:
            error = "Give your complaint a short title (at least 5 characters)."
        elif not location:
            error = "Tell us where the problem is (block, room or area)."
        elif len(description) < 10:
            error = "Describe the problem in at least 10 characters."
        elif image and image.filename:
            ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else ""
            if ext not in ALLOWED_EXT:
                error = "Image must be a PNG, JPG, GIF or WEBP file."
            else:
                filename = f"{uuid.uuid4().hex}.{ext}"

        if error:
            flash(error, "danger")
            return render_template("student/submit_complaint.html", form=f)

        if filename:
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        cid = execute(
            "INSERT INTO complaints (student_id, category, title, description, location, image) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (session["user_id"], category, title, description, location, filename),
        )
        add_history(cid, "Submitted", "Complaint submitted by student.", "student", session["user_name"])
        flash("Complaint submitted. You can track it from here.", "success")
        return redirect(url_for("student_complaint_details", cid=cid))
    return render_template("student/submit_complaint.html", form={})


@app.route("/student/complaints")
@login_required("student")
def my_complaints():
    status = request.args.get("status", "")
    sql = COMPLAINT_SELECT + " WHERE c.student_id=%s"
    args = [session["user_id"]]
    if status in STATUSES:
        sql += " AND c.status=%s"
        args.append(status)
    rows = query(sql + " ORDER BY c.created_at DESC", args)
    return render_template("student/my_complaints.html", complaints=rows, active=status)


@app.route("/student/complaint/<int:cid>")
@login_required("student")
def student_complaint_details(cid):
    c = query(COMPLAINT_SELECT + " WHERE c.id=%s AND c.student_id=%s", (cid, session["user_id"]), one=True)
    if not c:
        abort(404)
    history = query("SELECT * FROM complaint_history WHERE complaint_id=%s ORDER BY changed_at DESC, id DESC", (cid,))
    return render_template("student/complaint_details.html", c=c, history=history)


# --------------------------------------------------------------------------
# Admin module
# --------------------------------------------------------------------------
@app.route("/admin/dashboard")
@login_required("admin")
def admin_dashboard():
    rows = query("SELECT status, COUNT(*) AS n FROM complaints GROUP BY status")
    by = {r["status"]: int(r["n"]) for r in rows}
    stats = {
        "total": sum(by.values()),
        "new": by.get("Submitted", 0) + by.get("Under Review", 0),
        "active": by.get("Assigned", 0) + by.get("In Progress", 0),
        "resolved": by.get("Resolved", 0),
        "students": query("SELECT COUNT(*) AS n FROM students", one=True)["n"],
        "staff": query("SELECT COUNT(*) AS n FROM staff WHERE is_active=1", one=True)["n"],
    }
    recent = query(COMPLAINT_SELECT + " ORDER BY c.created_at DESC LIMIT 6")
    return render_template("admin/dashboard.html", stats=stats, by=by, recent=recent)


@app.route("/admin/complaints")
@login_required("admin")
def admin_complaints():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    q = request.args.get("q", "").strip()
    sql, args = COMPLAINT_SELECT + " WHERE 1=1", []
    if status in STATUSES:
        sql += " AND c.status=%s"
        args.append(status)
    if category in CATEGORIES:
        sql += " AND c.category=%s"
        args.append(category)
    if q:
        sql += " AND (c.title LIKE %s OR s.name LIKE %s OR c.location LIKE %s)"
        args += [f"%{q}%"] * 3
    rows = query(sql + " ORDER BY c.created_at DESC", args)
    return render_template("admin/complaints.html", complaints=rows, status=status, category=category, q=q)


@app.route("/admin/complaint/<int:cid>", methods=["GET", "POST"])
@login_required("admin")
def admin_complaint(cid):
    c = query(COMPLAINT_SELECT + " WHERE c.id=%s", (cid,), one=True)
    if not c:
        abort(404)

    if request.method == "POST":
        new_status = request.form.get("status", "")
        remarks = request.form.get("remarks", "").strip()
        staff_id = request.form.get("staff_id") or c["assigned_staff_id"]
        staff = query("SELECT id, name FROM staff WHERE id=%s", (staff_id,), one=True) if staff_id else None

        error = None
        if new_status not in STATUSES:
            error = "Choose a valid status."
        elif new_status in ("Assigned", "In Progress") and not staff:
            error = "Pick a maintenance staff member before assigning this complaint."
        elif new_status == "Rejected" and not remarks:
            error = "Add a reason so the student knows why it was rejected."

        if error:
            flash(error, "danger")
            return redirect(url_for("admin_complaint", cid=cid))

        execute(
            "UPDATE complaints SET status=%s, assigned_staff_id=%s, "
            "admin_remarks=COALESCE(NULLIF(%s, ''), admin_remarks), "
            "resolved_at=IF(%s='Resolved', COALESCE(resolved_at, NOW()), NULL) WHERE id=%s",
            (new_status, staff["id"] if staff else None, remarks, new_status, cid),
        )
        note = remarks or f"Status changed to {new_status}."
        if new_status == "Assigned":
            note = f"Assigned to {staff['name']}." + (f" {remarks}" if remarks else "")
        add_history(cid, new_status, note, "admin", session["user_name"])
        flash(f"Complaint #{cid} updated to {new_status}.", "success")
        return redirect(url_for("admin_complaint", cid=cid))

    history = query("SELECT * FROM complaint_history WHERE complaint_id=%s ORDER BY changed_at DESC, id DESC", (cid,))
    staff_list = query("SELECT id, name, specialization FROM staff WHERE is_active=1 ORDER BY name")
    return render_template("admin/complaint_detail.html", c=c, history=history, staff_list=staff_list)


@app.route("/admin/staff", methods=["GET", "POST"])
@login_required("admin")
def admin_staff():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            f = request.form
            name, email = f.get("name", "").strip(), f.get("email", "").strip().lower()
            phone, spec = f.get("phone", "").strip(), f.get("specialization", "").strip()
            password = f.get("password", "")
            if not all([name, email, phone, spec, password]):
                flash("Fill in every field to add a staff member.", "danger")
            elif len(password) < 6:
                flash("Staff password must be at least 6 characters.", "danger")
            elif query("SELECT id FROM staff WHERE email=%s", (email,), one=True):
                flash("A staff member with this email already exists.", "danger")
            else:
                execute("INSERT INTO staff (name, email, phone, specialization, password_hash) VALUES (%s,%s,%s,%s,%s)",
                        (name, email, phone, spec, generate_password_hash(password)))
                flash(f"{name} added to the maintenance team.", "success")
        elif action == "toggle":
            execute("UPDATE staff SET is_active = 1 - is_active WHERE id=%s", (request.form.get("staff_id"),))
            flash("Staff status updated.", "success")
        elif action == "delete":
            execute("DELETE FROM staff WHERE id=%s", (request.form.get("staff_id"),))
            flash("Staff member removed. Their complaints are now unassigned.", "info")
        return redirect(url_for("admin_staff"))

    staff = query("""
        SELECT st.*, COUNT(c.id) AS total,
               SUM(c.status='Resolved') AS resolved,
               SUM(c.status IN ('Assigned','In Progress')) AS active_jobs
        FROM staff st LEFT JOIN complaints c ON c.assigned_staff_id = st.id
        GROUP BY st.id ORDER BY st.name""")
    return render_template("admin/manage_staff.html", staff=staff)


@app.route("/admin/students", methods=["GET", "POST"])
@login_required("admin")
def admin_students():
    if request.method == "POST" and request.form.get("action") == "delete":
        execute("DELETE FROM students WHERE id=%s", (request.form.get("student_id"),))
        flash("Student and their complaints were removed.", "info")
        return redirect(url_for("admin_students"))
    students = query("""
        SELECT s.*, COUNT(c.id) AS total_complaints
        FROM students s LEFT JOIN complaints c ON c.student_id = s.id
        GROUP BY s.id ORDER BY s.created_at DESC""")
    return render_template("admin/manage_students.html", students=students)


@app.route("/admin/reports")
@login_required("admin")
def admin_reports():
    by_status = {r["status"]: int(r["n"]) for r in query("SELECT status, COUNT(*) AS n FROM complaints GROUP BY status")}
    by_category = query("SELECT category, COUNT(*) AS n FROM complaints GROUP BY category ORDER BY n DESC")
    workload = query("""
        SELECT st.name, st.specialization, COUNT(c.id) AS total, COALESCE(SUM(c.status='Resolved'),0) AS resolved
        FROM staff st LEFT JOIN complaints c ON c.assigned_staff_id = st.id
        GROUP BY st.id ORDER BY resolved DESC, total DESC""")
    avg = query("SELECT AVG(TIMESTAMPDIFF(HOUR, created_at, resolved_at)) AS h FROM complaints WHERE status='Resolved' AND resolved_at IS NOT NULL", one=True)
    total = sum(by_status.values())
    resolved = by_status.get("Resolved", 0)
    summary = {
        "total": total, "resolved": resolved,
        "pending": sum(by_status.get(s, 0) for s in OPEN_STATUSES),
        "rejected": by_status.get("Rejected", 0),
        "rate": round(resolved * 100 / total) if total else 0,
        "avg_hours": round(float(avg["h"]), 1) if avg and avg["h"] is not None else None,
    }
    return render_template("admin/reports.html", summary=summary, by_status=by_status,
                           by_category=by_category, workload=workload)


# --------------------------------------------------------------------------
# Maintenance staff module
# --------------------------------------------------------------------------
@app.route("/staff/dashboard")
@login_required("staff")
def staff_dashboard():
    sid = session["user_id"]
    by = {r["status"]: int(r["n"]) for r in
          query("SELECT status, COUNT(*) AS n FROM complaints WHERE assigned_staff_id=%s GROUP BY status", (sid,))}
    stats = {
        "total": sum(by.values()),
        "to_start": by.get("Assigned", 0),
        "in_progress": by.get("In Progress", 0),
        "completed": by.get("Resolved", 0),
    }
    todo = query(COMPLAINT_SELECT + " WHERE c.assigned_staff_id=%s AND c.status IN ('Assigned','In Progress') "
                 "ORDER BY c.updated_at DESC LIMIT 6", (sid,))
    return render_template("staff/dashboard.html", stats=stats, todo=todo)


@app.route("/staff/complaints")
@login_required("staff")
def staff_complaints():
    status = request.args.get("status", "")
    sql, args = COMPLAINT_SELECT + " WHERE c.assigned_staff_id=%s", [session["user_id"]]
    if status in STATUSES:
        sql += " AND c.status=%s"
        args.append(status)
    rows = query(sql + " ORDER BY c.updated_at DESC", args)
    return render_template("staff/assigned_complaints.html", complaints=rows, active=status)


@app.route("/staff/complaint/<int:cid>", methods=["GET", "POST"])
@login_required("staff")
def staff_update(cid):
    c = query(COMPLAINT_SELECT + " WHERE c.id=%s AND c.assigned_staff_id=%s", (cid, session["user_id"]), one=True)
    if not c:
        abort(404)

    if request.method == "POST":
        new_status = request.form.get("status", "")
        remarks = request.form.get("remarks", "").strip()
        if c["status"] not in ("Assigned", "In Progress"):
            flash("This complaint is already closed.", "warning")
        elif new_status not in ("In Progress", "Resolved"):
            flash("Choose In Progress or Resolved.", "danger")
        elif new_status == "Resolved" and not remarks:
            flash("Add resolution remarks before marking the complaint as completed.", "danger")
        else:
            execute(
                "UPDATE complaints SET status=%s, "
                "resolution_remarks=COALESCE(NULLIF(%s, ''), resolution_remarks), "
                "resolved_at=IF(%s='Resolved', NOW(), NULL) WHERE id=%s",
                (new_status, remarks, new_status, cid),
            )
            add_history(cid, new_status, remarks or "Work started on the issue.", "staff", session["user_name"])
            flash("Work status updated.", "success")
        return redirect(url_for("staff_update", cid=cid))

    history = query("SELECT * FROM complaint_history WHERE complaint_id=%s ORDER BY changed_at DESC, id DESC", (cid,))
    return render_template("staff/update_complaint.html", c=c, history=history)


if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    try:
        ensure_default_admin()
    except mysql.connector.Error as err:
        print("\n[Fixora] Could not connect to MySQL:", err)
        print("         1) Make sure MySQL is running  2) Run database.sql in MySQL Workbench  "
              "3) Fix DB_PASSWORD in config.py\n")
    app.run(debug=False)
