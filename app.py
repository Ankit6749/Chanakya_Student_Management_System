# Chanakya Science Classes - Updated app.py
# Fee rule: ₹36,000 per selected subject per year.
# Each student can select a different combination of subjects.

from flask import Flask, request, redirect, url_for, render_template_string, flash
import mysql.connector
import os
from datetime import date

app = Flask(__name__)
app.secret_key = "chanakya-change-this-secret-key"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
"password": os.getenv("DB_PASSWORD", ""),  
"database": os.getenv("DB_NAME", "chanakya_coaching"),
}

FEE_PER_SUBJECT = 36000

def db():
    return mysql.connector.connect(**DB_CONFIG)

def query(sql, params=(), fetch=True):
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall() if fetch else None
    conn.commit()
    cur.close()
    conn.close()
    return rows
def init_db():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            student_code VARCHAR(20) UNIQUE NOT NULL,
            student_name VARCHAR(100) NOT NULL,
            class_name VARCHAR(20) NOT NULL,
            father_name VARCHAR(100),
            mother_name VARCHAR(100),
            phone VARCHAR(15),
            admission_date DATE,
            total_fee DECIMAL(10,2) DEFAULT 0,
            status VARCHAR(20) DEFAULT 'Active'
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            subject_id INT AUTO_INCREMENT PRIMARY KEY,
            subject_name VARCHAR(50) NOT NULL UNIQUE
        )
    """)

    cur.execute("""
        INSERT IGNORE INTO subjects (subject_name) VALUES
        ('Mathematics'),
        ('Science'),
        ('English'),
        ('Social Science'),
        ('Computer Science')
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_subjects (
            student_id INT,
            subject_id INT,
            PRIMARY KEY (student_id, subject_id),
            FOREIGN KEY (student_id)
                REFERENCES students(student_id)
                ON DELETE CASCADE,
            FOREIGN KEY (subject_id)
                REFERENCES subjects(subject_id)
                ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fee_payments (
            payment_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            payment_date DATE NOT NULL,
            payment_mode VARCHAR(20),
            remarks VARCHAR(255),
            FOREIGN KEY (student_id)
                REFERENCES students(student_id)
                ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            attendance_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            attendance_date DATE NOT NULL,
            status ENUM('Present','Absent','Leave') NOT NULL,
            FOREIGN KEY (student_id)
                REFERENCES students(student_id)
                ON DELETE CASCADE,
            UNIQUE (student_id, attendance_date)
        )
    """)

    conn.commit()
    cur.close()
    conn.close()


init_db()


def subject_count(student_id):
    return query(
        "SELECT COUNT(*) AS c FROM student_subjects WHERE student_id=%s",
        (student_id,)
    )[0]["c"]

def annual_fee(student_id):
    return subject_count(student_id) * FEE_PER_SUBJECT

BASE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} - Chanakya Science Classes</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Arial,sans-serif;background:#f4f6f9;color:#222}
nav{background:#172554;color:white;padding:14px 22px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
nav a{color:white;text-decoration:none;font-weight:600}
.brand{font-size:20px;margin-right:auto}
.container{max-width:1200px;margin:25px auto;padding:0 16px}
h1,h2{color:#172554}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:15px}
.card{background:white;padding:20px;border-radius:12px;box-shadow:0 2px 8px #0001}
.num{font-size:28px;font-weight:bold;margin-top:8px}
.btn{display:inline-block;background:#172554;color:white;padding:9px 14px;border:0;border-radius:7px;text-decoration:none;cursor:pointer}
.btn.green{background:#15803d}
input,select{width:100%;padding:10px;border:1px solid #cbd5e1;border-radius:7px;margin:5px 0 12px}
input[type=checkbox]{width:auto;margin-right:6px}
label{font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.subject-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}
table{width:100%;border-collapse:collapse;background:white;margin-top:15px}
th,td{padding:10px;border-bottom:1px solid #e2e8f0;text-align:left}
th{background:#e2e8f0}
.alert{padding:12px;background:#dcfce7;border-radius:7px;margin-bottom:15px}
.small{font-size:13px;color:#64748b}
</style>
</head>
<body>
<nav>
<div class="brand">CHANAKYA SCIENCE CLASSES</div>
<a href="{{ url_for('dashboard') }}">Dashboard</a>
<a href="{{ url_for('students') }}">Students</a>
<a href="{{ url_for('add_student') }}">+ Add Student</a>
<a href="{{ url_for('fees') }}">Fees</a>
<a href="{{ url_for('attendance') }}">Attendance</a>
</nav>
<div class="container">
{% with messages=get_flashed_messages() %}
{% for m in messages %}<div class="alert">{{ m }}</div>{% endfor %}
{% endwith %}
{{ body|safe }}
</div>
</body>
</html>
"""

def page(title, body, **ctx):
    return render_template_string(
        BASE,
        title=title,
        body=render_template_string(body, **ctx),
        **ctx
    )

@app.route("/")
def dashboard():
    total_students = query("SELECT COUNT(*) AS c FROM students")[0]["c"]
    collected = query("SELECT COALESCE(SUM(amount),0) AS total FROM fee_payments")[0]["total"]

    students = query("SELECT student_id FROM students")
    total_annual = sum(annual_fee(s["student_id"]) for s in students)
    pending = total_annual - collected

    today_total = query(
        "SELECT COUNT(*) AS c FROM attendance WHERE attendance_date=%s",
        (date.today(),)
    )[0]["c"]
    today_present = query(
        "SELECT COUNT(*) AS c FROM attendance WHERE attendance_date=%s AND status='Present'",
        (date.today(),)
    )[0]["c"]
    today_att = round(today_present / today_total * 100, 2) if today_total else 0

    body = """
    <h1>Dashboard</h1>
<div style="text-align:center; margin:20px 0 30px;">
    <img src="{{ url_for('static', filename='teacher.jpeg') }}"
         alt="Teacher"
         style="width:160px; height:160px; object-fit:cover; border-radius:50%; border:5px solid #1d3166;">
    <h2 style="margin-top:12px;">Avinash Kumar Singh</h2>
    <p style="margin-top:5px; font-size:18px;">Chanakya Science Classes</p>
</div>
    <div class="cards">
      <div class="card">Total Students<div class="num">{{ total_students }}</div></div>
      <div class="card">Fees Collected<div class="num">₹{{ "%.0f"|format(collected) }}</div></div>
      <div class="card">Annual Fees Due<div class="num">₹{{ "%.0f"|format(total_annual) }}</div></div>
      <div class="card">Fees Pending<div class="num">₹{{ "%.0f"|format(pending) }}</div></div>
      <div class="card">Today's Attendance<div class="num">{{ today_att }}%</div></div>
    </div>
    <br>
    <a class="btn" href="{{ url_for('add_student') }}">Add New Student</a>
    """
    return page("Dashboard", body,
                total_students=total_students,
                collected=collected,
                total_annual=total_annual,
                pending=pending,
                today_att=today_att)

@app.route("/students")
def students():
    search = request.args.get("search", "").strip()
    class_name = request.args.get("class_name", "").strip()

    if search:
        rows = query("""
            SELECT s.*,
                   COUNT(DISTINCT ss.subject_id) AS subject_count,
                   COALESCE(SUM(f.amount), 0) AS paid
            FROM students s
            LEFT JOIN student_subjects ss
                ON s.student_id = ss.student_id
            LEFT JOIN fee_payments f
                ON s.student_id = f.student_id
            WHERE s.student_code LIKE %s
               OR s.student_name LIKE %s
               OR s.class_name LIKE %s
            GROUP BY s.student_id
            ORDER BY s.class_name, s.student_name
        """, (
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"
        ))
    else:
        rows = query("""
            SELECT s.*,
                   COUNT(DISTINCT ss.subject_id) AS subject_count,
                   COALESCE(SUM(f.amount), 0) AS paid
            FROM students s
            LEFT JOIN student_subjects ss
                ON s.student_id = ss.student_id
            LEFT JOIN fee_payments f
                ON s.student_id = f.student_id
            GROUP BY s.student_id
            ORDER BY s.class_name, s.student_name
        """)

    for x in rows:
        x["annual_fee"] = x["subject_count"] * FEE_PER_SUBJECT
        x["remaining"] = x["annual_fee"] - float(x["paid"] or 0)

    body = """
    <h1>Students</h1>

    <form method="get">
        <input type="text"
               name="search"
               placeholder="Search ID, name or class"
               value="{{ search }}">
        <button class="btn" type="submit">Search</button>
    </form>

<div style="margin:15px 0;">
    <label><b>Filter by Class:</b></label>

    <select id="classFilter" onchange="filterByClass()" style="padding:10px; margin-left:10px;">
        <option value="All">All Classes</option>
        <option value="4">Class 4</option>
        <option value="5">Class 5</option>
        <option value="6">Class 6</option>
        <option value="7">Class 7</option>
        <option value="8">Class 8</option>
        <option value="9">Class 9</option>
        <option value="10">Class 10</option>
        <option value="11">Class 11</option>
        <option value="12">Class 12</option>
    </select>
</div>

<table id="studentsTable">
        <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Class</th>
            <th>Subjects</th>
            <th>Annual Fee</th>
            <th>Paid</th>
            <th>Remaining</th>
            <th></th>
        </tr>

        {% for x in rows %}
        <tr>
            <td>{{ x.student_code }}</td>
            <td>{{ x.student_name }}</td>
            <td>{{ x.class_name }}</td>
            <td>{{ x.subject_count }}</td>
            <td>₹{{ "%.0f"|format(x.annual_fee) }}</td>
            <td>₹{{ "%.0f"|format(x.paid) }}</td>
            <td>₹{{ "%.0f"|format(x.remaining) }}</td>
            <td>
                <a class="btn"
href="{{ url_for('edit_student', sid=x.student_id) }}"                   View
                </a>
            </td>
        </tr>
        {% endfor %}
    </table>

<script>
function filterByClass() {
    var selectedClass = document.getElementById("classFilter").value;
    var table = document.getElementById("studentsTable");
    var rows = table.getElementsByTagName("tr");

    for (var i = 1; i < rows.length; i++) {
        var classCell = rows[i].getElementsByTagName("td")[2];

        if (classCell) {
            var studentClass = classCell.innerText.trim();

            if (selectedClass === "All" || studentClass === selectedClass) {
                rows[i].style.display = "";
            } else {
                rows[i].style.display = "none";
            }
        }
    }
}
</script>
"""

    return page("Students", body, rows=rows, search=search)



@app.route("/student/<int:sid>/edit", methods=["GET", "POST"])
def edit_student(sid):
    st_rows = query(
        "SELECT * FROM students WHERE student_id=%s",
        (sid,)
    )

    if not st_rows:
        flash("Student not found.")
        return redirect(url_for("students"))

    st = st_rows[0]

    batches = query("""
        SELECT *
        FROM batches
        WHERE status = 'Active'
        ORDER BY class_name, batch_name
    """)

    subjects = query(
        "SELECT * FROM subjects ORDER BY subject_name"
    )

    if request.method == "POST":
        selected = request.form.getlist("subjects")
        if not selected:
            flash("Please select at least one subject.")
            return redirect(url_for("edit_student", sid=sid))

        conn = db()
        cur = conn.cursor()

        # Remove the student's old subjects
        cur.execute(
            "DELETE FROM student_subjects WHERE student_id=%s",
            (sid,)
        )

        # Add the newly selected subjects
        for subject_id in selected:
            cur.execute(
                """
                INSERT INTO student_subjects
                (student_id, subject_id)
                VALUES (%s, %s)
                """,
                (sid, int(subject_id))
            )

        # ₹36,000 per selected subject per year
        annual_fee = 36000 * len(selected)

        cur.execute(
            """
            UPDATE students
            SET total_fee=%s
            WHERE student_id=%s
            """,
            (annual_fee, sid)
        )

        conn.commit()
        cur.close()
        conn.close()

        flash("Student subjects updated successfully.")
        return redirect(url_for("student", sid=sid))

    selected_rows = query(
        """
        SELECT subject_id
        FROM student_subjects
        WHERE student_id=%s
        """,
        (sid,)
    )

    selected_ids = {str(x["subject_id"]) for x in selected_rows}

    body = """
    <h1>Edit Student</h1>

    <h2>{{ st.student_name }}</h2>

    <form method="post">

        <h3>Select Subjects</h3>

        <div class="subject-grid">
        {% for s in subjects %}
            <label>
                <input type="checkbox"
                       name="subjects"
                       value="{{ s.subject_id }}"
                       {% if s.subject_id|string in selected_ids %}checked{% endif %}>
                {{ s.subject_name }}
            </label>
        {% endfor %}
        </div>

        <p><b>Fee: ₹36,000 per selected subject per year.</b></p>

        <button class="btn green">Save Changes</button>
        <a class="btn" href="{{ url_for('students') }}">
    Cancel
</a>

    </form>
        """

    return page(
        "Edit Student",
        body,
        st=st,
        subjects=subjects,
        selected_ids=selected_ids,
        batches=batches
    )


@app.route("/student/add", methods=["GET", "POST"])
def add_student():
    subjects = query("SELECT * FROM subjects ORDER BY subject_name")
    batches = query("""
        SELECT * FROM batches
        WHERE status = 'Active'
        ORDER BY class_name, batch_name
    """)

    if request.method == "POST":
        name = request.form["student_name"].strip()
        cls = request.form["class_name"].strip()
        batch_id = request.form["batch_id"]
        selected = request.form.getlist("subjects")

        if not name or not cls:
            flash("Student name and class are required.")
            return redirect(url_for("add_student"))

        if not selected:
            flash("Select at least one subject.")
            return redirect(url_for("add_student"))

        conn = db()
        cur = conn.cursor()

        cur.execute("""
    INSERT INTO students
    (student_code, student_name, class_name, batch_id, father_name,
     mother_name, phone, admission_date, total_fee)
    VALUES ('TEMP', %s, %s, %s, %s, %s, %s, %s, 0)
""", (
    name,
    cls,
    int(batch_id),
    request.form.get("father_name"),
    request.form.get("mother_name"),
    request.form.get("phone"),
    request.form.get("admission_date") or date.today()
))

        sid = cur.lastrowid
        code = f"CSC{sid:04d}"

        cur.execute(
            "UPDATE students SET student_code=%s WHERE student_id=%s",
            (code, sid)
        )

        for sub in selected:
            cur.execute(
                "INSERT INTO student_subjects(student_id, subject_id) VALUES(%s,%s)",
                (sid, int(sub))
            )

        conn.commit()
        cur.close()
        conn.close()

        total = len(selected) * FEE_PER_SUBJECT
        flash(
            f"Student added: {code}. "
            f"{len(selected)} subject(s) × ₹36,000 = ₹{total:,} per year."
        )
        return redirect(url_for("student", sid=sid))

    body = """
    <h1>Add New Student</h1>

    <form method="post">
      <div class="grid">
        <div><label>Student Name *</label><input name="student_name" required></div>
        <div><label>Class *</label><input name="class_name" required></div>
<div>
    <label>Batch *</label>
    <select name="batch_id" required>
        <option value="">Select Batch</option>
        {% for b in batches %}
            <option value="{{ b.batch_id }}">{{ b.batch_name }}</option>
        {% endfor %}
    </select>
</div>
        <div><label>Father's Name</label><input name="father_name"></div>
        <div><label>Mother's Name</label><input name="mother_name"></div>
        <div><label>Phone</label><input name="phone"></div>
        <div><label>Admission Date</label>
          <input type="date" name="admission_date" value="{{ today }}">
        </div>
      </div>

      <h2>Select Subjects</h2>
      <div class="subject-grid">
      {% for s in subjects %}
        <label>
          <input type="checkbox" name="subjects" value="{{ s.subject_id }}">
          {{ s.subject_name }}
        </label>
      {% endfor %}
      </div>

      <p><b>Fee rule: ₹36,000 per selected subject per year.</b></p>
      <button class="btn green">Save Student</button>
    </form>
    """



    return page(
    "Add Student",
    body,
    subjects=subjects,
    batches=batches,
    today=date.today().isoformat()
)

@app.route("/fees", methods=["GET", "POST"])
def fees():
    students = query("""
        SELECT student_id, student_code, student_name
        FROM students ORDER BY student_name
    """)

    if request.method == "POST":
        sid = int(request.form["student_id"])
        amount = float(request.form["amount"])

        annual = annual_fee(sid)
        paid = query("""
            SELECT COALESCE(SUM(amount),0) AS total
            FROM fee_payments WHERE student_id=%s
        """, (sid,))[0]["total"]

        remaining = annual - paid

        if amount <= 0:
            flash("Payment must be greater than 0.")
            return redirect(url_for("fees"))

        if amount > remaining:
            flash(f"Payment cannot exceed remaining fee of ₹{remaining:,.2f}.")
            return redirect(url_for("fees"))

        query("""
            INSERT INTO fee_payments
            (student_id, amount, payment_date, payment_mode, remarks)
            VALUES(%s,%s,%s,%s,%s)
        """, (
            sid,
            amount,
            request.form["payment_date"],
            request.form.get("payment_mode"),
            request.form.get("remarks")
        ), fetch=False)

        flash("Fee payment saved.")
        return redirect(url_for("fees"))

    rows = query("""
        SELECT s.student_id, s.student_code, s.student_name,
               COUNT(DISTINCT ss.subject_id) AS subjects,
               COALESCE(SUM(f.amount),0) AS paid
        FROM students s
        LEFT JOIN student_subjects ss ON s.student_id=ss.student_id
        LEFT JOIN fee_payments f ON s.student_id=f.student_id
        GROUP BY s.student_id
        ORDER BY s.student_id DESC
    """)

    for r in rows:
        r["annual_fee"] = r["subjects"] * FEE_PER_SUBJECT
        r["remaining"] = r["annual_fee"] - r["paid"]

    body = """
    <h1>Fee Management</h1>

    <form method="post" class="card">
      <div class="grid">
        <div><label>Student</label>
          <select name="student_id" required>
          {% for s in students %}
            <option value="{{ s.student_id }}">{{ s.student_code }} - {{ s.student_name }}</option>
          {% endfor %}
          </select>
        </div>
        <div><label>Amount</label><input type="number" step="0.01" name="amount" required></div>
        <div><label>Date</label><input type="date" name="payment_date" value="{{ today }}" required></div>
        <div><label>Payment Mode</label>
          <select name="payment_mode">
            <option>Cash</option><option>UPI</option>
            <option>Bank Transfer</option><option>Cheque</option>
          </select>
        </div>
        <div><label>Remarks</label><input name="remarks"></div>
      </div>
      <button class="btn green">Record Payment</button>
    </form>

    <table>
      <tr><th>ID</th><th>Student</th><th>Subjects</th>
          <th>Annual Fee</th><th>Paid</th><th>Remaining</th></tr>
      {% for r in rows %}
      <tr>
        <td>{{ r.student_code }}</td><td>{{ r.student_name }}</td>
        <td>{{ r.subjects }}</td>
        <td>₹{{ "%.0f"|format(r.annual_fee) }}</td>
        <td>₹{{ "%.0f"|format(r.paid) }}</td>
        <td>₹{{ "%.0f"|format(r.remaining) }}</td>
      </tr>
      {% endfor %}
    </table>
    """
    return page("Fees", body, students=students, rows=rows,
                today=date.today().isoformat())

@app.route("/attendance", methods=["GET", "POST"])
def attendance():
    students = query("""
        SELECT student_id, student_code, student_name, class_name
        FROM students WHERE status='Active'
        ORDER BY class_name, student_name
    """)

    if request.method == "POST":
        d = request.form["attendance_date"]
        for s in students:
            status = request.form.get(f"status_{s['student_id']}")
            if status:
                query("""
                    INSERT INTO attendance(student_id, attendance_date, status)
                    VALUES(%s,%s,%s)
                    ON DUPLICATE KEY UPDATE status=VALUES(status)
                """, (s["student_id"], d, status), fetch=False)
        flash("Attendance saved.")
        return redirect(url_for("attendance"))

    selected = request.args.get("date", date.today().isoformat())
    ex = query(
        "SELECT student_id,status FROM attendance WHERE attendance_date=%s",
        (selected,)
    )
    existing = {x["student_id"]: x["status"] for x in ex}

    body = """
    <h1>Attendance</h1>
    <form method="post">
      <label>Date</label>
      <input type="date" name="attendance_date" value="{{ selected }}" required>

      <table>
      <tr><th>ID</th><th>Student</th><th>Class</th><th>Status</th></tr>
      {% for s in students %}
      <tr>
        <td>{{ s.student_code }}</td><td>{{ s.student_name }}</td>
        <td>{{ s.class_name }}</td>
        <td>
          <select name="status_{{ s.student_id }}">
            <option value="">-- Select --</option>
            <option value="Present" {% if existing.get(s.student_id)=='Present' %}selected{% endif %}>Present</option>
            <option value="Absent" {% if existing.get(s.student_id)=='Absent' %}selected{% endif %}>Absent</option>
            <option value="Leave" {% if existing.get(s.student_id)=='Leave' %}selected{% endif %}>Leave</option>
          </select>
        </td>
      </tr>
      {% endfor %}
      </table><br>
      <button class="btn green">Save Attendance</button>
    </form>
    """
    return page("Attendance", body, students=students,
                selected=selected, existing=existing)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
