import os

import psycopg
from flask import Flask, redirect, render_template_string, request, url_for

app = Flask(__name__)

PAGE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Student Registration</title>
</head>
<body>
    <h1>Student Registration - Version 3</h1>

    <form method="post">
        <p>
            <label for="name">Student name</label><br>
            <input id="name" name="name" placeholder="Student name"
                   maxlength="100" required>
        </p>
        <p>
            <label for="email">Email</label><br>
            <input id="email" name="email" type="email" placeholder="Email"
                   maxlength="200" required>
        </p>
        <p>
            <label for="phone">Student phone number</label><br>
            <input id="phone" name="phone" type="tel" placeholder="Phone number"
                   maxlength="20" required>
        </p>
        <p>
            <label for="course">Course</label><br>
            <input id="course" name="course" placeholder="Course"
                   maxlength="100" required>
        </p>
        <p>
            <label for="location">Location</label><br>
            <input id="location" name="location" placeholder="City or location"
                   maxlength="150" required>
        </p>
        <button type="submit">Save Student</button>
    </form>

    <h2>Registered Students</h2>
    <table border="1" cellpadding="8">
        <thead>
            <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Phone</th>
                <th>Course</th>
                <th>Location</th>
            </tr>
        </thead>
        <tbody>
            {% for student in students %}
            <tr>
                <td>{{ student[0] }}</td>
                <td>{{ student[1] }}</td>
                <td>{{ student[2] or "" }}</td>
                <td>{{ student[3] }}</td>
                <td>{{ student[4] or "" }}</td>
            </tr>
            {% else %}
            <tr>
                <td colspan="5">No students registered yet.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""


def connect_db():
    return psycopg.connect(
        host=os.environ["PGHOST"],
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
        port=5432,
        sslmode="require",
        connect_timeout=10,
    )


@app.route("/", methods=["GET", "POST"])
def home():
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(200) NOT NULL,
                    course VARCHAR(100) NOT NULL
                )
            """)
            # Safe upgrades for existing V1/V2 tables. Old rows may have NULL
            # for these new fields and are rendered as blank values.
            cursor.execute(
                "ALTER TABLE students ADD COLUMN IF NOT EXISTS phone VARCHAR(20)"
            )
            cursor.execute(
                "ALTER TABLE students ADD COLUMN IF NOT EXISTS location VARCHAR(150)"
            )

            if request.method == "POST":
                values = tuple(
                    request.form.get(field, "").strip()
                    for field in ("name", "email", "phone", "course", "location")
                )

                if not all(values):
                    return "Please complete all fields.", 400

                if any(
                    len(value) > limit
                    for value, limit in zip(values, (100, 200, 20, 100, 150))
                ):
                    return "One or more values are too long.", 400

                cursor.execute(
                    "INSERT INTO students (name, email, phone, course, location) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    values,
                )
            else:
                cursor.execute(
                    "SELECT name, email, phone, course, location "
                    "FROM students ORDER BY id DESC"
                )
                students = cursor.fetchall()

    if request.method == "POST":
        return redirect(url_for("home"))

    return render_template_string(PAGE, students=students)
