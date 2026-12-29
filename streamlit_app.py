import os
import streamlit as st
from werkzeug.security import generate_password_hash, check_password_hash

# Pass Streamlit Cloud Secrets into the environment before importing app.py,
# because the existing Flask configuration reads DATABASE_URL and SECRET_KEY
# from environment variables at import time.
if "DATABASE_URL" in st.secrets:
    os.environ["DATABASE_URL"] = str(st.secrets["DATABASE_URL"])
if "SECRET_KEY" in st.secrets:
    os.environ["SECRET_KEY"] = str(st.secrets["SECRET_KEY"])

# Reuse the existing Flask-SQLAlchemy models, database configuration,
# sample-data seeding, gap-report engine, and lesson logic.
from app import app as flask_app
from models import db, User, Topic, TopicLesson, QuizQuestion, Assessment, Notification, AuditLog
from ai_engine import generate_gap_report
from lessons import get_lesson_for_topic


st.set_page_config(
    page_title="AI Study Gap Detector",
    page_icon="🎓",
    layout="wide",
)

st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1200px;}
div[data-testid="stMetric"] {background: #f6f8fb; padding: 14px; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "user_name" not in st.session_state:
    st.session_state.user_name = None
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "role" not in st.session_state:
    st.session_state.role = None
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def rerun():
    st.rerun()


def open_lesson(topic_id):
    # Streamlit callbacks run before widgets are instantiated on the rerun,
    # so it is safe to update the navigation widget's session-state key here.
    st.session_state.selected_topic_id = topic_id
    st.session_state.page = "Lesson & Quiz"
    st.session_state.student_nav = "Lesson & Quiz"


def go_dashboard():
    st.session_state.page = "Dashboard"
    st.session_state.student_nav = "Dashboard"


def add_audit(email, action):
    db.session.add(AuditLog(actor_email=email, action=action))


def logout():
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.user_email = None
    st.session_state.role = None
    st.session_state.page = "Dashboard"
    rerun()


def show_login():
    st.title("🎓 AI Study Gap Detector")
    st.subheader("Cloud-Powered Explainable Learning Analytics")
    login_tab, register_tab = st.tabs(["Sign in", "Create student account"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email").strip()
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            with flask_app.app_context():
                user = db.session.execute(
                    db.select(User).where(User.email == email)
                ).scalar_one_or_none()
                if user and check_password_hash(user.password_hash, password):
                    st.session_state.user_id = user.id
                    st.session_state.user_name = user.name
                    st.session_state.user_email = user.email
                    st.session_state.role = user.role
                    add_audit(user.email, f"Logged in as {user.role}")
                    db.session.commit()
                    st.success("Signed in successfully.")
                    rerun()
                else:
                    st.error("Invalid email or password.")

        with st.expander("Demo account details"):
            st.write("Student: `rahul@school.com` / `stud123`")
            st.write("Teacher: `teacher@school.com` / `teach123`")
            st.write("Admin: `admin@school.com` / `admin123`")

    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full name").strip()
            new_email = st.text_input("Email address").strip()
            new_password = st.text_input("Password", type="password")
            register = st.form_submit_button("Sign up & start learning", type="primary", use_container_width=True)
        if register:
            if not name or not new_email or not new_password:
                st.warning("Please complete all fields.")
            elif len(new_password) < 6:
                st.warning("Use a password with at least 6 characters.")
            else:
                with flask_app.app_context():
                    exists = db.session.execute(
                        db.select(User).where(User.email == new_email)
                    ).scalar_one_or_none()
                    if exists:
                        st.warning("This email is already registered. Please sign in.")
                    else:
                        student = User(
                            name=name,
                            email=new_email,
                            password_hash=generate_password_hash(new_password),
                            role="student",
                        )
                        db.session.add(student)
                        db.session.commit()
                        db.session.add(Notification(
                            user_id=student.id,
                            message="Welcome! Pick any subject and topic to take your first quiz.",
                        ))
                        add_audit(new_email, "Self-registered as new student")
                        db.session.commit()
                        st.session_state.user_id = student.id
                        st.session_state.user_name = student.name
                        st.session_state.user_email = student.email
                        st.session_state.role = "student"
                        st.success("Account created.")
                        rerun()


def student_dashboard():
    st.title("📘 Student Dashboard")
    st.write(f"Welcome, **{st.session_state.user_name}**")
    with flask_app.app_context():
        report = generate_gap_report(
            st.session_state.user_id,
            viewer_email=st.session_state.user_email,
            log_access=True,
        )
        notifications = db.session.execute(
            db.select(Notification)
            .where(Notification.user_id == st.session_state.user_id)
            .order_by(Notification.created_at.desc())
        ).scalars().all()
        topics = db.session.execute(db.select(Topic).order_by(Topic.subject, Topic.title)).scalars().all()

        st.subheader("Choose a topic to study")
        topic_options = {f"{t.subject} — {t.title}": t.id for t in topics}
        selected_label = st.selectbox("Subject and topic", list(topic_options.keys()), key="student_topic")
        st.button(
            "Open lesson & quiz",
            type="primary",
            on_click=open_lesson,
            args=(topic_options[selected_label],),
        )

        left, right = st.columns([1.3, 1])
        with left:
            st.subheader("Your prioritized study gap report")
            gaps = report.get("prioritized_gaps", [])
            if not gaps:
                st.info("No quiz records yet. Select a topic above to take your first quiz.")
            else:
                for gap in gaps:
                    with st.container(border=True):
                        st.markdown(f"**{gap['subject']} — {gap['topic']}**")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Classification", gap["classification"])
                        c2.metric("Urgency score", gap["urgency_score"])
                        c3.metric("AI confidence", gap["confidence"])
                        st.caption(f"Severity: {gap['severity']}")
                        st.write("**Evidence**")
                        for evidence in gap["evidence"]:
                            st.write(f"- {evidence}")
                        st.link_button("External study guide", gap["resource_link"])
        with right:
            st.subheader("Recent notifications")
            if notifications:
                for note in notifications[:5]:
                    st.info(f"{note.message}\n\n{note.created_at.strftime('%Y-%m-%d %H:%M')}")
            else:
                st.caption("No notifications yet.")


def lesson_page():
    st.title("📚 Interactive Lesson & Self-Check")
    with flask_app.app_context():
        topic = db.session.get(Topic, st.session_state.get("selected_topic_id"))
        if not topic:
            st.error("Topic not found. Return to the dashboard and select a topic.")
            return
        lesson = get_lesson_for_topic(topic)
        st.caption(topic.subject)
        st.header(topic.title)
        st.write(lesson["summary"])
        st.markdown("**Key takeaways**")
        for point in lesson["key_points"]:
            st.write(f"- {point}")
        st.markdown("**Quick code / concept example**")
        st.code(lesson["example"])
        st.link_button("Open external visual guide", topic.resource_link)

        questions = lesson["questions"]
        if not questions:
            st.info("No quiz questions are available for this topic yet.")
            return
        st.subheader(f"Topic check quiz ({len(questions)} questions)")
        with st.form(f"quiz_{topic.id}"):
            answers = []
            for idx, question in enumerate(questions):
                st.markdown(f"**{idx + 1}. {question['q']}**")
                choice = st.radio(
                    "Choose one answer",
                    question["options"],
                    index=None,
                    key=f"answer_{topic.id}_{idx}",
                    label_visibility="collapsed",
                )
                answers.append(choice)
            submitted = st.form_submit_button("Submit quiz & calculate score", type="primary")
        if submitted:
            correct = 0
            for answer, question in zip(answers, questions):
                if answer is not None and answer == question["options"][question["answer"]]:
                    correct += 1
            score = round((correct / len(questions)) * 100, 1)
            db.session.add(Assessment(
                student_id=st.session_state.user_id,
                topic_id=topic.id,
                assessment_type="Quiz",
                score=score,
                status="completed",
            ))
            db.session.add(Notification(
                user_id=st.session_state.user_id,
                message=f"Self-Check Quiz completed for '{topic.title}': Scored {score}% ({correct}/{len(questions)}).",
            ))
            add_audit(
                st.session_state.user_email,
                f"Submitted self-check quiz for '{topic.title}' with score {score}%",
            )
            db.session.commit()
            st.success(f"Your score: {score}% ({correct}/{len(questions)} correct). Your AI Gap Report has been updated.")
            st.button("Return to dashboard", on_click=go_dashboard)


def teacher_dashboard():
    st.title("🧑‍🏫 Teacher Dashboard")
    with flask_app.app_context():
        students = db.session.execute(db.select(User).where(User.role == "student").order_by(User.name)).scalars().all()
        topics = db.session.execute(db.select(Topic).order_by(Topic.subject, Topic.title)).scalars().all()
        topic_summary = {
            t.id: {"Subject": t.subject, "Topic": t.title, "Persistent gaps": 0, "Mistakes / revision": 0, "Mastered": 0}
            for t in topics
        }
        for student in students:
            rep = generate_gap_report(student.id, viewer_email=st.session_state.user_email, log_access=False)
            for item in rep.get("prioritized_gaps", []):
                tid = item["topic_id"]
                if tid not in topic_summary:
                    continue
                if item["classification"] == "Persistent Gap":
                    topic_summary[tid]["Persistent gaps"] += 1
                elif item["classification"] in ("One-Time Mistake", "Needs Revision"):
                    topic_summary[tid]["Mistakes / revision"] += 1
                else:
                    topic_summary[tid]["Mastered"] += 1

        st.subheader("Class study-gap overview")
        st.dataframe(list(topic_summary.values()), use_container_width=True, hide_index=True)
        recent = db.session.execute(
            db.select(Assessment).order_by(Assessment.created_at.desc()).limit(10)
        ).scalars().all()
        student_map = {s.id: s.name for s in students}
        topic_map = {t.id: t.title for t in topics}
        st.subheader("Recent assessments")
        st.dataframe([
            {
                "Student": student_map.get(a.student_id, "Unknown"),
                "Topic": topic_map.get(a.topic_id, "Unknown"),
                "Type": a.assessment_type,
                "Score": a.score,
                "Status": a.status,
            } for a in recent
        ], use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Record an assessment")
        with st.form("teacher_assessment"):
            student_choice = st.selectbox("Student", students, format_func=lambda x: f"{x.name} ({x.email})")
            topic_choice = st.selectbox("Topic", topics, format_func=lambda x: f"{x.subject} — {x.title}")
            assessment_type = st.selectbox("Assessment type", ["Quiz", "Assignment", "Topic Test", "Exam"])
            score = st.number_input("Score (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            status = st.selectbox("Status", ["completed", "skipped"])
            save_assessment = st.form_submit_button("Save assessment")
        if save_assessment:
            db.session.add(Assessment(
                student_id=student_choice.id,
                topic_id=topic_choice.id,
                assessment_type=assessment_type,
                score=score,
                status=status,
            ))
            db.session.add(Notification(
                user_id=student_choice.id,
                message=f"New {assessment_type} recorded for '{topic_choice.title}' (Score: {score}%, Status: {status}). Gap report updated!",
            ))
            add_audit(st.session_state.user_email, f"Recorded {assessment_type} ({score}%) for student ID {student_choice.id}")
            db.session.commit()
            st.success("Assessment saved and student notified.")
            rerun()

        st.subheader("Create a topic and lesson")
        with st.form("teacher_create_topic"):
            subject = st.text_input("Subject")
            title = st.text_input("Topic title")
            importance = st.slider("Importance", 1, 5, 3)
            resource_title = st.text_input("Resource title")
            resource_link = st.text_input("Resource URL")
            summary = st.text_area("Lesson summary")
            key_points = st.text_area("Key points (one per line)")
            example = st.text_area("Example")
            create_topic = st.form_submit_button("Publish topic and lesson")
        if create_topic:
            if not all([subject.strip(), title.strip(), resource_title.strip(), resource_link.strip(), summary.strip()]):
                st.warning("Please complete the required topic and lesson fields.")
            else:
                new_topic = Topic(
                    subject=subject.strip(), title=title.strip(), importance=importance,
                    resource_title=resource_title.strip(), resource_link=resource_link.strip(),
                )
                db.session.add(new_topic)
                db.session.commit()
                db.session.add(TopicLesson(
                    topic_id=new_topic.id,
                    summary=summary.strip(),
                    key_points=key_points.strip(),
                    example=example.strip(),
                ))
                add_audit(st.session_state.user_email, f"Created new subject/lesson: {subject} - {title}")
                db.session.commit()
                st.success("Topic and lesson published.")
                rerun()

        st.subheader("Add a quiz question")
        with st.form("teacher_add_question"):
            if topics:
                question_topic = st.selectbox("Topic for question", topics, format_func=lambda x: f"{x.subject} — {x.title}")
                question_text = st.text_input("Question")
                options = [st.text_input(f"Option {i + 1}", key=f"new_q_opt_{i}") for i in range(4)]
                answer_idx = st.selectbox("Correct option", [0, 1, 2, 3], format_func=lambda x: f"Option {x + 1}")
                add_question = st.form_submit_button("Add question")
            else:
                st.info("Create a topic first.")
                add_question = False
        if add_question:
            if not question_text.strip() or not all(x.strip() for x in options):
                st.warning("Enter the question and all four options.")
            else:
                db.session.add(QuizQuestion(
                    topic_id=question_topic.id, question_text=question_text.strip(),
                    opt0=options[0].strip(), opt1=options[1].strip(),
                    opt2=options[2].strip(), opt3=options[3].strip(),
                    answer_idx=answer_idx,
                ))
                add_audit(st.session_state.user_email, f"Added quiz question to '{question_topic.title}'")
                db.session.commit()
                st.success("Quiz question added.")
                rerun()

        st.subheader("Assign targeted practice")
        if topics:
            practice_topic = st.selectbox("Select topic to assign", topics, format_func=lambda x: f"{x.subject} — {x.title}", key="practice_topic")
            if st.button("Assign practice to students with gaps"):
                count = 0
                for student in students:
                    rep = generate_gap_report(student.id, log_access=False)
                    for item in rep.get("prioritized_gaps", []):
                        if item["topic_id"] == practice_topic.id and item["classification"] != "Mastered":
                            db.session.add(Notification(
                                user_id=student.id,
                                message=f"Teacher Assigned Practice: Complete '{practice_topic.resource_title}' to close your gap in {practice_topic.title}.",
                            ))
                            count += 1
                add_audit(st.session_state.user_email, f"Assigned targeted practice for '{practice_topic.title}' to {count} student(s)")
                db.session.commit()
                st.success(f"Targeted practice assigned to {count} student(s).")
                rerun()


def admin_dashboard():
    st.title("🛡️ Administrator Console")
    with flask_app.app_context():
        users = db.session.execute(db.select(User).order_by(User.role, User.name)).scalars().all()
        topics = db.session.execute(db.select(Topic).order_by(Topic.subject, Topic.title)).scalars().all()
        logs = db.session.execute(db.select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(25)).scalars().all()

        st.subheader("Platform users")
        st.dataframe([
            {"Name": u.name, "Email": u.email, "Role": u.role}
            for u in users
        ], use_container_width=True, hide_index=True)

        st.subheader("Add platform user")
        with st.form("admin_add_user"):
            name = st.text_input("Full name")
            email = st.text_input("Email")
            password = st.text_input("Temporary password", type="password")
            role = st.selectbox("Role", ["student", "teacher", "admin"])
            add_user = st.form_submit_button("Create user")
        if add_user:
            exists = db.session.execute(db.select(User).where(User.email == email.strip())).scalar_one_or_none()
            if not all([name.strip(), email.strip(), password]) or exists:
                st.error("Complete all fields and use an email that is not already registered.")
            else:
                db.session.add(User(
                    name=name.strip(), email=email.strip(),
                    password_hash=generate_password_hash(password), role=role,
                ))
                add_audit(st.session_state.user_email, f"Created {role} user: {email}")
                db.session.commit()
                st.success("User created.")
                rerun()

        st.subheader("Add subject topic and study resource")
        with st.form("admin_add_topic"):
            subject = st.text_input("Subject", key="admin_subject")
            title = st.text_input("Topic title", key="admin_title")
            importance = st.slider("Importance", 1, 5, 3, key="admin_importance")
            resource_title = st.text_input("Resource title", key="admin_resource_title")
            resource_link = st.text_input("Resource URL", key="admin_resource_link")
            add_topic = st.form_submit_button("Add topic")
        if add_topic:
            if not all([subject.strip(), title.strip(), resource_title.strip(), resource_link.strip()]):
                st.warning("Complete all topic fields.")
            else:
                db.session.add(Topic(
                    subject=subject.strip(), title=title.strip(), importance=importance,
                    resource_title=resource_title.strip(), resource_link=resource_link.strip(),
                ))
                add_audit(st.session_state.user_email, f"Added topic: {title}")
                db.session.commit()
                st.success("Topic added.")
                rerun()

        st.subheader("Trust & safety — system audit trail")
        st.dataframe([
            {
                "Timestamp (UTC)": log.timestamp.strftime("%Y-%m-%d %H:%M:%S") if log.timestamp else "",
                "Actor": log.actor_email,
                "Action": log.action,
            } for log in logs
        ], use_container_width=True, hide_index=True)


def main():
    if not st.session_state.user_id:
        show_login()
        return

    role = st.session_state.role
    with st.sidebar:
        st.title("🎓 Study Gap Detector")
        st.write(f"**{st.session_state.user_name}**")
        st.caption(f"Role: {role.title()}")
        if role == "student":
            page = st.radio("Navigation", ["Dashboard", "Lesson & Quiz"], key="student_nav")
            st.session_state.page = page
        else:
            st.write("Dashboard")
        if st.button("Log out", use_container_width=True):
            logout()

    if role == "student":
        if st.session_state.page == "Lesson & Quiz" and st.session_state.get("selected_topic_id"):
            lesson_page()
        else:
            student_dashboard()
    elif role == "teacher":
        teacher_dashboard()
    elif role == "admin":
        admin_dashboard()
    else:
        st.error("Unknown account role. Please log out and sign in again.")


if __name__ == "__main__":
    main()
