from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import Task
from app import db
from datetime import date, datetime

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/')
@login_required
def index():
    # 获取不同状态的任务
    todo_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='todo'
    ).order_by(
        Task.due_date.asc().nullslast(),
        Task.priority.desc()
    ).all()
    
    in_progress_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='in_progress'
    ).order_by(
        Task.due_date.asc().nullslast(),
        Task.priority.desc()
    ).all()
    
    done_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='done'
    ).order_by(
        Task.updated_at.desc()
    ).limit(20).all()
    
    # 计算任务统计
    total_tasks = Task.query.filter_by(user_id=current_user.id).count()
    completed_tasks = Task.query.filter_by(
        user_id=current_user.id,
        status='done'
    ).count()
    
    overdue_tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.status != 'done',
        Task.due_date < date.today()
    ).count()
    
    return render_template('tasks/index.html',
                         todo_tasks=todo_tasks,
                         in_progress_tasks=in_progress_tasks,
                         done_tasks=done_tasks,
                         total_tasks=total_tasks,
                         completed_tasks=completed_tasks,
                         overdue_tasks=overdue_tasks,
                         user=current_user)

@tasks_bp.route('/add', methods=['POST'])
@login_required
def add():
    title = request.form.get('title')
    description = request.form.get('description', '')
    priority = request.form.get('priority', 'medium')
    due_date_str = request.form.get('due_date')
    
    if not title:
        flash('任务标题不能为空', 'danger')
        return redirect(url_for('tasks.index'))
    
    # 解析截止日期
    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('无效的日期格式', 'danger')
            return redirect(url_for('tasks.index'))
    
    # 创建新任务
    task = Task(
        user_id=current_user.id,
        title=title,
        description=description,
        priority=priority,
        status='todo',
        due_date=due_date
    )
    
    try:
        db.session.add(task)
        db.session.commit()
        flash('任务已添加', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('tasks.index'))

@tasks_bp.route('/<int:task_id>/update', methods=['POST'])
@login_required
def update(task_id):
    task = Task.query.get_or_404(task_id)
    
    # 确认任务属于当前用户
    if task.user_id != current_user.id:
        flash('无权操作此任务', 'danger')
        return redirect(url_for('tasks.index'))
    
    # 更新字段
    title = request.form.get('title')
    description = request.form.get('description')
    priority = request.form.get('priority')
    status = request.form.get('status')
    due_date_str = request.form.get('due_date')
    
    if title:
        task.title = title
    if description is not None:
        task.description = description
    if priority:
        task.priority = priority
    if status:
        task.status = status
    if due_date_str:
        try:
            task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    try:
        db.session.commit()
        flash('任务已更新', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('tasks.index'))

@tasks_bp.route('/<int:task_id>/status', methods=['POST'])
@login_required
def update_status(task_id):
    task = Task.query.get_or_404(task_id)
    
    if task.user_id != current_user.id:
        return jsonify({'success': False, 'error': '无权操作此任务'})
    
    status = request.form.get('status')
    if status:
        task.status = status
        
        try:
            db.session.commit()
            return jsonify({'success': True, 'status': task.status})
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'error': str(e)})
    
    return jsonify({'success': False, 'error': '未提供状态'})

@tasks_bp.route('/<int:task_id>/delete', methods=['POST'])
@login_required
def delete(task_id):
    task = Task.query.get_or_404(task_id)
    
    if task.user_id != current_user.id:
        flash('无权操作此任务', 'danger')
        return redirect(url_for('tasks.index'))
    
    try:
        db.session.delete(task)
        db.session.commit()
        flash('任务已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('tasks.index'))

@tasks_bp.route('/api/stats')
@login_required
def get_stats():
    # 获取任务统计数据
    total = Task.query.filter_by(user_id=current_user.id).count()
    todo = Task.query.filter_by(user_id=current_user.id, status='todo').count()
    in_progress = Task.query.filter_by(user_id=current_user.id, status='in_progress').count()
    done = Task.query.filter_by(user_id=current_user.id, status='done').count()
    
    # 逾期任务
    overdue = Task.query.filter(
        Task.user_id == current_user.id,
        Task.status != 'done',
        Task.due_date < date.today()
    ).count()
    
    # 优先级分布
    priority_stats = {
        'urgent': Task.query.filter_by(user_id=current_user.id, priority='urgent').count(),
        'high': Task.query.filter_by(user_id=current_user.id, priority='high').count(),
        'medium': Task.query.filter_by(user_id=current_user.id, priority='medium').count(),
        'low': Task.query.filter_by(user_id=current_user.id, priority='low').count()
    }
    
    return jsonify({
        'total': total,
        'todo': todo,
        'in_progress': in_progress,
        'done': done,
        'overdue': overdue,
        'priority': priority_stats,
        'completion_rate': round((done / total * 100), 1) if total > 0 else 0
    })
