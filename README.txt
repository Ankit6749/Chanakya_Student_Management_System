# Chanakya Science Classes - Student Management System

## Features
- Unique Student ID: CSC0001, CSC0002, ...
- Student name, class, father's name, mother's name, phone and admission date
- Multiple subjects per student
- Total fee, payment history, paid amount and remaining fee
- Daily attendance: Present / Absent / Leave
- Student search
- Dashboard with student count, fees and attendance
- Responsive web interface for laptop/mobile browser

## Requirements
- Python 3.10+ recommended
- MySQL Server
- MySQL Workbench is optional

## 1. Create the database
Open MySQL Workbench, open `setup.sql`, and run it.

## 2. Install Python packages
Open Command Prompt/Terminal in this folder:

    pip install -r requirements.txt

## 3. Set your MySQL password
Open `app.py` and change:

    "password": os.getenv("DB_PASSWORD", "YOUR_MYSQL_PASSWORD"),

to your MySQL root password.

Example:

    "password": os.getenv("DB_PASSWORD", "abc123"),

## 4. Start the software

    python app.py

Then open:

    http://127.0.0.1:5000

On the same Wi-Fi, other devices can use your computer's local IP, for example:

    http://192.168.1.10:5000

## Important
This first version is intended for local use. Before putting it on the public internet, add login/authentication, backups, HTTPS and proper production deployment.

## Next upgrades
- Login for admin/teachers
- Edit/delete student
- Fee receipt PDF
- Excel/PDF reports
- WhatsApp fee reminders
- Student photos
- Test/exam marks
- Batch/timing management
- Parent login
- Online/cloud database
