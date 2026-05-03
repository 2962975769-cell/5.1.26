from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import Emotion
from app import db
from datetime import date, timedelta

emotion_bp = Blueprint('emotion', __name__)

@emotion_bp.route('/')
@login_required
def index():
    today = date.today()
    
    # 获取今天的情绪记录
    today_emotion = Emotion.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    # 获取最近30天的数据
    last_30_days = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        emotion = Emotion.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if emotion:
            last_30_days.append({
                'date': d.strftime('%m-%d'),
                'mood': emotion.mood,
                'energy': emotion.energy,
                'stress': emotion.stress
            })
        else:
            last_30_days.append({
                'date': d.strftime('%m-%d'),
                'mood': None,
                'energy': None,
                'stress': None
            })
    
    return render_template('emotion/index.html',
                         today_emotion=today_emotion,
                         last_30_days=last_30_days,
                         user=current_user)

@emotion_bp.route('/log', methods=['POST'])
@login_required
def log():
    today = date.today()
    
    # 检查是否已有今日记录
    emotion = Emotion.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not emotion:
        emotion = Emotion(user_id=current_user.id, date=today)
        db.session.add(emotion)
    
    # 更新数据
    mood = request.form.get('mood', type=int)
    energy = request.form.get('energy', type=int)
    stress = request.form.get('stress', type=int)
    note = request.form.get('note', '')
    
    if mood is not None:
        emotion.mood = mood
    if energy is not None:
        emotion.energy = energy
    if stress is not None:
        emotion.stress = stress
    if note is not None:
        emotion.note = note
    
    try:
        db.session.commit()
        flash('情绪记录已更新', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('emotion.index'))

@emotion_bp.route('/api/history')
@login_required
def get_history():
    days = request.args.get('days', 30, type=int)
    today = date.today()
    
    history_data = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        emotion = Emotion.query.filter_by(
            user_id=current_user.id,
            date=d
        ).first()
        if emotion:
            history_data.append({
                'date': d.strftime('%Y-%m-%d'),
                'mood': emotion.mood,
                'energy': emotion.energy,
                'stress': emotion.stress,
                'note': emotion.note
            })
    
    return jsonify(history_data)

@emotion_bp.route('/api/stats')
@login_required
def get_stats():
    days = request.args.get('days', 30, type=int)
    today = date.today()
    start_date = today - timedelta(days=days - 1)
    
    emotions = Emotion.query.filter(
        Emotion.user_id == current_user.id,
        Emotion.date >= start_date
    ).all()
    
    if not emotions:
        return jsonify({
            'avg_mood': 0,
            'avg_energy': 0,
            'avg_stress': 0,
            'mood_distribution': {},
            'total_records': 0
        })
    
    # 计算平均值
    avg_mood = sum(e.mood for e in emotions) / len(emotions)
    avg_energy = sum(e.energy for e in emotions) / len(emotions)
    avg_stress = sum(e.stress for e in emotions) / len(emotions)
    
    # 计算情绪分布
    mood_distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for e in emotions:
        if e.mood in mood_distribution:
            mood_distribution[e.mood] += 1
    
    return jsonify({
        'avg_mood': round(avg_mood, 1),
        'avg_energy': round(avg_energy, 1),
        'avg_stress': round(avg_stress, 1),
        'mood_distribution': mood_distribution,
        'total_records': len(emotions)
    })
