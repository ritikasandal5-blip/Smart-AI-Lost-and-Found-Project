from difflib import SequenceMatcher
from ast import Delete
import email

from werkzeug.utils import secure_filename
from flask import Flask, render_template
from flask import Flask, render_template, request, redirect, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "lostfound123"

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Create upload folder if not exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Create database
def init_db():
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    # Users table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    # Items table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT,
        description TEXT,
        category TEXT,
        status TEXT,
        phone TEXT,
        email TEXT,        
        image TEXT,
        embedding TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return render_template("index.html")
# ---------------- Register ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, password)
            )
            conn.commit()
            conn.close()

            return redirect("/login")

        except:
            conn.close()
            return "Email already exists!"

    return render_template("register.html")


# ---------------- Login ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = user[1]      # Store name
            return redirect("/dashboard")
        else:
            return "Invalid Email or Password"

    return render_template("login.html")


# ---------------- Dashboard ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")

    return render_template("dashboard.html")

# ---------------- Report Lost Item ----------------

@app.route("/lost", methods=["GET", "POST"])
def lost():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        item = request.form["item_name"]
        desc = request.form["description"]
        category = request.form["category"]
        phone = request.form["phone"]
        email = request.form["email"]

        image = request.files["image"]
        filename = ""

        if image and image.filename != "":
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()

        cur.execute("""
INSERT INTO items(
    item_name,
    description,
    category,
    status,
    phone,
    email,
    image
)
VALUES(?,?,?,?,?,?,?)
""",
        (
            item,
            desc,
            category,
            "Lost",
            phone,
            email,
            filename
        ))

        conn.commit()
        print("Lost item saved successfully")
        conn.close()

        return redirect("/view_lost")

    return render_template("lost.html")

#----------------- Delete Item ----------------

@app.route("/delete/<int:item_id>")
def delete_item(item_id):

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("DELETE FROM items WHERE id=?", (item_id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard")


# ---------------- Report Found Item ----------------

@app.route("/found", methods=["GET", "POST"])
def found():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        item = request.form["item_name"]
        desc = request.form["description"]
        category = request.form["category"]
        phone = request.form["phone"]
        email = request.form.get("email")


        image = request.files["image"]
        filename = ""

        if image and image.filename != "":
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()

        cur.execute("""
INSERT INTO items(
    item_name,
    description,
    category,
    status,
    phone,
    email,
    image
)
VALUES(?,?,?,?,?,?,?)
""",
(
    item,
    desc,
    category,
    "Found",
    phone,
    email,
    filename
))

        conn.commit()
        print("Found item saved successfully")
        conn.close()


        return redirect("/view_found")

    return render_template("found.html")

#---------------- Uploaded File Route ----------------

from flask import send_from_directory

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory('uploads', filename)
# ---------------- View Lost Items ----------------

@app.route("/view_lost")
def view_lost():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM items WHERE status='Lost' ORDER BY id DESC")

    items = cur.fetchall()
    print(items)

    conn.close()
    

    return render_template("items.html",
                           items=items,
                           title="Lost Items")


# ---------------- View Found Items ----------------

@app.route("/view_found")
def view_found():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM items WHERE status='Found' ORDER BY id DESC")

    items = cur.fetchall()

    conn.close()

    return render_template("items.html",
                           items=items,
                           title="Found Items")

#---------------- Match Lost and Found Items ----------------

@app.route("/match")
def match():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT l.item_name, l.description, f.item_name, f.description
        FROM items l, items f
        WHERE l.status='Lost'
        AND f.status='Found'
    """)

    rows = cur.fetchall()
    conn.close()

    matches = []

    for lost_name, lost_desc, found_name, found_desc in rows:

        # name similarity
        name_score = SequenceMatcher(None, lost_name.lower(), found_name.lower()).ratio()

        # description similarity
        desc_score = SequenceMatcher(None, lost_desc.lower(), found_desc.lower()).ratio()

        # final weighted score (IMPORTANT)
        score = (name_score * 0.6 + desc_score * 0.4) * 100

        if score > 40:   # threshold
            matches.append({
                "lost": lost_name,
                "found": found_name,
                "score": round(score, 2)
            })

    return render_template("match.html", matches=matches)

#---------------- Search Items ----------------

@app.route("/search", methods=["GET", "POST"])
def search():

    if "user" not in session:
        return redirect("/login")

    items = []

    if request.method == "POST":

        keyword = request.form["item_name"]

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()

        cur.execute("""
        SELECT * FROM items
        WHERE item_name LIKE ?
        """, ('%' + keyword + '%',))

        items = cur.fetchall()

        conn.close()

    return render_template("search.html", items=items)


# ---------------- Logout ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)