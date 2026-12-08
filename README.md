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
- Attach video (MP4/WebM/MOV) and PDF files to lessons via Supabase Storage signed uploads
- Dashboard shows per-course counts of lessons with video and PDF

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

Run the automated end-to-end checks (31 checks, uses a separate throwaway database):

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
| `SUPABASE_URL` | (none)                           | Required for video/PDF uploads   |
| `SUPABASE_SERVICE_KEY` | (none)                    | Required for video/PDF uploads   |

### Video & PDF uploads (Supabase Storage)

Lessons can have an optional video and/or PDF attached. The flow is:

1. Teacher opens **Edit lesson** and clicks **Upload video** or **Upload PDF**.
2. The browser asks the backend (`/video-upload-ticket` or `/pdf-upload-ticket`) for a **signed Supabase Storage upload URL**.
3. The browser uploads the file **directly to Supabase** (bypassing Vercel's serverless payload limit).
4. The public Supabase URL is stored in a hidden field (`video_url` / `pdf_url`).
5. Teacher clicks **Save lesson** — the URL is persisted to the `Lesson` row.
6. Students see the video player and/or PDF link on the lesson view page.

**Setup:** Create two Supabase Storage buckets named `lesson-videos` and `lesson-pdfs` (public read access), then set `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` in your deployment environment.

## Deploy on Vercel

```powershell
# 1. Install Vercel CLI (if you don't have it)
npm i -g vercel

# 2. From the learnpro/ folder, link and deploy
vercel

# 3. Add environment variables in the Vercel project dashboard:
#    SUPABASE_URL, SUPABASE_SERVICE_KEY, SECRET_KEY, DATABASE_URL
#    (DATABASE_URL can point to a Postgres instance; SQLite works for testing but
#     is ephemeral on serverless platforms.)

# 4. Redeploy after adding env vars
vercel --prod
```

Note: Vercel serverless functions have a request payload limit (~4.5 MB). Video and PDF files are uploaded **directly from the browser to Supabase Storage** via signed URLs, so they never pass through the Vercel function — this keeps large file uploads working on the free tier.

### Deploy on Render (free tier)

(previous Render instructions unchanged...)
