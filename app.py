from flask import Flask, render_template, request, redirect, session
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "geu_secret"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect("database.db")

def init_db():
    con = get_db()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        year TEXT,
        semester TEXT,
        department TEXT,
        interests TEXT,
        email TEXT,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        department TEXT,
        date TEXT,
        day TEXT,
        time TEXT,
        poster TEXT,
        reg_link TEXT
    )
    """)

    con.commit()
    con.close()

init_db()

# ---------- HOME ----------
@app.route("/")
def index():
    return render_template("index.html")

# ---------- USER REGISTER ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data = (
            request.form["name"],
            request.form["year"],
            request.form["semester"],
            request.form["department"],
            request.form["interests"],
            request.form["email"],
            request.form["password"]
        )

        con = get_db()
        cur = con.cursor()
        cur.execute("""
        INSERT INTO users VALUES (NULL,?,?,?,?,?,?,?)
        """, data)
        con.commit()
        con.close()

        return redirect("/login")

    return render_template("register.html")

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        # ADMIN LOGIN
        if email == "admin@geu.ac.in" and password == "admin123":
            session["admin"] = True
            return redirect("/admin")

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
        user = cur.fetchone()
        con.close()

        if user:
            session["user_id"] = user[0]
            return redirect("/dashboard")

    return render_template("login.html")

# ---------- USER DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    con = get_db()
    cur = con.cursor()

    cur.execute("SELECT * FROM users WHERE id=?", (session["user_id"],))
    user = cur.fetchone()

    cur.execute("SELECT * FROM events")
    events = cur.fetchall()
    con.close()

    interests = user[5].split(",")

    recommended = []
    for e in events:
        score = 0
        if e[3] == user[4]:
            score += 3
        if any(i.strip().lower() in e[1].lower() for i in interests):
            score += 5
        recommended.append((e, score))

    recommended.sort(key=lambda x: x[1], reverse=True)

    return render_template(
        "dashboard.html",
        user=user,
        events=events,
        recommended=recommended
    )

# ---------- EVENT DETAIL ----------
@app.route("/event/<int:id>")
def event_detail(id):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM events WHERE id=?", (id,))
    event = cur.fetchone()
    con.close()
    return render_template("event_detail.html", event=event)

# ---------- ADMIN PANEL ----------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "admin" not in session:
        return redirect("/login")

    con = get_db()
    cur = con.cursor()

    if request.method == "POST":
        poster = request.files["poster"]
        filename = secure_filename(poster.filename)
        poster.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        data = (
            request.form["title"],
            request.form["description"],
            request.form["department"],
            request.form["date"],
            request.form["day"],
            request.form["time"],
            filename,
            request.form["reg_link"]
        )

        cur.execute("""
        INSERT INTO events VALUES (NULL,?,?,?,?,?,?,?,?)
        """, data)
        con.commit()

    cur.execute("SELECT * FROM events")
    events = cur.fetchall()
    con.close()

    return render_template("admin.html", events=events)

# ---------- DELETE EVENT ----------
@app.route("/admin/delete/<int:id>")
def delete_event(id):
    if "admin" not in session:
        return redirect("/login")

    con = get_db()
    cur = con.cursor()
    cur.execute("DELETE FROM events WHERE id=?", (id,))
    con.commit()
    con.close()

    return redirect("/admin")

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
