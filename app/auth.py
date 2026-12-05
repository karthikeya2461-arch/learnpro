from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from . import db
from .models import User

bp = Blueprint('auth', __name__)


def current_user():
    uid = session.get('user_id')
    return User.query.get(uid) if uid else None


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get('user_id'):
            flash('Please log in to continue.', 'error')
            return redirect(url_for('auth.login', next=request.path))
        return f(*args, **kwargs)
    return wrapper


def teacher_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            flash('Please log in to continue.', 'error')
            return redirect(url_for('auth.login', next=request.path))
        if user.role != 'teacher':
            flash('That area is for teachers only.', 'error')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return wrapper


@bp.app_context_processor
def inject_user():
    return dict(current_user=current_user())


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        role = request.form.get('role', 'student')
        if role not in ('student', 'teacher'):
            role = 'student'
        if len(name) < 2 or '@' not in email or len(password) < 6:
            flash('Please enter a name, a valid email, and a password of at least 6 characters.', 'error')
            return render_template('register.html', form=request.form)
        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'error')
            return render_template('register.html', form=request.form)
        user = User(name=name, email=email, role=role,
                    password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        session.clear()
        session['user_id'] = user.id
        flash(f'Welcome to LearnPro, {user.name}!', 'success')
        return redirect(url_for('teacher.dashboard' if user.role == 'teacher' else 'main.dashboard'))
    return render_template('register.html', form={})


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid email or password.', 'error')
            return render_template('login.html', email=email)
        session.clear()
        session['user_id'] = user.id
        flash(f'Welcome back, {user.name}!', 'success')
        nxt = request.args.get('next')
        if nxt and nxt.startswith('/'):
            return redirect(nxt)
        return redirect(url_for('teacher.dashboard' if user.role == 'teacher' else 'main.dashboard'))
    return render_template('login.html', email='')


@bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.home'))
