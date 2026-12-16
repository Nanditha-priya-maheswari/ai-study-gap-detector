from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'student', 'teacher', 'admin'

class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(100), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    importance = db.Column(db.Integer, default=3)  # Scale 1 to 5
    resource_title = db.Column(db.String(200), nullable=False)
    resource_link = db.Column(db.String(300), nullable=False)

class TopicLesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), unique=True, nullable=False)
    summary = db.Column(db.Text, nullable=False)
    key_points = db.Column(db.Text, nullable=False)  # Stored line by line
    example = db.Column(db.Text, default="")

class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    question_text = db.Column(db.String(500), nullable=False)
    opt0 = db.Column(db.String(200), nullable=False)
    opt1 = db.Column(db.String(200), nullable=False)
    opt2 = db.Column(db.String(200), nullable=False)
    opt3 = db.Column(db.String(200), nullable=False)
    answer_idx = db.Column(db.Integer, nullable=False)  # 0, 1, 2, or 3

class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    assessment_type = db.Column(db.String(50), nullable=False)
    score = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default="completed")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_email = db.Column(db.String(120), nullable=False)
    action = db.Column(db.String(200), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))