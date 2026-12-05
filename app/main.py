import hashlib
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort
from . import db
from .models import (User, Course, Lesson, QuizQuestion, Enrollment,
                     LessonProgress, QuizAttempt, course_progress, course_complete)
from .constants import LEVELS, CATEGORIES
from .auth import login_required, current_user

bp = Blueprint('main', __name__)


def enrolled(user_id, course_id):
    return Enrollment.query.filter_by(user_id=user_id, course_id=course_id).first() is not None


@bp.route('/')
def home():
    featured = Course.query.order_by(Course.created_at.desc()).limit(6).all()
    stats = {
        'courses': Course.query.count(),
        'lessons': Lesson.query.count(),
        'learners': User.query.filter_by(role='student').count(),
    }
    return render_template('home.html', featured=featured, stats=stats,
                           categories=CATEGORIES, levels=LEVELS)


@bp.route('/catalog')
def catalog():
    q = (request.args.get('q') or '').strip()
    category = request.args.get('category') or ''
    level = request.args.get('level') or ''
    query = Course.query
    if q:
        like = f'%{q}%'
        query = query.filter(db.or_(Course.title.ilike(like),
                                     Course.summary.ilike(like),
                                     Course.description.ilike(like)))
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    else:
        category = ''
    if level in LEVELS:
        query = query.filter_by(level=level)
    else:
        level = ''
    courses = query.order_by(Course.created_at.desc()).all()
    return render_template('catalog.html', courses=courses, q=q,
                           selected_category=category, selected_level=level,
                           categories=CATEGORIES, levels=LEVELS)


@bp.route('/course/<slug>')
def course_detail(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    user = current_user()
    is_enrolled = bool(user) and enrolled(user.id, course.id)
    done_ids = set()
    progress = (0, len(course.lessons), 0, False)
    if is_enrolled:
        done_ids = {lp.lesson_id for lp in LessonProgress.query.filter(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id.in_([l.id for l in course.lessons] or [0])).all()}
        progress = course_progress(user.id, course)
    return render_template('course.html', course=course, is_enrolled=is_enrolled,
                           done_ids=done_ids, progress=progress)


@bp.route('/course/<slug>/enroll', methods=['POST'])
@login_required
def enroll(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    user = current_user()
    if user.role == 'teacher':
        flash('Teachers can preview courses without enrolling.', 'error')
        return redirect(url_for('main.course_detail', slug=slug))
    if not enrolled(user.id, course.id):
        db.session.add(Enrollment(user_id=user.id, course_id=course.id))
        db.session.commit()
        flash(f'You are enrolled in {course.title}. Happy learning!', 'success')
    return redirect(url_for('main.course_detail', slug=slug))


def _get_lesson_or_404(lesson_id):
    return Lesson.query.get_or_404(lesson_id)


@bp.route('/lesson/<int:lesson_id>')
@login_required
def lesson_view(lesson_id):
    lesson = _get_lesson_or_404(lesson_id)
    course = lesson.course
    user = current_user()
    if not enrolled(user.id, course.id) and course.teacher_id != user.id:
        flash('Enroll in the course to access its lessons.', 'error')
        return redirect(url_for('main.course_detail', slug=course.slug))
    done_ids = {lp.lesson_id for lp in LessonProgress.query.filter_by(user_id=user.id).all()}
    idx = next((i for i, l in enumerate(course.lessons) if l.id == lesson.id), 0)
    prev_lesson = course.lessons[idx - 1] if idx > 0 else None
    next_lesson = course.lessons[idx + 1] if idx + 1 < len(course.lessons) else None
    return render_template('lesson.html', course=course, lesson=lesson,
                           done_ids=done_ids, prev_lesson=prev_lesson, next_lesson=next_lesson)


@bp.route('/lesson/<int:lesson_id>/complete', methods=['POST'])
@login_required
def lesson_complete(lesson_id):
    lesson = _get_lesson_or_404(lesson_id)
    user = current_user()
    if not enrolled(user.id, lesson.course_id) and lesson.course.teacher_id != user.id:
        abort(403)
    exists = LessonProgress.query.filter_by(user_id=user.id, lesson_id=lesson.id).first()
    if not exists:
        db.session.add(LessonProgress(user_id=user.id, lesson_id=lesson.id))
        db.session.commit()
    return redirect(url_for('main.lesson_view', lesson_id=lesson.id))


@bp.route('/course/<slug>/quiz', methods=['GET', 'POST'])
@login_required
def quiz(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    user = current_user()
    if not enrolled(user.id, course.id) and course.teacher_id != user.id:
        flash('Enroll in the course to take its quiz.', 'error')
        return redirect(url_for('main.course_detail', slug=slug))
    questions = course.questions
    if not questions:
        flash('This course does not have a quiz yet.', 'error')
        return redirect(url_for('main.course_detail', slug=slug))
    if request.method == 'POST':
        score = 0
        for q in questions:
            answer = request.form.get(f'q{q.id}')
            if answer is not None and answer.isdigit() and int(answer) == q.correct_index:
                score += 1
        total = len(questions)
        passed = score / total >= 0.6
        attempt = QuizAttempt(user_id=user.id, course_id=course.id,
                              score=score, total=total, passed=passed)
        db.session.add(attempt)
        db.session.commit()
        return redirect(url_for('main.quiz_result', slug=slug, attempt_id=attempt.id))
    return render_template('quiz.html', course=course, questions=questions)


@bp.route('/course/<slug>/quiz/result/<int:attempt_id>')
@login_required
def quiz_result(slug, attempt_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    user = current_user()
    attempt = QuizAttempt.query.get_or_404(attempt_id)
    if attempt.user_id != user.id or attempt.course_id != course.id:
        abort(403)
    done, total, percent, quiz_passed = course_progress(user.id, course)
    complete = course_complete(user.id, course)
    return render_template('quiz_result.html', course=course, attempt=attempt,
                           lessons_done=done, lessons_total=total, complete=complete)


@bp.route('/course/<slug>/certificate')
@login_required
def certificate(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    user = current_user()
    if not course_complete(user.id, course):
        flash('Complete all lessons and pass the quiz to earn this certificate.', 'error')
        return redirect(url_for('main.course_detail', slug=slug))
    code = hashlib.sha256(f'{user.id}-{course.id}-{user.email}'.encode()).hexdigest()[:16].upper()
    return render_template('certificate.html', course=course, user=user, code=code)


@bp.route('/dashboard')
@login_required
def dashboard():
    user = current_user()
    if user.role == 'teacher':
        return redirect(url_for('teacher.dashboard'))
    enrollments = (Enrollment.query.filter_by(user_id=user.id)
                   .order_by(Enrollment.created_at.desc()).all())
    items = []
    for e in enrollments:
        c = e.course
        done, total, percent, quiz_passed = course_progress(user.id, c)
        items.append({'course': c, 'done': done, 'total': total,
                      'percent': percent, 'quiz_passed': quiz_passed,
                      'complete': total > 0 and done == total and quiz_passed})
    return render_template('dashboard.html', items=items)
