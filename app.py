
import os, sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "learniverse.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-production")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          full_name TEXT NOT NULL,
          email TEXT NOT NULL UNIQUE,
          password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('student','faculty')),
          department TEXT DEFAULT '',
          bio TEXT DEFAULT '',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS courses (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT NOT NULL, description TEXT DEFAULT '', department TEXT DEFAULT '',
          faculty_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS lectures (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
          title TEXT NOT NULL, description TEXT DEFAULT '', video_url TEXT NOT NULL,
          order_index INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS materials (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
          title TEXT NOT NULL, description TEXT DEFAULT '', file_url TEXT NOT NULL,
          file_type TEXT DEFAULT '', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        # Add a starter catalogue once so a fresh installation is ready to explore.
        demo_email = "faculty@learniverse.demo"
        demo_user = con.execute("SELECT id FROM users WHERE email=?", (demo_email,)).fetchone()
        if not demo_user:
            cur = con.execute(
                "INSERT INTO users(full_name,email,password_hash,role,department,bio) VALUES(?,?,?,?,?,?)",
                ("Learniverse Demo Faculty", demo_email,
                 generate_password_hash("Learniverse123!"), "faculty", "Computer Science",
                 "Sample instructor account for exploring the demo courses.")
            )
            demo_faculty_id = cur.lastrowid
        else:
            demo_faculty_id = demo_user["id"]

        samples = [
            {
                "title": "Python Programming Fundamentals",
                "department": "Computer Science",
                "description": "Learn Python from the basics: variables, data types, conditions, loops, functions and object-oriented programming.",
                "lectures": [
                    ("Introduction to Python", "Python setup, syntax and your first program."),
                    ("Variables and Data Types", "Numbers, strings, booleans and type conversion."),
                    ("Conditions, Loops and Functions", "Build reusable programs using control flow and functions.")
                ],
                "materials": [("Python Beginner Documentation", "Official Python tutorial and language reference.", "https://docs.python.org/3/tutorial/", "link")]
            },
            {
                "title": "Artificial Intelligence & Machine Learning",
                "department": "AI & ML",
                "description": "Understand AI and machine learning workflows, supervised learning, model evaluation and practical Python tools.",
                "lectures": [
                    ("Introduction to AI and ML", "Core concepts, applications and learning approaches."),
                    ("Supervised Learning", "Classification, regression and training data."),
                    ("Model Evaluation", "Train-test split, accuracy, precision, recall and overfitting.")
                ],
                "materials": [("Scikit-learn User Guide", "Reference for preprocessing, models and evaluation.", "https://scikit-learn.org/stable/user_guide.html", "link")]
            },
            {
                "title": "SQL & Database Management",
                "department": "Computer Science",
                "description": "Practice relational database concepts, table design, SQL queries, joins, grouping and normalization.",
                "lectures": [
                    ("Database Basics", "Tables, rows, columns, keys and relationships."),
                    ("SQL Queries and Joins", "SELECT, WHERE, ORDER BY and common join types."),
                    ("Grouping and Subqueries", "Aggregate functions, GROUP BY, HAVING and nested queries.")
                ],
                "materials": [("SQL Tutorial", "A beginner-friendly SQL learning reference.", "https://www.w3schools.com/sql/", "link")]
            },
            {
                "title": "Full Stack Web Development",
                "department": "Information Technology",
                "description": "Explore how websites work with HTML, CSS, JavaScript, HTTP, APIs and Python Flask.",
                "lectures": [
                    ("HTML and Page Structure", "Create accessible pages with semantic HTML."),
                    ("CSS and Responsive Design", "Style layouts for desktop and mobile screens."),
                    ("JavaScript and Web APIs", "Add interactivity and communicate with backend APIs.")
                ],
                "materials": [("MDN Web Development", "Guides and references for frontend web technologies.", "https://developer.mozilla.org/en-US/docs/Learn", "link")]
            },
            {
                "title": "Data Structures & Algorithms",
                "department": "Computer Science",
                "description": "Build problem-solving skills with arrays, linked lists, stacks, queues, trees, sorting and searching.",
                "lectures": [
                    ("Arrays and Linked Lists", "Understand linear data structures and their operations."),
                    ("Stacks and Queues", "Implement common abstract data types and use cases."),
                    ("Searching and Sorting", "Compare algorithm approaches and time complexity.")
                ],
                "materials": [("VisuAlgo", "Interactive visualizations of data structures and algorithms.", "https://visualgo.net/en", "link")]
            },
            {
                "title": "Cloud Computing Essentials",
                "department": "Cloud & DevOps",
                "description": "Learn cloud concepts, service models, virtualization, deployment basics and cloud security fundamentals.",
                "lectures": [
                    ("Cloud Computing Overview", "Cloud characteristics, benefits and deployment models."),
                    ("IaaS, PaaS and SaaS", "Compare the main cloud service models."),
                    ("Containers and Deployment", "Introduction to containers and application deployment.")
                ],
                "materials": [("Microsoft Azure Fundamentals", "Free learning path covering cloud concepts.", "https://learn.microsoft.com/en-us/training/azure/", "link")]
            }
        ]
        for sample in samples:
            exists = con.execute("SELECT id FROM courses WHERE title=? AND faculty_id=?",
                                 (sample["title"], demo_faculty_id)).fetchone()
            if exists:
                continue
            cur = con.execute(
                "INSERT INTO courses(title,description,department,faculty_id) VALUES(?,?,?,?)",
                (sample["title"], sample["description"], sample["department"], demo_faculty_id)
            )
            course_id = cur.lastrowid
            for index, (title, description) in enumerate(sample["lectures"], start=1):
                # Public sample videos are linked to YouTube search results, not fabricated video IDs.
                from urllib.parse import quote_plus
                video_url = "https://www.youtube.com/results?search_query=" + quote_plus(sample["title"] + " " + title)
                con.execute(
                    "INSERT INTO lectures(course_id,title,description,video_url,order_index) VALUES(?,?,?,?,?)",
                    (course_id, title, description, video_url, index)
                )
            for title, description, file_url, file_type in sample["materials"]:
                con.execute(
                    "INSERT INTO materials(course_id,title,description,file_url,file_type) VALUES(?,?,?,?,?)",
                    (course_id, title, description, file_url, file_type)
                )

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def role_required(role):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login"))
            if session.get("role") != role:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco

def get_course(course_id):
    with db() as con:
        row = con.execute("""SELECT c.*, u.full_name AS faculty_name
            FROM courses c JOIN users u ON u.id=c.faculty_id WHERE c.id=?""",(course_id,)).fetchone()
    if not row: abort(404)
    return row

@app.context_processor
def inject_user():
    return {"current_user": session.get("user_name"), "current_role": session.get("role")}

@app.route("/")
def home():
    with db() as con:
        courses = con.execute("""SELECT c.*,u.full_name faculty_name,
            (SELECT COUNT(*) FROM lectures l WHERE l.course_id=c.id) lecture_count
            FROM courses c JOIN users u ON u.id=c.faculty_id ORDER BY c.created_at DESC LIMIT 6""").fetchall()
    return render_template("home.html", courses=courses)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("full_name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        role=request.form.get("role","student")
        department=request.form.get("department","").strip()
        if not name or not email or len(password)<6 or role not in ("student","faculty"):
            flash("Enter all required details. Password must be at least 6 characters.", "danger")
        else:
            try:
                with db() as con:
                    cur=con.execute("INSERT INTO users(full_name,email,password_hash,role,department) VALUES(?,?,?,?,?)",
                        (name,email,generate_password_hash(password),role,department))
                    uid=cur.lastrowid
                session.update(user_id=uid,user_name=name,role=role)
                flash("Account created successfully.", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with this email already exists.", "danger")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        with db() as con:
            user=con.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        if user and check_password_hash(user["password_hash"],password):
            session.clear()
            session.update(user_id=user["id"],user_name=user["full_name"],role=user["role"])
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as con:
        if session["role"]=="faculty":
            courses=con.execute("""SELECT c.*,
              (SELECT COUNT(*) FROM lectures l WHERE l.course_id=c.id) lecture_count,
              (SELECT COUNT(*) FROM materials m WHERE m.course_id=c.id) material_count
              FROM courses c WHERE faculty_id=? ORDER BY created_at DESC""",(session["user_id"],)).fetchall()
        else:
            courses=con.execute("""SELECT c.*,u.full_name faculty_name,
              (SELECT COUNT(*) FROM lectures l WHERE l.course_id=c.id) lecture_count
              FROM courses c JOIN users u ON u.id=c.faculty_id ORDER BY c.created_at DESC""").fetchall()
    return render_template("dashboard.html", courses=courses)

@app.route("/course/<int:course_id>")
@login_required
def course_detail(course_id):
    course=get_course(course_id)
    with db() as con:
        lectures=con.execute("SELECT * FROM lectures WHERE course_id=? ORDER BY order_index,id",(course_id,)).fetchall()
        materials=con.execute("SELECT * FROM materials WHERE course_id=? ORDER BY created_at DESC",(course_id,)).fetchall()
    return render_template("course.html",course=course,lectures=lectures,materials=materials,
        is_owner=(course["faculty_id"]==session["user_id"]))

@app.route("/faculty/course/new", methods=["GET","POST"])
@role_required("faculty")
def create_course():
    if request.method=="POST":
        title=request.form.get("title","").strip()
        if title:
            with db() as con:
                con.execute("INSERT INTO courses(title,description,department,faculty_id) VALUES(?,?,?,?)",
                    (title,request.form.get("description","").strip(),request.form.get("department","").strip(),session["user_id"]))
            flash("Course created.", "success")
            return redirect(url_for("dashboard"))
        flash("Course title is required.", "danger")
    return render_template("course_form.html")

@app.route("/faculty/course/<int:course_id>/delete",methods=["POST"])
@role_required("faculty")
def delete_course(course_id):
    course=get_course(course_id)
    if course["faculty_id"]!=session["user_id"]: abort(403)
    with db() as con: con.execute("DELETE FROM courses WHERE id=?",(course_id,))
    flash("Course deleted.", "success")
    return redirect(url_for("dashboard"))

@app.route("/faculty/course/<int:course_id>/lecture",methods=["POST"])
@role_required("faculty")
def add_lecture(course_id):
    course=get_course(course_id)
    if course["faculty_id"]!=session["user_id"]: abort(403)
    title=request.form.get("title","").strip()
    video=request.form.get("video_url","").strip()
    if title and video:
        with db() as con:
            con.execute("INSERT INTO lectures(course_id,title,description,video_url,order_index) VALUES(?,?,?,?,?)",
                (course_id,title,request.form.get("description","").strip(),video,int(request.form.get("order_index") or 0)))
        flash("Lecture added.", "success")
    else: flash("Lecture title and video URL are required.", "danger")
    return redirect(url_for("course_detail",course_id=course_id))

@app.route("/faculty/lecture/<int:lecture_id>/delete",methods=["POST"])
@role_required("faculty")
def delete_lecture(lecture_id):
    with db() as con:
        row=con.execute("""SELECT l.*,c.faculty_id FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=?""",(lecture_id,)).fetchone()
        if not row: abort(404)
        if row["faculty_id"]!=session["user_id"]: abort(403)
        con.execute("DELETE FROM lectures WHERE id=?",(lecture_id,))
    flash("Lecture deleted.", "success")
    return redirect(url_for("course_detail",course_id=row["course_id"]))

@app.route("/faculty/course/<int:course_id>/material",methods=["POST"])
@role_required("faculty")
def add_material(course_id):
    course=get_course(course_id)
    if course["faculty_id"]!=session["user_id"]: abort(403)
    title=request.form.get("title","").strip()
    uploaded=request.files.get("file")
    link=request.form.get("file_url","").strip()
    file_url=""
    if uploaded and uploaded.filename:
        filename=secure_filename(uploaded.filename)
        unique=f"{session['user_id']}_{os.urandom(5).hex()}_{filename}"
        uploaded.save(os.path.join(UPLOAD_DIR,unique))
        file_url=url_for("uploaded_file",filename=unique)
        file_type=filename.rsplit(".",1)[-1].lower() if "." in filename else ""
    else:
        file_url=link
        file_type=request.form.get("file_type","").strip()
    if title and file_url:
        with db() as con:
            con.execute("INSERT INTO materials(course_id,title,description,file_url,file_type) VALUES(?,?,?,?,?)",
                (course_id,title,request.form.get("description","").strip(),file_url,file_type))
        flash("Study material added.", "success")
    else: flash("Provide a title and upload a file or enter a material URL.", "danger")
    return redirect(url_for("course_detail",course_id=course_id))

@app.route("/faculty/material/<int:material_id>/delete",methods=["POST"])
@role_required("faculty")
def delete_material(material_id):
    with db() as con:
        row=con.execute("""SELECT m.*,c.faculty_id FROM materials m JOIN courses c ON c.id=m.course_id WHERE m.id=?""",(material_id,)).fetchone()
        if not row: abort(404)
        if row["faculty_id"]!=session["user_id"]: abort(403)
        con.execute("DELETE FROM materials WHERE id=?",(material_id,))
    flash("Material deleted.", "success")
    return redirect(url_for("course_detail",course_id=row["course_id"]))

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR,filename,as_attachment=True)

@app.errorhandler(403)
def forbidden(e): return render_template("message.html",title="Access denied",message="You do not have permission to access this page."),403
@app.errorhandler(404)
def not_found(e): return render_template("message.html",title="Not found",message="The requested page or item does not exist."),404

init_db()
if __name__=="__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
