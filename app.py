from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from config import Config
from datetime import datetime, date, timedelta
from functools import wraps
import json
import csv
from io import StringIO
from flask import make_response

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面'
    
    from models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # 注册蓝图
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.health import health_bp
    from routes.emotion import emotion_bp
    from routes.tasks import tasks_bp
    from routes.goals import goals_bp
    from routes.achievements import achievements_bp
    from routes.api import api_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(health_bp, url_prefix='/health')
    app.register_blueprint(emotion_bp, url_prefix='/emotion')
    app.register_blueprint(tasks_bp, url_prefix='/tasks')
    app.register_blueprint(goals_bp, url_prefix='/goals')
    app.register_blueprint(achievements_bp, url_prefix='/achievements')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.index'))
        return redirect(url_for('auth.login'))
    
    return app

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
