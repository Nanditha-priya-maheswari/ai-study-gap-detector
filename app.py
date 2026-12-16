import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Topic, TopicLesson, QuizQuestion, Assessment, Notification, AuditLog
from ai_engine import generate_gap_report
from lessons import get_lesson_for_topic

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "study-gap-detector-secret-key")

db_url = os.environ.get("DATABASE_URL", "").strip()
if not db_url:
    db_url = "sqlite:///study_gap.db"
elif db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

def role_required(required_role):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "user_id" not in session or session.get("role") != required_role:
                flash("Please log in with the proper role to access that page.", "danger")
                return redirect(url_for("login"))
            return f(*args, **kwargs)
        return wrapped
    return decorator

def seed_sample_data():
    if not db.session.execute(db.select(User)).first():
        admin = User(name="Admin User", email="admin@school.com", password_hash=generate_password_hash("admin123"), role="admin")
        teacher = User(name="Prof. Sharma", email="teacher@school.com", password_hash=generate_password_hash("teach123"), role="teacher")
        student = User(name="Rahul Kumar", email="rahul@school.com", password_hash=generate_password_hash("stud123"), role="student")
        db.session.add_all([admin, teacher, student])
        db.session.commit()

        t1 = Topic(subject="Data Structures", title="Arrays & Strings", importance=3, resource_title="Arrays Visual Guide", resource_link="https://visualgo.net/en/array")
        t2 = Topic(subject="Data Structures", title="Linked Lists", importance=5, resource_title="Pointer Basics Video & Practice", resource_link="https://visualgo.net/en/list")
        t3 = Topic(subject="Data Structures", title="Stacks & Queues", importance=3, resource_title="LIFO vs FIFO Notes", resource_link="https://www.geeksforgeeks.org/stack-data-structure/")
        t4 = Topic(subject="Data Structures", title="Trees & Recursion", importance=5, resource_title="Recursion Trace Worksheet", resource_link="https://visualgo.net/en/bst")
        db.session.add_all([t1, t2, t3, t4])
        db.session.commit()

        assessments = [
            Assessment(student_id=student.id, topic_id=t1.id, assessment_type="Quiz", score=85, status="completed"),
            Assessment(student_id=student.id, topic_id=t1.id, assessment_type="Assignment", score=90, status="completed"),
            Assessment(student_id=student.id, topic_id=t2.id, assessment_type="Quiz", score=45, status="completed"),
            Assessment(student_id=student.id, topic_id=t2.id, assessment_type="Topic Test", score=40, status="completed"),
            Assessment(student_id=student.id, topic_id=t3.id, assessment_type="Quiz", score=52, status="completed"),
            Assessment(student_id=student.id, topic_id=t3.id, assessment_type="Assignment", score=82, status="completed"),
            Assessment(student_id=student.id, topic_id=t4.id, assessment_type="Quiz", score=48, status="completed"),
            Assessment(student_id=student.id, topic_id=t4.id, assessment_type="Assignment", score=0, status="skipped"),
        ]
        db.session.add_all(assessments)
        db.session.commit()

    if not db.session.execute(db.select(Topic).where(Topic.subject == "Basic Maths")).first():
        kids_topics = [
            Topic(subject="Basic Maths", title="Fractions & Pizza Slices", importance=4, resource_title="Visual Fractions Guide", resource_link="https://www.mathsisfun.com/fractions.html"),
            Topic(subject="Basic Maths", title="Multiplication Basics", importance=5, resource_title="Times Tables Practice", resource_link="https://www.mathsisfun.com/tables.html"),
            Topic(subject="General Science", title="The Solar System", importance=3, resource_title="Planets Explorer for Kids", resource_link="https://spaceplace.nasa.gov/planets/en/")
        ]
        db.session.add_all(kids_topics)
        db.session.commit()

with app.app_context():
    db.create_all()
    seed_sample_data()

@app.route("/")
def index():
    if "role" in session:
        return redirect(url_for(f"{session['role']}_dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()

        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["user_email"] = user.email
            session["role"] = user.role
            db.session.add(AuditLog(actor_email=user.email, action=f"Logged in as {user.role}"))
            db.session.commit()
            return redirect(url_for(f"{user.role}_dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none():
            flash("This email is already registered. Please sign in.", "warning")
            return redirect(url_for("login"))

        new_student = User(name=name, email=email, password_hash=generate_password_hash(password), role="student")
        db.session.add(new_student)
        db.session.commit()

        db.session.add(Notification(user_id=new_student.id, message="Welcome! Pick any subject and topic from the dropdown above to take your first quiz."))
        db.session.add(AuditLog(actor_email=email, action="Self-registered as new student"))
        db.session.commit()

        session["user_id"] = new_student.id
        session["user_name"] = new_student.name
        session["user_email"] = new_student.email
        session["role"] = "student"
        return redirect(url_for("student_dashboard"))

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------- STUDENT DASHBOARD & LESSON QUIZ ----------------
@app.route("/student")
@role_required("student")
def student_dashboard():
    report = generate_gap_report(session["user_id"], viewer_email=session["user_email"], log_access=True)
    notifications = db.session.execute(
        db.select(Notification).where(Notification.user_id == session["user_id"]).order_by(Notification.created_at.desc())
    ).scalars().all()
    all_topics = db.session.execute(db.select(Topic)).scalars().all()
    return render_template("student.html", report=report, notifications=notifications, all_topics=all_topics)

@app.route("/student/select-topic")
@role_required("student")
def select_topic():
    topic_id = request.args.get("topic_id", type=int)
    if topic_id:
        return redirect(url_for("learn_topic", topic_id=topic_id))
    return redirect(url_for("student_dashboard"))

@app.route("/student/learn/<int:topic_id>", methods=["GET", "POST"])
@role_required("student")
def learn_topic(topic_id):
    topic = db.session.get(Topic, topic_id)
    if not topic:
        flash("Topic not found.", "danger")
        return redirect(url_for("student_dashboard"))

    lesson = get_lesson_for_topic(topic)

    if request.method == "POST":
        questions = lesson["questions"]
        correct = 0
        for idx, q in enumerate(questions):
            chosen = request.form.get(f"q_{idx}")
            if chosen is not None and int(chosen) == q["answer"]:
                correct += 1

        score = round((correct / len(questions)) * 100, 1)

        db.session.add(Assessment(
            student_id=session["user_id"],
            topic_id=topic.id,
            assessment_type="Quiz",
            score=score,
            status="completed"
        ))
        db.session.add(Notification(
            user_id=session["user_id"],
            message=f"Self-Check Quiz completed for '{topic.title}': Scored {score}% ({correct}/{len(questions)})."
        ))
        db.session.add(AuditLog(
            actor_email=session["user_email"],
            action=f"Submitted self-check quiz for '{topic.title}' with score {score}%"
        ))
        db.session.commit()

        flash(f"Quiz Submitted for {topic.title}! Score: {score}% ({correct}/{len(questions)} correct). Your AI Gap Report has been updated!", "success" if score >= 60 else "warning")
        return redirect(url_for("student_dashboard"))

    return render_template("learn.html", topic=topic, lesson=lesson)

# ---------------- TEACHER DASHBOARD ----------------
@app.route("/teacher")
@role_required("teacher")
def teacher_dashboard():
    students = db.session.execute(db.select(User).where(User.role == "student")).scalars().all()
    topics = db.session.execute(db.select(Topic)).scalars().all()

    topic_summary = {t.id: {"topic_id": t.id, "subject": t.subject, "title": t.title, "persistent": 0, "mistake": 0, "mastered": 0} for t in topics}
    for s in students:
        rep = generate_gap_report(s.id, viewer_email=session["user_email"], log_access=False)
        for item in rep.get("prioritized_gaps", []):
            tid = item["topic_id"]
            if item["classification"] == "Persistent Gap":
                topic_summary[tid]["persistent"] += 1
            elif item["classification"] in ("One-Time Mistake", "Needs Revision"):
                topic_summary[tid]["mistake"] += 1
            else:
                topic_summary[tid]["mastered"] += 1

    raw_assessments = db.session.execute(db.select(Assessment).order_by(Assessment.created_at.desc()).limit(10)).scalars().all()
    student_map = {s.id: s.name for s in students}
    topic_map = {t.id: t.title for t in topics}
    recent_assessments = [
        {"student": student_map.get(a.student_id, "Unknown"), "topic": topic_map.get(a.topic_id, "Unknown"),
         "type": a.assessment_type, "score": a.score, "status": a.status}
        for a in raw_assessments
    ]
    return render_template("teacher.html", students=students, topics=topics, class_gaps=list(topic_summary.values()), recent_assessments=recent_assessments)

@app.route("/teacher/add-assessment", methods=["POST"])
@role_required("teacher")
def add_assessment():
    student_id = int(request.form["student_id"])
    topic_id = int(request.form["topic_id"])
    a_type = request.form["assessment_type"]
    score = float(request.form["score"])
    status = request.form["status"]

    db.session.add(Assessment(student_id=student_id, topic_id=topic_id, assessment_type=a_type, score=score, status=status))
    topic = db.session.get(Topic, topic_id)
    db.session.add(Notification(user_id=student_id, message=f"New {a_type} recorded for '{topic.title}' (Score: {score}%, Status: {status}). Gap report updated!"))
    db.session.add(AuditLog(actor_email=session["user_email"], action=f"Recorded {a_type} ({score}%) for student ID {student_id}"))
    db.session.commit()
    flash("Assessment captured and student notified!", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/create-topic-lesson", methods=["POST"])
@role_required("teacher")
def create_topic_lesson():
    new_topic = Topic(
        subject=request.form["subject"].strip(),
        title=request.form["title"].strip(),
        importance=int(request.form["importance"]),
        resource_title=request.form["resource_title"].strip(),
        resource_link=request.form["resource_link"].strip()
    )
    db.session.add(new_topic)
    db.session.commit()

    db.session.add(TopicLesson(
        topic_id=new_topic.id,
        summary=request.form["summary"].strip(),
        key_points=request.form["key_points"].strip()
    ))
    db.session.add(AuditLog(actor_email=session["user_email"], action=f"Created new subject/lesson: {new_topic.subject} - {new_topic.title}"))
    db.session.commit()
    flash(f"Subject '{new_topic.subject} — {new_topic.title}' published! Now you can add quiz questions to it on the right.", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/add-question", methods=["POST"])
@role_required("teacher")
def add_question():
    topic_id = int(request.form["topic_id"])
    db.session.add(QuizQuestion(
        topic_id=topic_id,
        question_text=request.form["question_text"].strip(),
        opt0=request.form["opt0"].strip(),
        opt1=request.form["opt1"].strip(),
        opt2=request.form["opt2"].strip(),
        opt3=request.form["opt3"].strip(),
        answer_idx=int(request.form["answer_idx"])
    ))
    topic = db.session.get(Topic, topic_id)
    db.session.add(AuditLog(actor_email=session["user_email"], action=f"Added quiz question to '{topic.title}'"))
    db.session.commit()
    flash(f"New quiz question added to '{topic.title}'!", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/assign-practice/<int:topic_id>", methods=["POST"])
@role_required("teacher")
def assign_practice(topic_id):
    topic = db.session.get(Topic, topic_id)
    students = db.session.execute(db.select(User).where(User.role == "student")).scalars().all()
    count = 0
    for s in students:
        rep = generate_gap_report(s.id, log_access=False)
        for item in rep.get("prioritized_gaps", []):
            if item["topic_id"] == topic_id and item["classification"] != "Mastered":
                db.session.add(Notification(user_id=s.id, message=f"Teacher Assigned Practice: Complete '{topic.resource_title}' to close your gap in {topic.title}."))
                count += 1
    db.session.add(AuditLog(actor_email=session["user_email"], action=f"Assigned targeted practice for '{topic.title}' to {count} student(s)"))
    db.session.commit()
    flash(f"Targeted practice assigned to {count} student(s) with gaps in {topic.title}!", "success")
    return redirect(url_for("teacher_dashboard"))

# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin")
@role_required("admin")
def admin_dashboard():
    users = db.session.execute(db.select(User)).scalars().all()
    topics = db.session.execute(db.select(Topic)).scalars().all()
    logs = db.session.execute(db.select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(25)).scalars().all()
    return render_template("admin.html", users=users, topics=topics, logs=logs)

@app.route("/admin/add-user", methods=["POST"])
@role_required("admin")
def admin_add_user():
    name = request.form["name"].strip()
    email = request.form["email"].strip()
    password = request.form["password"]
    role = request.form["role"]
    if db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none():
        flash("Email already exists!", "danger")
    else:
        db.session.add(User(name=name, email=email, password_hash=generate_password_hash(password), role=role))
        db.session.add(AuditLog(actor_email=session["user_email"], action=f"Created {role} user: {email}"))
        db.session.commit()
        flash(f"User {name} ({role}) added!", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/add-topic", methods=["POST"])
@role_required("admin")
def admin_add_topic():
    db.session.add(Topic(
        subject=request.form["subject"].strip(),
        title=request.form["title"].strip(),
        importance=int(request.form["importance"]),
        resource_title=request.form["resource_title"].strip(),
        resource_link=request.form["resource_link"].strip()
    ))
    db.session.add(AuditLog(actor_email=session["user_email"], action=f"Added topic: {request.form['title']}"))
    db.session.commit()
    flash("New subject topic added!", "success")
    return redirect(url_for("admin_dashboard"))

if __name__ == "__main__":
    app.run(debug=True)
