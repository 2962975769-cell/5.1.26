from flask import Blueprint, jsonify, request, make_response
from flask_login import login_required, current_user
from models import HealthLog, Emotion, Task, BalanceScore, Goal
from app import db
from datetime import date, timedelta, datetime
import csv
from io import StringIO

api_bp = Blueprint('api', __name__)

@api_bp.route('/balance-index')
@login_required
def get_balance_index():
    """获取生活平衡指数"""
    from rules_engine import RulesEngine
    
    engine = RulesEngine(current_user)
    balance_data = engine.calculate_balance_index()
    
    return jsonify(balance_data)

@api_bp.route('/recommendations')
@login_required
def get_recommendations():
    """获取个性化建议"""
    from rules_engine import RulesEngine
    
    engine = RulesEngine(current_user)
    recommendations = engine.generate_recommendations()
    
    return jsonify({
        'recommendations': recommendations,
        'balance_index': engine.calculate_balance_index()
    })

@api_bp.route('/export/<export_type>')
@login_required
def export_data(export_type):
    """导出数据"""
    today = date.today()
    days = request.args.get('days', 30, type=int)
    start_date = today - timedelta(days=days)
    
    output = StringIO()
    writer = None
    filename = ''
    
    if export_type == 'health':
        # 导出健康数据
        filename = f'health_data_{today.isoformat()}.csv'
        writer = csv.writer(output)
        writer.writerow(['日期', '步数', '饮水量(ml)', '睡眠时长(小时)', '睡眠质量'])
        
        logs = HealthLog.query.filter(
            HealthLog.user_id == current_user.id,
            HealthLog.date >= start_date
        ).order_by(HealthLog.date).all()
        
        for log in logs:
            writer.writerow([
                log.date.isoformat(),
                log.steps,
                log.water,
                log.sleep_hours,
                log.sleep_quality
            ])
    
    elif export_type == 'emotion':
        # 导出情绪数据
        filename = f'emotion_data_{today.isoformat()}.csv'
        writer = csv.writer(output)
        writer.writerow(['日期', '心情', '精力', '压力', '备注'])
        
        emotions = Emotion.query.filter(
            Emotion.user_id == current_user.id,
            Emotion.date >= start_date
        ).order_by(Emotion.date).all()
        
        for emotion in emotions:
            writer.writerow([
                emotion.date.isoformat(),
                emotion.mood,
                emotion.energy,
                emotion.stress,
                emotion.note or ''
            ])
    
    elif export_type == 'tasks':
        # 导出任务数据
        filename = f'tasks_data_{today.isoformat()}.csv'
        writer = csv.writer(output)
        writer.writerow(['任务标题', '描述', '优先级', '状态', '截止日期', '创建时间'])
        
        tasks = Task.query.filter_by(
            user_id=current_user.id
        ).order_by(Task.created_at.desc()).all()
        
        for task in tasks:
            writer.writerow([
                task.title,
                task.description or '',
                task.priority,
                task.status,
                task.due_date.isoformat() if task.due_date else '',
                task.created_at.isoformat() if task.created_at else ''
            ])
    
    elif export_type == 'balance':
        # 导出平衡指数数据
        filename = f'balance_data_{today.isoformat()}.csv'
        writer = csv.writer(output)
        writer.writerow(['日期', '总分', '健康分', '情绪分', '任务分', '睡眠分', '饮水分', '步数分'])
        
        scores = BalanceScore.query.filter(
            BalanceScore.user_id == current_user.id,
            BalanceScore.date >= start_date
        ).order_by(BalanceScore.date).all()
        
        for score in scores:
            writer.writerow([
                score.date.isoformat(),
                score.total_score,
                score.health_score,
                score.emotion_score,
                score.task_score,
                score.sleep_score,
                score.water_score,
                score.steps_score
            ])
    
    elif export_type == 'all':
        # 导出所有数据
        filename = f'all_data_{today.isoformat()}.csv'
        writer = csv.writer(output)
        writer.writerow(['数据类型', '日期', '详情'])
        
        # 健康数据
        logs = HealthLog.query.filter(
            HealthLog.user_id == current_user.id,
            HealthLog.date >= start_date
        ).all()
        for log in logs:
            writer.writerow([
                '健康',
                log.date.isoformat(),
                f'步数:{log.steps}, 饮水:{log.water}ml, 睡眠:{log.sleep_hours}h'
            ])
        
        # 情绪数据
        emotions = Emotion.query.filter(
            Emotion.user_id == current_user.id,
            Emotion.date >= start_date
        ).all()
        for emotion in emotions:
            writer.writerow([
                '情绪',
                emotion.date.isoformat(),
                f'心情:{emotion.mood}, 精力:{emotion.energy}, 压力:{emotion.stress}'
            ])
        
        # 任务数据
        tasks = Task.query.filter_by(user_id=current_user.id).all()
        for task in tasks:
            writer.writerow([
                '任务',
                task.created_at.date().isoformat() if task.created_at else '',
                f'标题:{task.title}, 状态:{task.status}, 优先级:{task.priority}'
            ])
    
    else:
        return jsonify({'error': '无效的导出类型'}), 400
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-type"] = "text/csv"
    
    return response

@api_bp.route('/dashboard-stats')
@login_required
def get_dashboard_stats():
    """获取仪表盘统计数据"""
    today = date.today()
    
    # 今日健康数据
    today_health = HealthLog.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    # 今日情绪
    today_emotion = Emotion.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    # 任务统计
    total_tasks = Task.query.filter_by(user_id=current_user.id).count()
    completed_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='done'
    ).count()
    pending_tasks = total_tasks - completed_tasks
    
    # 最近7天平衡指数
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
                'score': score.total_score
            })
        else:
            last_7_days.append({
                'date': d.strftime('%m-%d'),
                'score': 0
            })
    
    return jsonify({
        'today_health': {
            'steps': today_health.steps if today_health else 0,
            'water': today_health.water if today_health else 0,
            'sleep': today_health.sleep_hours if today_health else 0
        },
        'today_emotion': {
            'mood': today_emotion.mood if today_emotion else 3,
            'energy': today_emotion.energy if today_emotion else 3,
            'stress': today_emotion.stress if today_emotion else 2
        },
        'tasks': {
            'total': total_tasks,
            'completed': completed_tasks,
            'pending': pending_tasks,
            'completion_rate': round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0
        },
        'balance_history': last_7_days
    })
