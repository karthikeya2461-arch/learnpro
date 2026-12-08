"""End-to-end smoke test of the main LearnPro flows using Flask's test client.

Runs against its own throwaway SQLite database (test_learnpro.db), never the real one.
Run:  python test_app.py
"""
import os
import re

os.environ['DATABASE_URL'] = 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_learnpro.db')
os.environ['SECRET_KEY'] = 'test-secret'

db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_learnpro.db')
if os.path.exists(db_path):
    os.remove(db_path)

from app import create_app  # noqa: E402
from app.seed import seed  # noqa: E402

app = create_app()
app.config['TESTING'] = True
seed()

checks = []


def check(name, condition):
    checks.append((name, bool(condition)))
    print(('PASS' if condition else 'FAIL') + '  ' + name)


def csrf(client):
    with client.session_transaction() as sess:
        return sess.get('csrf_token')


def post(client, url, data=None, follow=True):
    data = dict(data or {})
    data['csrf_token'] = csrf(client)
    return client.post(url, data=data, follow_redirects=follow)


client = app.test_client()

# Public pages
r = client.get('/')
check('Home page renders', r.status_code == 200 and b'LearnPro' in r.data)
r = client.get('/catalog')
check('Catalog lists seeded courses', r.status_code == 200 and b'Python for Data Science' in r.data)
r = client.get('/catalog?q=python')
check('Catalog search works', b'Python for Data Science' in r.data and b'Digital Marketing' not in r.data)
r = client.get('/catalog?level=Postgraduate')
check('Level filter works', b'Machine Learning' in r.data and b'Digital Marketing' not in r.data)
r = client.get('/course/python-for-data-science')
check('Course detail renders', r.status_code == 200 and b'Wrangling Data with pandas' in r.data)

# CSRF rejection
r = client.post('/login', data={'email': 'x@y.z', 'password': 'nope'})
check('POST without CSRF token is rejected', r.status_code == 400)

# Registration
client.get('/register')
r = post(client, '/register', {'name': 'Test Learner', 'email': 'learner@test.dev',
                               'password': 'secret1', 'role': 'student'})
check('Student registration works', r.status_code == 200 and b'My learning' in r.data)

# Enroll + complete lessons
post(client, '/course/python-for-data-science/enroll')
r = client.get('/course/python-for-data-science')
check('Enrollment shows progress UI', b'Your progress' in r.data)

from app.models import Course, Lesson, QuizQuestion  # noqa: E402
with app.app_context():
    course = Course.query.filter_by(slug='python-for-data-science').first()
    lesson_ids = [l.id for l in course.lessons]
    questions = course.questions

for lid in lesson_ids:
    r = client.get(f'/lesson/{lid}')
    check(f'Lesson {lid} renders', r.status_code == 200)
    post(client, f'/lesson/{lid}/complete')
r = client.get('/course/python-for-data-science')
check('All lessons marked complete', b'4 of 4 lessons complete' in r.data)

# Quiz: wrong answers -> fail, correct answers -> pass
wrong = {f'q{q.id}': str((q.correct_index + 1) % 4) for q in questions}
r = post(client, '/course/python-for-data-science/quiz', wrong)
check('Failing quiz shows retake', b'Retake quiz' in r.data)
right = {f'q{q.id}': str(q.correct_index) for q in questions}
r = post(client, '/course/python-for-data-science/quiz', right)
check('Passing quiz shows certificate link', b'certificate' in r.data.lower())
r = client.get('/course/python-for-data-science/certificate')
check('Certificate renders with name and verification ID', r.status_code == 200
      and b'Test Learner' in r.data and b'Verification ID' in r.data)

# Teacher flow
teacher = app.test_client()
teacher.get('/login')
r = post(teacher, '/login', {'email': 'demo.teacher@learnpro.dev', 'password': 'demo1234'})
check('Teacher login reaches dashboard', r.status_code == 200 and b'Teacher dashboard' in r.data)
r = post(teacher, '/teacher/courses/new', {
    'title': 'Test Automation Course', 'summary': 'A course created by the automated test suite.',
    'description': '<p>Testing.</p>', 'category': 'Technology', 'level': 'Certificate',
    'duration_hours': '5', 'color': '#123456', 'icon': '💻'})
check('Teacher can create a course', b'Course created' in r.data or b'Edit course' in r.data)
with app.app_context():
    new_course = Course.query.filter_by(title='Test Automation Course').first()
check('New course persisted', new_course is not None)
r = post(teacher, f'/teacher/courses/{new_course.id}/lessons/new', {'title': 'First Test Lesson'})
check('Teacher can add a lesson', b'Edit lesson' in r.data)
r = post(teacher, f'/teacher/courses/{new_course.id}/questions', {
    'text': 'What is 2 + 2?', 'option0': '3', 'option1': '4', 'option2': '5', 'option3': '6',
    'correct': '1'})
check('Teacher can add a quiz question', b'Question added' in r.data)
r = teacher.get(f'/teacher/courses/{new_course.id}/students')
check('Roster page renders', r.status_code == 200)

# ---- Video / PDF upload endpoints ----
# (Supabase not configured in tests, so these should return 503 service unavailable)
r = post(teacher, '/teacher/video-upload-ticket', {'filename': 'test.mp4'})
check('Video upload ticket returns 503 without Supabase config', r.status_code == 503)

r = post(teacher, '/teacher/pdf-upload-ticket', {'filename': 'test.pdf'})
check('PDF upload ticket returns 503 without Supabase config', r.status_code == 503)

# Teacher can save a lesson with video_url and pdf_url directly (no Supabase in test env)
r = post(teacher, f'/teacher/lessons/{lesson_ids[0]}/edit', {
    'title': 'Updated Lesson Title',
    'content': '<p>Updated content.</p>',
    'video_url': 'https://example.com/video.mp4',
    'pdf_url': 'https://example.com/document.pdf',
    'duration_min': '20'})
check('Teacher can save lesson with video_url and pdf_url', b'Lesson saved' in r.data)

# Lesson view displays video player and PDF link
r = client.get(f'/lesson/{lesson_ids[0]}')
check('Lesson view shows video player when video_url set', b'lesson-video' in r.data or b'video' in r.data.lower())
check('Lesson view shows PDF link when pdf_url set', b'Open lesson PDF' in r.data or b'.pdf' in r.data.lower())

# Teacher dashboard shows video/PDF counts
r = teacher.get('/teacher/')
check('Teacher dashboard shows With Video column', b'With Video' in r.data)
check('Teacher dashboard shows With PDF column', b'With PDF' in r.data)

# Access control
r = client.get('/teacher/')
check('Students blocked from teacher area', r.status_code in (302, 403) or b'teachers only' in r.data)
anon = app.test_client()
r = anon.get(f'/lesson/{lesson_ids[0]}')
check('Anonymous users redirected to login', r.status_code == 302 and '/login' in r.headers.get('Location', ''))

failed = [n for n, ok in checks if not ok]
print(f'\n{len(checks) - len(failed)}/{len(checks)} checks passed.')
if failed:
    raise SystemExit('FAILED: ' + ', '.join(failed))
print('ALL CHECKS PASSED')
