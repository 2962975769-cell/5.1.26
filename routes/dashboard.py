from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from models import HealthLog, Emotion, Task, BalanceScore
from app import db
from datetime import date, timedelta
from rules_engine import RulesEngine

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    today = date.today()
    
    # 获取今天的健康日志
    today_health = HealthLog.query.filter_by(
        user_id=current_user.id, 
        date=today
    ).first()
    
    # 获取今天的情绪记录
    today_emotion = Emotion.query.filter_by(
        user_id=current_user.id, 
        date=today
    ).first()
    
    # 获取待办任务
    pending_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='todo'
    ).order_by(
        Task.due_date.asc().nullslast(),
        Task.priority.desc()
    ).all()
    
    # 获取进行中任务
    in_progress_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='in_progress'
    ).order_by(
        Task.due_date.asc().nullslast(),
        Task.priority.desc()
    ).all()
    
    # 获取已完成任务
    completed_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='done'
    ).order_by(
        Task.updated_at.desc()
    ).limit(5).all()
    
    # 计算今日平衡指数
    engine = RulesEngine(current_user)
    balance_data = engine.calculate_balance_index()
    
    # 获取最近7天的平衡指数
    last_7_days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        score = BalanceScore.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if score:
            last_7_days.append({
                'date': d.strftime('%m-%d'),
                'score': score.total_score,
                'health': score.health_score,
                'emotion': score.emotion_score,
                'task': score.task_score
            })
        else:
            last_7_days.append({
                'date': d.strftime('%m-%d'),
                'score': 0,
                'health': 0,
                'emotion': 0,
                'task': 0
            })
    
    return render_template('dashboard/index.html',
                         today_health=today_health,
                         today_emotion=today_emotion,
                         pending_tasks=pending_tasks,
                         in_progress_tasks=in_progress_tasks,
                         completed_tasks=completed_tasks,
                         balance_data=balance_data,
                         last_7_days=last_7_days,
                         user=current_user)

@dashboard_bp.route('/dashboard/api/balance-history')
@login_required
def balance_history():
    days = request.args.get('days', 30, type=int)
    today = date.today()
    
    history_data = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        score = BalanceScore.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if score:
            history_data.append({
                'date': d.strftime('%Y-%m-%d'),
                'total_score': score.total_score,
                'health_score': score.health_score,
                'emotion_score': score.emotion_score,
                'task_score': score.task_score
            })
    
    return jsonify(history_data)

@dashboard_bp.route('/dashboard/api/recommendations')
@login_required
def get_recommendations():
    engine = RulesEngine(current_user)
    recommendations = engine.generate_recommendations()
    return jsonify({
        'recommendations': recommendations,
        'balance_index': engine.calculate_balance_index()
    })
