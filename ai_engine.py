from models import db, User, Topic, Assessment, AuditLog

def generate_gap_report(student_id, viewer_email="system", log_access=True):
    student = db.session.get(User, student_id)
    if not student or student.role != "student":
        return {"error": "Student not found"}

    if log_access:
        db.session.add(AuditLog(
            actor_email=viewer_email,
            action=f"Viewed gap report for {student.email}"
        ))
        db.session.commit()

    topics = db.session.execute(db.select(Topic)).scalars().all()
    report_items = []

    for topic in topics:
        records = db.session.execute(
            db.select(Assessment)
            .where(Assessment.student_id == student.id, Assessment.topic_id == topic.id)
            .order_by(Assessment.created_at)
        ).scalars().all()

        if not records:
            continue

        attempts = len(records)
        avg_score = round(sum(r.score for r in records) / attempts, 1)
        low_records = [r for r in records if r.score < 60]
        skipped_records = [r for r in records if r.status == "skipped"]

        if len(low_records) >= 2 or (len(low_records) >= 1 and len(skipped_records) >= 1):
            gap_status = "Persistent Gap"
            severity = "High"
        elif len(low_records) == 1:
            gap_status = "One-Time Mistake"
            severity = "Low"
        elif avg_score < 75:
            gap_status = "Needs Revision"
            severity = "Medium"
        else:
            gap_status = "Mastered"
            severity = "None"

        confidence = f"{min(95, 40 + attempts * 18)}%"
        weakness = max(0, 100 - avg_score)
        recent_penalty = 15 if (records[-1].score < 60 or records[-1].status == "skipped") else 0
        urgency_score = round((weakness * 0.6) + (topic.importance * 6) + recent_penalty, 1)

        evidence = [f"Average mastery: {avg_score}% across {attempts} attempt(s)."]
        for r in low_records:
            evidence.append(f"Low accuracy on {r.assessment_type}: {r.score}% ({r.status}).")
        if skipped_records:
            evidence.append(f"Skipped {len(skipped_records)} learning activity/practice.")

        report_items.append({
            "topic_id": topic.id,
            "subject": topic.subject,
            "topic": topic.title,
            "classification": gap_status,
            "severity": severity,
            "urgency_score": urgency_score,
            "confidence": confidence,
            "evidence": evidence,
            "resource_title": topic.resource_title,
            "resource_link": topic.resource_link
        })

    report_items.sort(key=lambda x: x["urgency_score"], reverse=True)

    return {
        "student_id": student.id,
        "student_name": student.name,
        "student_email": student.email,
        "prioritized_gaps": report_items
    }