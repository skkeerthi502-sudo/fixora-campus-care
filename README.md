# Fixora – Smart Campus Maintenance & Complaint Management System

Flask + MySQL + Bootstrap 5. Students report campus problems (with photo), admin assigns them to
maintenance staff, staff update the work, and everyone can track the status.

## Setup (Windows / VS Code)

1. **Install** Python 3.12, MySQL Server + MySQL Workbench 8.0.
2. **Create the database** – open `database.sql` in MySQL Workbench and run it (Ctrl+Shift+Enter).
3. **Edit `config.py`** – set `DB_PASSWORD` to your MySQL root password.
4. **Open the folder in VS Code**, then in the terminal:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
5. Open **http://127.0.0.1:5000** in Google Chrome. (Internet is needed once for Bootstrap, icons and fonts CDN.)

## Default admin (created automatically on first run)

| Email | Password |
|-------|----------|
| admin@fixora.com | admin123 |

Change it in `config.py` *before* the first run if you want different details.

## How to test the full flow

1. Log in as **Admin** → *Maintenance staff* → add a technician (email + password).
2. Register a **Student** account → *Submit complaint* (choose a category, add a photo).
3. Admin → *All complaints* → open it → set **Under Review**, then **Assigned** + choose the staff.
4. Log in as **Staff** (role tab: Staff) → *Assigned complaints* → set **In Progress**, then **Resolved** with remarks.
5. Student sees the live tracker + history on the complaint page. Admin → *Reports* shows the numbers.

## Status flow
Submitted → Under Review → Assigned → In Progress → Resolved (or Rejected with a reason).

## Security notes
Passwords are hashed (Werkzeug). Pages are protected by role. Uploads are limited to 5 MB images and
saved with random names. Before a real deployment: change `SECRET_KEY`, add CSRF protection (Flask-WTF) and turn off `debug`.
