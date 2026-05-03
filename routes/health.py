from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import HealthLog
from app import db
from datetime import date, timedelta

health_bp = Blueprint('health', __name__)

@health_bp.route('/')
@login_required
def index():
    today = date.today()
    
    # 获取今天的健康日志
    today_log = HealthLog.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    # 获取最近7天的数据
    last_7_days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        log = HealthLog.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if log:
            last_7_days.append({
                'date': d.strftime('%m-%d'),
                'steps': log.steps,
                'water': log.water,
                'sleep': log.sleep_hours,
                'sleep_quality': log.sleep_quality
            })
        else:
            last_7_days.append({
                'date': d.strftime('%m-%d'),
                'steps': 0,
                'water': 0,
                'sleep': 0,
                'sleep_quality': 0
            })
    
    return render_template('health/index.html',
                         today_log=today_log,
                         last_7_days=last_7_days,
                         user=current_user)

@health_bp.route('/log', methods=['POST'])
@login_required
def log():
    today = date.today()
    
    # 检查是否已有今日日志
    log = HealthLog.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not log:
        log = HealthLog(user_id=current_user.id, date=today)
        db.session.add(log)
    
    # 更新数据
    steps = request.form.get('steps', type=int)
    water = request.form.get('water', type=int)
    sleep_hours = request.form.get('sleep_hours', type=float)
    sleep_quality = request.form.get('sleep_quality', type=int)
    
    if steps is not None:
        log.steps = steps
    if water is not None:
        log.water = water
    if sleep_hours is not None:
        log.sleep_hours = sleep_hours
    if sleep_quality is not None:
        log.sleep_quality = sleep_quality
    
    try:
        db.session.commit()
        flash('健康数据已更新', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('health.index'))

@health_bp.route('/update-steps', methods=['POST'])
@login_required
def update_steps():
    today = date.today()
    
    log = HealthLog.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not log:
        log = HealthLog(user_id=current_user.id, date=today)
        db.session.add(log)
    
    increment = request.form.get('increment', 0, type=int)
    log.steps = max(0, log.steps + increment)
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'steps': log.steps,
            'percentage': min(100, round((log.steps / current_user.steps_goal) * 100, 1))
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@health_bp.route('/update-water', methods=['POST'])
@login_required
def update_water():
    today = date.today()
    
    log = HealthLog.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not log:
        log = HealthLog(user_id=current_user.id, date=today)
        db.session.add(log)
    
    increment = request.form.get('increment', 0, type=int)
    log.water = max(0, log.water + increment)
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'water': log.water,
            'percentage': min(100, round((log.water / current_user.water_goal) * 100, 1))
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@health_bp.route('/api/history')
@login_required
def get_history():
    days = request.args.get('days', 30, type=int)
    today = date.today()
    
    history_data = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        log = HealthLog.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if log:
            history_data.append({
                'date': d.strftime('%Y-%m-%d'),
                'steps': log.steps,
                'water': log.water,
                'sleep_hours': log.sleep_hours,
                'sleep_quality': log.sleep_quality
            })
    
    return jsonify(history_data)
