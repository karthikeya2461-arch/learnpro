# LearnPro — Professional Learning Platform

A full-stack educational web application with separate **student** and **teacher** experiences:
course catalog with search and level filters, lesson tracking, quizzes, progress dashboards,
printable certificates, and a complete teacher authoring suite.

Built with **Flask + SQLAlchemy**, server-rendered templates, and a single CSS file — no Node.js required.
Runs on SQLite locally and PostgreSQL in production (via `DATABASE_URL`).

## Features

**Students**
- Register/login, browse and search the catalog by subject, category or level (Certificate → Postgraduate)
- Enroll for free, read lessons, mark them complete, see live progress
- Take the final quiz (60% pass mark, unlimited retakes)
- Earn a printable certificate with a verification ID

**Teachers**
- Dashboard with course/student/enrollment stats and average quiz score
- Create/edit/delete courses, lessons and multiple-choice quiz questions
- Per-course student roster with progress and quiz status

**Security**
- Hashed passwords (Werkzeug), CSRF protection on all POST forms, role-based access control,
  server-side ownership checks on all teacher actions

## Run locally

```powershell
pip install -r requirements.txt
python -m app.seed      # creates demo accounts + 6 sample courses (only needed once)
python run.py           # serves http://localhost:5000
```

Demo accounts (password `demo1234` for both):

| Role    | Email                        |
|---------|------------------------------|
| Teacher | demo.teacher@learnpro.dev    |
| Student | demo.student@learnpro.dev    |

Run the automated end-to-end checks (24 checks, uses a separate throwaway database):

```powershell
python test_app.py
```

## Deploy online (Render — free tier)

1. **Push to GitHub**
   ```powershell
   git init
   git add .
   git commit -m "LearnPro learning platform"
   git branch -M main
   git remote add origin https://github.com/<your-username>/learnpro.git
   git push -u origin main
   ```
2. Go to [render.com](https://render.com), sign up, then **New → Blueprint** and select your repo.
   Render detects `render.yaml` and creates both the web service and a PostgreSQL database.
   `SECRET_KEY` is generated automatically and `DATABASE_URL` is linked to the database.
3. After the first deploy, open the service's **Shell** tab and run:
   ```bash
   python -m app.seed
   ```
   This creates the demo accounts and sample catalog (optional — you can also just register
   a teacher account and author your own courses).
4. Your site is live at `https://<your-service>.onrender.com`.

**Free-tier caveats:** free web services sleep after inactivity (first visit takes ~30s to wake)
and Render's free database offerings have their own limits/expiry — check their current terms.
For anything long-lived, use a paid plan or a host with persistent storage.

### Alternative: PythonAnywhere (simpler, keeps SQLite)

Upload the project, create a virtualenv, `pip install flask flask-sqlalchemy`,
point the WSGI file at `run:app`, and run `python -m app.seed` once in a console.
No `render.yaml` needed; the SQLite file persists on their disk.

## Project structure

```
learnpro/
  run.py               # entry point (also used by gunicorn: `gunicorn run:app`)
  requirements.txt
  render.yaml          # Render blueprint: web service + Postgres
  test_app.py          # 24 end-to-end smoke checks
  app/
    __init__.py        # app factory, config, CSRF protection
    models.py          # User, Course, Lesson, QuizQuestion, Enrollment, progress
    auth.py            # register/login/logout + role guards
    main.py            # catalog, enrollment, lessons, quiz, certificate, student dashboard
    teacher.py         # teacher dashboard + full authoring suite
    seed.py            # demo accounts + sample professional catalog
    constants.py       # levels and categories
  templates/           # Jinja2 templates (base, public, student, teacher/)
  static/              # style.css, main.js
```

## Environment variables

| Variable       | Default                          | Purpose                          |
|----------------|----------------------------------|----------------------------------|
| `SECRET_KEY`   | dev key (change in production!)  | Session signing                  |
| `DATABASE_URL` | `sqlite:///learnpro.db`          | SQLite locally, Postgres in prod |
