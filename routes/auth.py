from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import User
from app import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # 验证输入
        if not all([username, email, password, confirm_password]):
            flash('请填写所有必填字段', 'danger')
            return redirect(url_for('auth.register'))
        
        if password != confirm_password:
            flash('两次输入的密码不一致', 'danger')
            return redirect(url_for('auth.register'))
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            flash('用户名已被使用', 'danger')
            return redirect(url_for('auth.register'))
        
        # 检查邮箱是否已存在
        if User.query.filter_by(email=email).first():
            flash('邮箱已被注册', 'danger')
            return redirect(url_for('auth.register'))
        
        # 创建新用户
        user = User(username=username, email=email)
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('注册成功！请登录', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('注册失败，请重试', 'danger')
            return redirect(url_for('auth.register'))
    
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        username_or_email = request.form.get('username_or_email')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        # 尝试通过用户名或邮箱查找用户
        user = User.query.filter(
            (User.username == username_or_email) | 
            (User.email == username_or_email)
        ).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash(f'欢迎回来，{user.username}！', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        else:
            flash('用户名/邮箱或密码错误', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已成功登出', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # 更新个人信息
        username = request.form.get('username')
        email = request.form.get('email')
        steps_goal = request.form.get('steps_goal', type=int)
        water_goal = request.form.get('water_goal', type=int)
        sleep_goal = request.form.get('sleep_goal', type=int)
        
        # 检查用户名是否已被其他用户使用
        if username != current_user.username:
            if User.query.filter_by(username=username).first():
                flash('用户名已被使用', 'danger')
                return redirect(url_for('auth.profile'))
        
        # 检查邮箱是否已被其他用户使用
        if email != current_user.email:
            if User.query.filter_by(email=email).first():
                flash('邮箱已被注册', 'danger')
                return redirect(url_for('auth.profile'))
        
        current_user.username = username
        current_user.email = email
        current_user.steps_goal = steps_goal or 8000
        current_user.water_goal = water_goal or 2000
        current_user.sleep_goal = sleep_goal or 8
        
        try:
            db.session.commit()
            flash('个人信息已更新', 'success')
        except Exception as e:
            db.session.rollback()
            flash('更新失败，请重试', 'danger')
        
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html')
