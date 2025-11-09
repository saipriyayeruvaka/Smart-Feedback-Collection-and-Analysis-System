# create_admin.py
from app import app
from models import db, User

def create_admin(email, password, name='Admin'):
    with app.app_context():
        if User.query.filter_by(email=email).first():
            print('User already exists')
            return
        u = User(name=name, email=email, role='admin')
        u.set_password(password)
        db.session.add(u)
        db.session.commit()
        print('Admin created:', email)

if __name__ == '__main__':
    # change email/password here or pass via env/args
    create_admin('admin@gmail.com', 'Password123', 'Site Admin')
