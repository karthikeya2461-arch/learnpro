import json
import os
import re
import unicodedata
import urllib.request
import urllib.error
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, jsonify
from werkzeug.utils import secure_filename
from . import db
from .models import Course, Lesson, QuizQuestion, Enrollment, User, QuizAttempt, course_progress
from .constants import LEVELS, CATEGORIES
from .auth import teacher_required, current_user

bp = Blueprint('teacher', __name__, url_prefix='/teacher')

ICONS = ['📘', '💻', '📊', '📈', '🏥', '🎨', '🤖', '⚙️', '🧠', '💼', '🌐', '🔐']


def slugify(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    text = re.sub(r'[^a-zA-Z0-9]+', '-', text).strip('-').lower()
    return text or 'course'


def unique_slug(title):
    base = slugify(title)
    slug, n = base, 1
    while Course.query.filter_by(slug=slug).first():
        n += 1
        slug = f'{base}-{n}'
    return slug


def own_course(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user().id:
        abort(403)
    return course


@bp.route('/')
@teacher_required
def dashboard():
    user = current_user()
    courses = Course.query.filter_by(teacher_id=user.id).order_by(Course.created_at.desc()).all()
    total_students = (db.session.query(db.func.count(db.distinct(Enrollment.user_id)))
                      .join(Course, Enrollment.course_id == Course.id)
                      .filter(Course.teacher_id == user.id).scalar() or 0)
    total_enrollments = (Enrollment.query.join(Course, Enrollment.course_id == Course.id)
                         .filter(Course.teacher_id == user.id).count())
    attempts = (QuizAttempt.query.join(Course, QuizAttempt.course_id == Course.id)
                .filter(Course.teacher_id == user.id).all())
    avg_score = round(sum(a.score / a.total for a in attempts) / len(attempts) * 100) if attempts else None
    return render_template('teacher/dashboard.html', courses=courses,
                           total_students=total_students, total_enrollments=total_enrollments,
                           avg_score=avg_score)


@bp.route('/courses/new', methods=['GET', 'POST'])
@teacher_required
def new_course():
    if request.method == 'POST':
        return _save_course(None)
    return render_template('teacher/course_form.html', course=None, levels=LEVELS,
                           categories=CATEGORIES, icons=ICONS)


@bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
@teacher_required
def edit_course(course_id):
    course = own_course(course_id)
    if request.method == 'POST':
        return _save_course(course)
    return render_template('teacher/course_form.html', course=course, levels=LEVELS,
                           categories=CATEGORIES, icons=ICONS)


def _save_course(course):
    f = request.form
    title = (f.get('title') or '').strip()
    summary = (f.get('summary') or '').strip()
    if len(title) < 5 or len(summary) < 10:
        flash('Title (min 5 characters) and summary (min 10 characters) are required.', 'error')
        return redirect(request.url)
    is_new = course is None
    if is_new:
        course = Course(teacher_id=current_user().id, slug=unique_slug(title))
        db.session.add(course)
    course.title = title
    course.summary = summary
    course.description = f.get('description') or ''
    course.category = f.get('category') if f.get('category') in CATEGORIES else CATEGORIES[0]
    course.level = f.get('level') if f.get('level') in LEVELS else LEVELS[0]
    course.duration_hours = max(1, int(f.get('duration_hours') or 10))
    course.color = f.get('color') or '#4f46e5'
    course.icon = f.get('icon') or '📘'
    db.session.commit()
    flash(f'Course {"created" if is_new else "updated"}. Now add lessons and a quiz.', 'success')
    return redirect(url_for('teacher.edit_course', course_id=course.id))


@bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@teacher_required
def delete_course(course_id):
    course = own_course(course_id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'success')
    return redirect(url_for('teacher.dashboard'))


@bp.route('/courses/<int:course_id>/lessons/new', methods=['POST'])
@teacher_required
def new_lesson(course_id):
    course = own_course(course_id)
    title = (request.form.get('title') or '').strip()
    if len(title) < 3:
        flash('Lesson title is required.', 'error')
        return redirect(url_for('teacher.edit_course', course_id=course.id))
    position = len(course.lessons) + 1
    lesson = Lesson(course_id=course.id, title=title, position=position,
                    content=request.form.get('content') or '<p>Write your lesson content here.</p>',
                    duration_min=int(request.form.get('duration_min') or 15))
    db.session.add(lesson)
    db.session.commit()
    flash('Lesson added.', 'success')
    return redirect(url_for('teacher.edit_lesson', lesson_id=lesson.id))


@bp.route('/lessons/<int:lesson_id>/edit', methods=['GET', 'POST'])
@teacher_required
def edit_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    own_course(lesson.course_id)
    if request.method == 'POST':
        lesson.title = (request.form.get('title') or lesson.title).strip()
        lesson.content = request.form.get('content') or lesson.content
        lesson.video_url = (request.form.get('video_url') or '').strip() or None
        lesson.pdf_url = (request.form.get('pdf_url') or '').strip() or None
        lesson.duration_min = max(1, int(request.form.get('duration_min') or 15))
        db.session.commit()
        flash('Lesson saved.', 'success')
        return redirect(url_for('teacher.edit_lesson', lesson_id=lesson.id))
    return render_template('teacher/lesson_form.html', lesson=lesson)


@bp.route('/lessons/<int:lesson_id>/delete', methods=['POST'])
@teacher_required
def delete_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    course_id = lesson.course_id
    own_course(course_id)
    db.session.delete(lesson)
    db.session.commit()
    flash('Lesson deleted.', 'success')
    return redirect(url_for('teacher.edit_course', course_id=course_id))


@bp.route('/courses/<int:course_id>/questions', methods=['GET', 'POST'])
@teacher_required
def questions(course_id):
    course = own_course(course_id)
    if request.method == 'POST':
        text = (request.form.get('text') or '').strip()
        options = [(request.form.get(f'option{i}') or '').strip() for i in range(4)]
        correct = request.form.get('correct') or '0'
        if len(text) < 5 or not all(options) or not correct.isdigit() or int(correct) > 3:
            flash('Enter a question, all four options, and mark the correct answer.', 'error')
        else:
            q = QuizQuestion(course_id=course.id, text=text, correct_index=int(correct))
            q.options = options
            db.session.add(q)
            db.session.commit()
            flash('Question added.', 'success')
        return redirect(url_for('teacher.questions', course_id=course.id))
    return render_template('teacher/questions.html', course=course)


@bp.route('/questions/<int:question_id>/delete', methods=['POST'])
@teacher_required
def delete_question(question_id):
    q = QuizQuestion.query.get_or_404(question_id)
    course_id = q.course_id
    own_course(course_id)
    db.session.delete(q)
    db.session.commit()
    flash('Question deleted.', 'success')
    return redirect(url_for('teacher.questions', course_id=course_id))


@bp.route('/courses/<int:course_id>/students')
@teacher_required
def students(course_id):
    course = own_course(course_id)
    roster = []
    for e in Enrollment.query.filter_by(course_id=course.id).all():
        student = User.query.get(e.user_id)
        done, total, percent, quiz_passed = course_progress(student.id, course)
        roster.append({'student': student, 'done': done, 'total': total,
                       'percent': percent, 'quiz_passed': quiz_passed, 'enrolled_at': e.created_at})
    return render_template('teacher/students.html', course=course, roster=roster)


VIDEO_EXTENSIONS = {'.mp4', '.webm', '.ogv', '.mov', '.m4v'}
VIDEO_BUCKET = 'lesson-videos'

PDF_EXTENSIONS = {'.pdf'}
PDF_BUCKET = 'lesson-pdfs'


@bp.route('/video-upload-ticket', methods=['POST'])
@teacher_required
def video_upload_ticket():
    """Issue a Supabase Storage signed upload URL.

    The teacher's browser uploads the video straight to Supabase, bypassing
    Vercel's serverless request-size limit. The service key never leaves the server.
    """
    supabase_url = os.environ.get('SUPABASE_URL', '').rstrip('/')
    service_key = os.environ.get('SUPABASE_SERVICE_KEY', '')
    if not supabase_url or not service_key:
        return jsonify(error='Video storage is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_KEY.'), 503
    filename = secure_filename(request.form.get('filename') or 'video.mp4')
    ext = os.path.splitext(filename)[1].lower()
    if ext not in VIDEO_EXTENSIONS:
        return jsonify(error='Unsupported video type. Use MP4, WebM, OGV, MOV or M4V.'), 400
    path = f'{uuid.uuid4().hex}/{filename}'
    req = urllib.request.Request(
        f'{supabase_url}/storage/v1/object/upload/sign/{VIDEO_BUCKET}/{path}',
        method='POST', data=b'{}',
        headers={'Authorization': f'Bearer {service_key}', 'apikey': service_key,
                 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return jsonify(error=f'Storage error: {exc.read().decode()[:200]}'), 502
    except Exception as exc:
        return jsonify(error=f'Could not reach video storage: {exc}'), 502
    signed = payload.get('url')
    if not signed:
        return jsonify(error='Could not create an upload URL.'), 502
    return jsonify(upload_url=supabase_url + signed,
                   public_url=f'{supabase_url}/storage/v1/object/public/{VIDEO_BUCKET}/{path}')


@bp.route('/pdf-upload-ticket', methods=['POST'])
@teacher_required
def pdf_upload_ticket():
    """Issue a Supabase Storage signed upload URL for a PDF.

    The teacher's browser uploads the PDF straight to Supabase, bypassing
    Vercel's serverless request-size limit. The service key never leaves the server.
    """
    supabase_url = os.environ.get('SUPABASE_URL', '').rstrip('/')
    service_key = os.environ.get('SUPABASE_SERVICE_KEY', '')
    if not supabase_url or not service_key:
        return jsonify(error='PDF storage is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_KEY.'), 503
    filename = secure_filename(request.form.get('filename') or 'document.pdf')
    ext = os.path.splitext(filename)[1].lower()
    if ext not in PDF_EXTENSIONS:
        return jsonify(error='Unsupported file type. Use PDF only.'), 400
    path = f'{uuid.uuid4().hex}/{filename}'
    req = urllib.request.Request(
        f'{supabase_url}/storage/v1/object/upload/sign/{PDF_BUCKET}/{path}',
        method='POST', data=b'{}',
        headers={'Authorization': f'Bearer {service_key}', 'apikey': service_key,
                 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return jsonify(error=f'Storage error: {exc.read().decode()[:200]}'), 502
    except Exception as exc:
        return jsonify(error=f'Could not reach file storage: {exc}'), 502
    signed = payload.get('url')
    if not signed:
        return jsonify(error='Could not create an upload URL.'), 502
    return jsonify(upload_url=supabase_url + signed,
                   public_url=f'{supabase_url}/storage/v1/object/public/{PDF_BUCKET}/{path}')
