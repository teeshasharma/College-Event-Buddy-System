from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)

app.secret_key = "college_event_buddy_secret"


def get_database():
    connection = sqlite3.connect("college_event_buddy.db")
    connection.row_factory = sqlite3.Row
    return connection


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        department = request.form["department"]
        semester = request.form["semester"]

        connection = get_database()

        try:
            connection.execute(
                """
                INSERT INTO students
                (name, email, password, department, semester)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, email, password, department, semester)
            )

            connection.commit()

        except sqlite3.IntegrityError:
            connection.close()
            return "Email already registered!"

        connection.close()

        return "Registration successful!"

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_database()

        student = connection.execute(
            """
            SELECT *
            FROM students
            WHERE email = ? AND password = ?
            """,
            (email, password)
        ).fetchone()

        connection.close()

        if student:
            session["student_id"] = student["id"]
            session["student_name"] = student["name"]

            return redirect("/dashboard")

        return "Invalid email or password!"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect("/login")

    return render_template(
        "dashboard.html",
        student_name=session["student_name"]
    )


@app.route("/events")
def events():

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    events = connection.execute(
        "SELECT * FROM events"
    ).fetchall()

    connection.close()

    return render_template(
        "events.html",
        events=events
    )


@app.route("/register_event/<int:event_id>", methods=["POST"])
def register_event(event_id):

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    connection.execute(
        """
        INSERT INTO registrations
        (student_id, event_id)
        VALUES (?, ?)
        """,
        (session["student_id"], event_id)
    )

    connection.commit()
    connection.close()

    return "Successfully registered for the event!"



@app.route("/buddy")
def buddy():

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    buddies = connection.execute("""
        SELECT id, name, department, semester
        FROM students
        WHERE id != ?
        ORDER BY name
    """, (session["student_id"],)).fetchall()

    connection.close()

    return render_template(
        "buddy.html",
        buddies=buddies
    )


    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    buddies = connection.execute("""
        SELECT
             students.id,
             students.name,
             students.department,
             students.semester,
    events.name AS event_name
        FROM registrations
        JOIN students
            ON registrations.student_id = students.id
        JOIN events
            ON registrations.event_id = events.id
        WHERE registrations.event_id IN (
            SELECT event_id
            FROM registrations
            WHERE student_id = ?
        )
        AND registrations.student_id != ?
    """, (
        session["student_id"],
        session["student_id"]
    )).fetchall()

    connection.close()

    return render_template(
        "buddy.html",
        buddies=buddies
    )
@app.route("/connect/<int:buddy_id>")
def connect(buddy_id):

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    # Save the buddy connection
    connection.execute(
        """
        INSERT INTO connections (student_id, buddy_id)
        VALUES (?, ?)
        """,
        (
            session["student_id"],
            buddy_id
        )
    )

    connection.commit()

    # Get buddy's name
    buddy = connection.execute(
        "SELECT name FROM students WHERE id = ?",
        (buddy_id,)
    ).fetchone()

    connection.close()

    if buddy:
        return f"""
        <h1>✅ Buddy Request Sent!</h1>

        <p>
            Your request has been sent to {buddy["name"]}.
        </p>

        <p>
            <a href="/buddy">← Back to Find a Buddy</a>
        </p>

        <p>
            <a href="/connections">View My Connections</a>
        </p>
        """

    return "Buddy not found."

@app.route("/connections")
def connections():

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    connections = connection.execute("""

        SELECT
            students.name,
            students.department,
            students.semester,
            events.name AS event_name
        FROM connections
        JOIN students
            ON connections.buddy_id = students.id
        JOIN registrations
            ON connections.buddy_id = registrations.student_id
        JOIN events
            ON registrations.event_id = events.id
        WHERE connections.student_id = ?
    """, (session["student_id"],)).fetchall()

    connection.close()

    return render_template(
        "connections.html",
        connections=connections
    )
@app.route("/profile")
def profile():

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    student = connection.execute(
        """
        SELECT name, email, department, semester
        FROM students
        WHERE id = ?
        """,
        (session["student_id"],)
    ).fetchone()

    connection.close()

    return render_template(
        "profile.html",
        student=student
    )
@app.route("/admin")
def admin():

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    events = connection.execute(
        "SELECT * FROM events"
    ).fetchall()

    connection.close()

    return render_template(
        "admin.html",
        events=events
    )


@app.route("/admin/add_event", methods=["POST"])
def add_event():

    if "student_id" not in session:
        return redirect("/login")

    name = request.form["name"]
    description = request.form["description"]
    date = request.form["date"]
    location = request.form["location"]

    connection = get_database()

    connection.execute(
        """
        INSERT INTO events
        (name, description, date, location)
        VALUES (?, ?, ?, ?)
        """,
        (name, description, date, location)
    )

    connection.commit()
    connection.close()

    return redirect("/admin")


@app.route("/admin/delete_event/<int:event_id>", methods=["POST"])
def delete_event(event_id):

    if "student_id" not in session:
        return redirect("/login")

    connection = get_database()

    connection.execute(
        "DELETE FROM events WHERE id = ?",
        (event_id,)
    )

    connection.commit()
    connection.close()

    return redirect("/admin")
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)