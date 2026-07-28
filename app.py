from flask import Flask, render_template, request, flash
import os
import re
from datetime import date
from datetime import datetime
from pathlib import Path
import mysql.connector
from flask import redirect, url_for

app = Flask(__name__)

def load_local_env():
    """Load local development values from .env without overriding Render variables."""
    env_file = Path(__file__).with_name(".env")
    if not env_file.exists():
        return

    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


load_local_env()
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "studyhall-local-secret")


def get_db_connection():
    """Create a database connection using environment variables."""
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        port=int(os.environ.get("DB_PORT", 3306)),
    )

@app.route("/")
def dashboard():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    # Total students
    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total = cursor.fetchone()["total"]

    # AC students
    cursor.execute("SELECT COUNT(*) AS ac FROM students WHERE room_type='AC'")
    ac = cursor.fetchone()["ac"]

    # AC Locker
    cursor.execute("SELECT COUNT(*) AS locker FROM students WHERE room_type='AC Locker'")
    locker = cursor.fetchone()["locker"]

    # Non AC
    cursor.execute("SELECT COUNT(*) AS nonac FROM students WHERE room_type='Non AC'")
    nonac = cursor.fetchone()["nonac"]

    # Pending fee count
    cursor.execute("SELECT COUNT(*) AS pending FROM students WHERE pending_fee > 0")
    pending = cursor.fetchone()["pending"]

    # Due in last 7 days count
    cursor.execute("SELECT joining_date FROM students")
    students = cursor.fetchall()

    due7_count = 0
    today = date.today()

    for s in students:
        join_date = s["joining_date"]

        if join_date:
            if isinstance(join_date, str):
                join_date = datetime.strptime(join_date, "%Y-%m-%d").date()

            days = (today - join_date).days

            if days <= 7:
                due7_count += 1

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        ac=ac,
        locker=locker,
        nonac=nonac,
        pending=pending,
        due7_count=due7_count
        
    )




@app.route("/addStudents")
def add_student():
    return render_template("addStudents.html", today=date.today().strftime("%Y-%m-%d"))

@app.route("/saveStudent", methods=["POST"])
def save_student():

    try:
        name = request.form["name"]
        phone = request.form["phone"]
        gender = request.form["gender"]
        address = request.form["address"]
        room_type = request.form["room_type"]
        seat_no = request.form["seat_no"]
        joining_date = request.form["joining_date"]
        monthly_fee = request.form["monthly_fee"]
        paid_fee = request.form["paid_fee"]

        # Server-side validation
        if not joining_date:
            return "❌ Validation error: Joining date is required"

        try:
            selected_date = datetime.strptime(joining_date, "%Y-%m-%d").date()
        except ValueError:
            return "❌ Validation error: Joining date must be a valid date"

        today = date.today()
        if selected_date > today:
            return "❌ Validation error: Joining date cannot be tomorrow or a future date"

        if not re.fullmatch(r"[A-Za-z ]+", name):
            return "❌ Validation error: Name must contain only letters and spaces"

        if not re.fullmatch(r"\d{10}", phone):
            return "❌ Validation error: Phone must be exactly 10 digits"

        if not re.fullmatch(r"\d+", str(seat_no)):
            return "❌ Validation error: Seat number must be numeric"

        seat_int = int(seat_no)
        if seat_int < 1 or seat_int > 250:
            return "❌ Validation error: Seat number must be between 1 and 250"

        # numeric fee fields conversion with safe defaults
        try:
            monthly_fee_int = int(monthly_fee) if monthly_fee != "" else 0
            paid_fee_int = int(paid_fee) if paid_fee != "" else 0
        except ValueError:
            return "❌ Validation error: Fees must be numeric"

        pending_fee = monthly_fee_int - paid_fee_int

        conn = get_db_connection()

        cursor = conn.cursor()

        # CHECK SEAT
        cursor.execute("SELECT * FROM students WHERE seat_no = %s", (seat_no,))
        existing = cursor.fetchone()

        if existing:
            conn.close()
            return f"❌ Seat {seat_no} is already booked!"

        # INSERT
        query = """
        INSERT INTO students
        (name, phone, gender, address, room_type, seat_no, joining_date, monthly_fee, paid_fee, pending_fee, fee_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """

        status = "Pending" if pending_fee > 0 else "Paid"

        values = (
            name, phone, gender, address, room_type,
            seat_no, joining_date,
            monthly_fee_int, paid_fee_int,
            pending_fee, status
        )

        cursor.execute(query, values)
        conn.commit()
        conn.close()

        flash(f"Student {name} saved successfully!", "success")
        return redirect(url_for("dashboard"))

    except Exception as e:
        return f"❌ Error: {str(e)}"
    


@app.route("/ac_students")
def ac_students():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students WHERE room_type='AC'")

    data = cursor.fetchall()

    conn.close()

    return render_template("ac_students.html", students=data)

@app.route("/ac_locker")
def ac_locker():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students WHERE room_type='AC Locker'")

    data = cursor.fetchall()

    conn.close()

    return render_template("ac_locker.html", students=data)


@app.route("/non_ac")
def non_ac():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students WHERE room_type='Non AC'")

    data = cursor.fetchall()

    conn.close()

    return render_template("non_ac.html", students=data)


@app.route("/pending_fee")
def pending_fee():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students WHERE pending_fee > 0")

    data = cursor.fetchall()

    conn.close()

    return render_template("pending_fee.html", students=data)



@app.route("/mark_paid/<int:id>", methods=["POST"])
def mark_paid(id):

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE students
        SET paid_fee = monthly_fee,
            pending_fee = 0,
            fee_status = 'Paid'
        WHERE id = %s
    """, (id,))

    conn.commit()
    updated = cursor.rowcount
    cursor.close()
    conn.close()

    if updated:
        flash("Payment updated successfully. The student has been marked as paid.", "success")
    else:
        flash("Payment could not be updated because the student was not found.", "danger")

    return redirect(url_for("dashboard"))




@app.route("/due7days")
def due7days():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students")

    data = cursor.fetchall()

    result = []

    today = date.today()

    for s in data:
        join_date = s["joining_date"]

        if join_date:
            if isinstance(join_date, str):
                join_date = datetime.strptime(join_date, "%Y-%m-%d").date()

            days = (today - join_date).days

            if days <= 7:
                s["days_left"] = 7 - days
                result.append(s)

    conn.close()

    return render_template("due7days.html", students=result)


@app.route("/seats")
def seats():

    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()

    today = date.today()

    for s in students:
        if s["joining_date"]:

            join_date = s["joining_date"]

            # handle string date safely
            if isinstance(join_date, str):
                join_date = datetime.strptime(join_date, "%Y-%m-%d").date()

            days_used = (today - join_date).days

            # IMPORTANT: safe fallback
            s["days_left"] = max(0, 7 - days_used)

    conn.close()

    return render_template("seats.html", students=students)

@app.route("/delete_seat")
def delete_seat():
    return render_template("delete_seat.html")
    

@app.route('/delete_student', methods=['POST'])
def delete_student():

    seat_no = request.form['seat_no']

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM students WHERE seat_no=%s",
        (seat_no,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect('/')



app.run(debug=True)