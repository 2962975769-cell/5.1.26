from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import Goal
from app import db
from datetime import date, datetime

goals_bp = Blueprint('goals', __name__)

@goals_bp.route('/')
@login_required
def index():
    # 获取所有目标
    active_goals = Goal.query.filter_by(
        user_id=current_user.id,
        achieved=False
    ).order_by(Goal.deadline.asc().nullslast()).all()
    
    achieved_goals = Goal.query.filter_by(
        user_id=current_user.id,
        achieved=True
    ).order_by(Goal.achieved_at.desc()).limit(10).all()
    
    return render_template('goals/index.html',
                         active_goals=active_goals,
                         achieved_goals=achieved_goals,
                         user=current_user)

@goals_bp.route('/add', methods=['POST'])
@login_required
def add():
    name = request.form.get('name')
    category = request.form.get('category')
    target_value = request.form.get('target_value', type=float)
    unit = request.form.get('unit', '')
    deadline_str = request.form.get('deadline')
    
    if not all([name, category, target_value]):
        flash('请填写所有必填字段', 'danger')
        return redirect(url_for('goals.index'))
    
    # 解析截止日期
    deadline = None
    if deadline_str:
        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
        except ValueError:
            flash('无效的日期格式', 'danger')
            return redirect(url_for('goals.index'))
    
    # 创建新目标
    goal = Goal(
        user_id=current_user.id,
        name=name,
        category=category,
        target_value=target_value,
        current_value=0,
        unit=unit,
        deadline=deadline,
        achieved=False
    )
    
    try:
        db.session.add(goal)
        db.session.commit()
        flash('目标已添加', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('goals.index'))

@goals_bp.route('/<int:goal_id>/update', methods=['POST'])
@login_required
def update(goal_id):
    goal = Goal.query.get_or_404(goal_id)
    
    if goal.user_id != current_user.id:
        flash('无权操作此目标', 'danger')
        return redirect(url_for('goals.index'))
    
    # 更新字段
    name = request.form.get('name')
    category = request.form.get('category')
    target_value = request.form.get('target_value', type=float)
    current_value = request.form.get('current_value', type=float)
    unit = request.form.get('unit')
    deadline_str = request.form.get('deadline')
    
    if name:
        goal.name = name
    if category:
        goal.category = category
    if target_value is not None:
        goal.target_value = target_value
    if current_value is not None:
        goal.current_value = current_value
    if unit is not None:
        goal.unit = unit
    if deadline_str:
        try:
            goal.deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    try:
        db.session.commit()
        flash('目标已更新', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('goals.index'))

@goals_bp.route('/<int:goal_id>/progress', methods=['POST'])
@login_required
def update_progress(goal_id):
    goal = Goal.query.get_or_404(goal_id)
    
    if goal.user_id != current_user.id:
        return jsonify({'success': False, 'error': '无权操作此目标'})
    
    increment = request.form.get('increment', type=float)
    if increment is not None:
        goal.current_value = max(0, goal.current_value + increment)
        
        # 检查是否达成目标
        if goal.current_value >= goal.target_value and not goal.achieved:
            goal.achieved = True
            goal.achieved_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'current_value': goal.current_value,
            'target_value': goal.target_value,
            'percentage': round((goal.current_value / goal.target_value * 100), 1) if goal.target_value > 0 else 0,
            'achieved': goal.achieved
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@goals_bp.route('/<int:goal_id>/delete', methods=['POST'])
@login_required
def delete(goal_id):
    goal = Goal.query.get_or_404(goal_id)
    
    if goal.user_id != current_user.id:
        flash('无权操作此目标', 'danger')
        return redirect(url_for('goals.index'))
    
    try:
        db.session.delete(goal)
        db.session.commit()
        flash('目标已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('goals.index'))

@goals_bp.route('/api/stats')
@login_required
def get_stats():
    # 获取目标统计
    total = Goal.query.filter_by(user_id=current_user.id).count()
    active = Goal.query.filter_by(user_id=current_user.id, achieved=False).count()
    achieved = Goal.query.filter_by(user_id=current_user.id, achieved=True).count()
    
    # 分类统计
    category_stats = {}
    categories = ['steps', 'water', 'sleep', 'task', 'emotion', 'other']
    for cat in categories:
        category_stats[cat] = Goal.query.filter_by(
            user_id=current_user.id,
            category=cat
        ).count()
    
    return jsonify({
        'total': total,
        'active': active,
        'achieved': achieved,
        'categories': category_stats,
        'achievement_rate': round((achieved / total * 100), 1) if total > 0 else 0
    })
