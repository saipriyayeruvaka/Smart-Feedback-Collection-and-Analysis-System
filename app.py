import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from config import Config
from models import db, User, Feedback
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

# Ensure VADER is available
try:
    nltk.data.find('sentiment/vader_lexicon.zip')
except LookupError:
    nltk.download('vader_lexicon')

sia = SentimentIntensityAnalyzer()

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)

# Init extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


# Wrapper for flask-login
class UserLogin(UserMixin):
    def __init__(self, user):
        self.user = user

    def get_id(self):
        return str(self.user.id)


@login_manager.user_loader
def load_user(user_id):
    u = User.query.get(int(user_id))
    if not u:
        return None
    return UserLogin(u)


@app.before_first_request
def create_tables():
    db.create_all()

    # ✅ Create default admin if not exists
    admin = User.query.filter_by(email="admin@example.com").first()
    if not admin:
        admin = User(name="Admin", email="admin@example.com", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("✅ Default admin created: admin@example.com / admin123")


# ------------------- Pages -------------------

@app.route('/')
def home():
    user_obj = current_user.user if current_user.is_authenticated else None
    return render_template('feedback.html', user_obj=user_obj)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not (email and password):
            flash('Email and password required', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'warning')
            return redirect(url_for('register'))

        user = User(name=name or None, email=email, role='registered')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Invalid credentials', 'danger')
            return redirect(url_for('login'))

        login_user(UserLogin(user))
        flash('Logged in successfully', 'success')

        # ✅ Admin redirect
        if user.role == "admin":
            return redirect(url_for('dashboard'))

        # ✅ Normal user redirect
        return redirect(url_for('home'))

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('home'))


# ------------------- API: submit feedback -------------------
@app.route('/api/feedback', methods=['POST'])
def api_feedback():
    data = request.get_json() or {}

    name = (data.get('name') or '').strip() or None
    email = (data.get('email') or '').strip().lower() or None
    message = (data.get('message') or '').strip()
    type_ = data.get('type', 'general')

    if not message:
        return jsonify({'error': 'Message required'}), 400

    user_id = None
    if current_user.is_authenticated:
        user_obj = User.query.get(int(current_user.get_id()))
        if user_obj:
            user_id = user_obj.id
            name = user_obj.name or name
            email = user_obj.email or email

    scores = sia.polarity_scores(message)
    compound = scores['compound']
    if compound >= 0.05:
        label = 'Positive'
    elif compound <= -0.05:
        label = 'Negative'
    else:
        label = 'Neutral'

    fb = Feedback(
        user_id=user_id,
        name=name,
        email=email,
        message=message,
        sentiment=label,
        score=compound
    )

    db.session.add(fb)
    db.session.commit()

    return jsonify({
        'message': 'Saved',
        'feedback': {
            'id': fb.id,
            'name': fb.name,
            'email': fb.email,
            'sentiment': fb.sentiment,
            'score': fb.score,
            'timestamp': fb.timestamp.isoformat()
        }
    }), 201


# ------------------- API: summary for dashboard -------------------
@app.route('/api/summary')
@login_required
def api_summary():
    uid = int(current_user.get_id())
    user = User.query.get(uid)

    if not user or user.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    total = Feedback.query.count()
    positive = Feedback.query.filter_by(sentiment='Positive').count()
    negative = Feedback.query.filter_by(sentiment='Negative').count()
    neutral = Feedback.query.filter_by(sentiment='Neutral').count()

    latest = Feedback.query.order_by(Feedback.timestamp.desc()).limit(20).all()

    latest_list = [{
        'id': f.id,
        'user_id': f.user_id,
        'name': f.name,
        'email': f.email,
        'message': f.message,
        'sentiment': f.sentiment,
        'score': f.score,
        'timestamp': f.timestamp.isoformat()
    } for f in latest]

    return jsonify({
        'total': total,
        'positive': positive,
        'negative': negative,
        'neutral': neutral,
        'latest': latest_list
    })


# ------------------- Admin Dashboard Page -------------------
@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(int(current_user.get_id()))
    if not user or user.role != "admin":
        flash("Admin access only", "danger")
        return redirect(url_for('home'))

    return render_template('dashboard.html')


# ------------------- My Feedbacks Page -------------------
@app.route('/my-feedbacks')
@login_required
def my_feedbacks():
    uid = int(current_user.get_id())
    feedbacks = Feedback.query.filter_by(user_id=uid).order_by(Feedback.timestamp.desc()).all()
    return render_template('my_feedbacks.html', feedbacks=feedbacks)


if __name__ == '__main__':
    app.run(debug=True)
