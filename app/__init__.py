import os
import secrets
from flask import Flask, session, request, abort
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__, template_folder=os.path.join(root, 'templates'),
                static_folder=os.path.join(root, 'static'))
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')
    url = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(root, 'learnpro.db'))
    if url.startswith('postgres://'):
        url = url.replace('postgres://', 'postgresql://', 1)
    if url.startswith('postgresql://'):
        # SQLAlchemy 2 defaults postgresql:// to psycopg v3; we ship psycopg2.
        url = url.replace('postgresql://', 'postgresql+psycopg2://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    from . import models  # noqa: F401
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .teacher import bp as teacher_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(teacher_bp)

    @app.route('/_diag')
    def diag():
        url = os.environ.get('DATABASE_URL')
        return {
            'database_url_set': url is not None,
            'database_url_prefix': (url[:25] + '...') if url else None,
            'secret_key_set': bool(os.environ.get('SECRET_KEY')),
            'all_env_keys_with_url_or_secret': sorted(k for k in os.environ if 'URL' in k or 'SECRET' in k),
        }

    with app.app_context():
        try:
            db.create_all()
        except Exception as exc:  # keep the app up so /_diag can report the issue
            print('DB init error:', exc)

    @app.before_request
    def csrf_protect():
        if request.method == 'POST':
            token = session.get('csrf_token')
            if not token or request.form.get('csrf_token') != token:
                abort(400, 'Invalid or missing CSRF token. Go back and try again.')

    @app.context_processor
    def inject_csrf():
        def csrf_token():
            if 'csrf_token' not in session:
                session['csrf_token'] = secrets.token_hex(16)
            return session['csrf_token']
        return dict(csrf_token=csrf_token)

    return app
