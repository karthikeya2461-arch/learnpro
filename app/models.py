import json
from datetime import datetime, timezone
from . import db


def now_utc():
    return datetime.now(timezone.utc)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(300), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # student | teacher
    bio = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=now_utc)


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    level = db.Column(db.String(40), nullable=False, default='Certificate', index=True)
    summary = db.Column(db.String(400), nullable=False)
    description = db.Column(db.Text, default='')
    duration_hours = db.Column(db.Integer, default=10)
    color = db.Column(db.String(20), default='#4f46e5')
    icon = db.Column(db.String(8), default='📘')
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=now_utc)

    teacher = db.relationship('User', backref='courses')
    lessons = db.relationship('Lesson', backref='course', cascade='all, delete-orphan',
                              order_by='Lesson.position')
    questions = db.relationship('QuizQuestion', backref='course', cascade='all, delete-orphan')
    enrollments = db.relationship('Enrollment', backref='course', cascade='all, delete-orphan')


class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=1)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)  # may contain basic HTML
    video_url = db.Column(db.String(600), nullable=True)  # Supabase Storage public URL
    pdf_url = db.Column(db.String(600), nullable=True)    # Supabase Storage public URL
    duration_min = db.Column(db.Integer, default=15)


class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=False)  # JSON list of strings
    correct_index = db.Column(db.Integer, nullable=False)

    @property
    def options(self):
        return json.loads(self.options_json)

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(list(value))


class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=now_utc)
    __table_args__ = (db.UniqueConstraint('user_id', 'course_id'),)


class LessonProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'), nullable=False)
    completed_at = db.Column(db.DateTime, default=now_utc)
    __table_args__ = (db.UniqueConstraint('user_id', 'lesson_id'),)


class QuizAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    passed = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime, default=now_utc)


def course_progress(user_id, course):
    """Return (completed, total, percent_lessons, quiz_passed) for a student."""
    total = len(course.lessons)
    lesson_ids = [l.id for l in course.lessons]
    done = 0
    if lesson_ids:
        done = LessonProgress.query.filter(
            LessonProgress.user_id == user_id,
            LessonProgress.lesson_id.in_(lesson_ids)).count()
    quiz_passed = QuizAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, passed=True).first() is not None
    percent = int(done / total * 100) if total else 0
    return done, total, percent, quiz_passed


def course_complete(user_id, course):
    done, total, _, quiz_passed = course_progress(user_id, course)
    return total > 0 and done == total and quiz_passed
