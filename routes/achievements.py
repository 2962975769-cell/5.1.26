from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from models import Achievement, UserAchievement
from app import db
from config import Config

achievements_bp = Blueprint('achievements', __name__)

@achievements_bp.route('/')
@login_required
def index():
    # 获取所有成就
    all_achievements = Achievement.query.all()
    
    # 获取用户已解锁的成就
    user_achievement_ids = [ua.achievement_id for ua in 
                            UserAchievement.query.filter_by(user_id=current_user.id).all()]
    
    # 分类成就
    unlocked = []
    locked = []
    
    for achievement in all_achievements:
        if achievement.id in user_achievement_ids:
            unlocked.append(achievement)
        else:
            locked.append(achievement)
    
    # 计算进度
    total_count = len(all_achievements)
    unlocked_count = len(unlocked)
    progress = (unlocked_count / total_count * 100) if total_count > 0 else 0
    
    return render_template('achievements/index.html',
                         unlocked=unlocked,
                         locked=locked,
                         total_count=total_count,
                         unlocked_count=unlocked_count,
                         progress=progress,
                         user=current_user)

@achievements_bp.route('/api/check')
@login_required
def check_achievements():
    """检查用户是否满足新的成就条件"""
    from rules_engine import RulesEngine
    
    engine = RulesEngine(current_user)
    new_achievements = engine.check_all_achievements()
    
    return jsonify({
        'new_achievements': [a.name for a in new_achievements],
        'count': len(new_achievements)
    })

@achievements_bp.route('/api/user-achievements')
@login_required
def get_user_achievements():
    """获取用户成就列表"""
    user_achievements = UserAchievement.query.filter_by(
        user_id=current_user.id
    ).order_by(UserAchievement.unlocked_at.desc()).all()
    
    result = []
    for ua in user_achievements:
        result.append({
            'id': ua.achievement.id,
            'key': ua.achievement.key,
            'name': ua.achievement.name,
            'description': ua.achievement.description,
            'icon': ua.achievement.icon,
            'unlocked_at': ua.unlocked_at.isoformat() if ua.unlocked_at else None
        })
    
    return jsonify(result)

@achievements_bp.route('/api/all-achievements')
@login_required
def get_all_achievements():
    """获取所有成就定义"""
    achievements = Achievement.query.all()
    user_achievement_ids = [ua.achievement_id for ua in 
                            UserAchievement.query.filter_by(user_id=current_user.id).all()]
    
    result = []
    for a in achievements:
        result.append({
            'id': a.id,
            'key': a.key,
            'name': a.name,
            'description': a.description,
            'icon': a.icon,
            'unlocked': a.id in user_achievement_ids
        })
    
    return jsonify(result)

def init_achievements():
    """初始化成就数据"""
    achievements_config = Config.ACHIEVEMENTS
    
    for key, data in achievements_config.items():
        # 检查是否已存在
        existing = Achievement.query.filter_by(key=key).first()
        if not existing:
            achievement = Achievement(
                key=key,
                name=data['name'],
                description=data['description'],
                icon=data['icon']
            )
            db.session.add(achievement)
    
    db.session.commit()
