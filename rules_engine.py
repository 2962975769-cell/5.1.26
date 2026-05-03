from models import HealthLog, Emotion, Task, BalanceScore, UserAchievement, Achievement
from app import db
from datetime import date, timedelta, datetime
from config import Config

class RulesEngine:
    def __init__(self, user):
        self.user = user
        self.today = date.today()
    
    def calculate_balance_index(self):
        """计算生活平衡指数"""
        # 获取今日数据
        today_health = HealthLog.query.filter_by(
            user_id=self.user.id,
            date=self.today
        ).first()
        
        today_emotion = Emotion.query.filter_by(
            user_id=self.user.id,
            date=self.today
        ).first()
        
        # 获取任务数据
        pending_tasks = Task.query.filter(
            Task.user_id == self.user.id,
            Task.status != 'done'
        ).count()
        
        overdue_tasks = Task.query.filter(
            Task.user_id == self.user.id,
            Task.status != 'done',
            Task.due_date < self.today
        ).count()
        
        # 计算各维度得分 (0-100)
        
        # 1. 步数得分
        steps_score = 0
        if today_health and today_health.steps > 0:
            steps_goal = self.user.steps_goal or 8000
            steps_ratio = min(today_health.steps / steps_goal, 1.5)
            steps_score = min(steps_ratio * 100, 100)
        
        # 2. 饮水分
        water_score = 0
        if today_health and today_health.water > 0:
            water_goal = self.user.water_goal or 2000
            water_ratio = min(today_health.water / water_goal, 1.5)
            water_score = min(water_ratio * 100, 100)
        
        # 3. 睡眠得分
        sleep_score = 0
        if today_health:
            sleep_goal = self.user.sleep_goal or 8
            # 睡眠时长得分
            if today_health.sleep_hours > 0:
                sleep_hours_ratio = min(today_health.sleep_hours / sleep_goal, 1.2)
                sleep_hours_score = min(sleep_hours_ratio * 100, 100)
                
                # 睡眠质量得分 (1-5转换为0-100)
                sleep_quality_score = ((today_health.sleep_quality - 1) / 4) * 100
                
                # 综合睡眠得分
                sleep_score = sleep_hours_score * 0.7 + sleep_quality_score * 0.3
        
        # 4. 健康综合分 (步数+饮水+睡眠)
        health_score = (steps_score * 0.3 + water_score * 0.3 + sleep_score * 0.4)
        
        # 5. 情绪得分
        emotion_score = 50  # 默认中性
        if today_emotion:
            # 心情 (1-5 -> 0-100)
            mood_score = ((today_emotion.mood - 1) / 4) * 100
            # 精力 (1-5 -> 0-100)
            energy_score = ((today_emotion.energy - 1) / 4) * 100
            # 压力 (1-5 -> 100-0, 压力越低得分越高)
            stress_score = (1 - (today_emotion.stress - 1) / 4) * 100
            
            emotion_score = mood_score * 0.5 + energy_score * 0.3 + stress_score * 0.2
        
        # 6. 任务管理得分
        task_score = 70  # 默认得分
        total_tasks = Task.query.filter_by(user_id=self.user.id).count()
        
        if total_tasks > 0:
            # 完成率
            completed_tasks = Task.query.filter_by(
                user_id=self.user.id,
                status='done'
            ).count()
            completion_rate = completed_tasks / total_tasks
            
            # 逾期惩罚
            overdue_penalty = overdue_tasks * 10
            overdue_penalty = min(overdue_penalty, 50)
            
            # 任务堆积惩罚 (超过10个待办任务)
            backlog_penalty = max(0, pending_tasks - 10) * 2
            backlog_penalty = min(backlog_penalty, 30)
            
            # 计算任务得分
            task_score = (completion_rate * 100) - overdue_penalty - backlog_penalty
            task_score = max(task_score, 0)
        
        # 计算总分
        total_score = (
            health_score * 0.35 +
            emotion_score * 0.25 +
            task_score * 0.20 +
            steps_score * 0.10 +
            water_score * 0.05 +
            sleep_score * 0.05
        )
        
        # 保存到数据库
        balance_score = BalanceScore.query.filter_by(
            user_id=self.user.id,
            date=self.today
        ).first()
        
        if not balance_score:
            balance_score = BalanceScore(
                user_id=self.user.id,
                date=self.today
            )
            db.session.add(balance_score)
        
        balance_score.total_score = round(total_score, 1)
        balance_score.health_score = round(health_score, 1)
        balance_score.emotion_score = round(emotion_score, 1)
        balance_score.task_score = round(task_score, 1)
        balance_score.sleep_score = round(sleep_score, 1)
        balance_score.water_score = round(water_score, 1)
        balance_score.steps_score = round(steps_score, 1)
        
        db.session.commit()
        
        # 确定平衡状态
        if total_score >= 80:
            status = 'excellent'
            status_text = '平衡极佳'
        elif total_score >= 60:
            status = 'good'
            status_text = '平衡良好'
        elif total_score >= 40:
            status = 'fair'
            status_text = '平衡一般'
        else:
            status = 'poor'
            status_text = '需要改进'
        
        return {
            'total_score': round(total_score, 1),
            'health_score': round(health_score, 1),
            'emotion_score': round(emotion_score, 1),
            'task_score': round(task_score, 1),
            'steps_score': round(steps_score, 1),
            'water_score': round(water_score, 1),
            'sleep_score': round(sleep_score, 1),
            'status': status,
            'status_text': status_text,
            'pending_tasks': pending_tasks,
            'overdue_tasks': overdue_tasks
        }
    
    def generate_recommendations(self):
        """生成个性化建议"""
        recommendations = []
        today_health = HealthLog.query.filter_by(
            user_id=self.user.id,
            date=self.today
        ).first()
        
        today_emotion = Emotion.query.filter_by(
            user_id=self.user.id,
            date=self.today
        ).first()
        
        # 检查睡眠
        sleep_goal = self.user.sleep_goal or 8
        if today_health:
            if today_health.sleep_hours < 6:
                recommendations.append({
                    'type': 'warning',
                    'category': 'sleep',
                    'title': '睡眠不足',
                    'message': f'您昨晚只睡了{today_health.sleep_hours}小时，建议今天午休20-30分钟恢复精力。',
                    'priority': 'high'
                })
            elif today_health.sleep_hours < sleep_goal:
                recommendations.append({
                    'type': 'info',
                    'category': 'sleep',
                    'title': '睡眠提醒',
                    'message': f'建议今晚提前入睡，争取达到{sleep_goal}小时的目标睡眠时间。',
                    'priority': 'medium'
                })
            
            if today_health.sleep_quality <= 2:
                recommendations.append({
                    'type': 'warning',
                    'category': 'sleep',
                    'title': '睡眠质量不佳',
                    'message': '昨晚睡眠质量较差，建议睡前避免使用电子设备，保持卧室黑暗安静。',
                    'priority': 'high'
                })
        
        # 检查饮水
        water_goal = self.user.water_goal or 2000
        if today_health:
            if today_health.water < 500:
                recommendations.append({
                    'type': 'warning',
                    'category': 'water',
                    'title': '饮水不足',
                    'message': '今天饮水较少，建议立即喝一杯水，保持充足的水分摄入。',
                    'priority': 'high'
                })
            elif today_health.water < water_goal * 0.5:
                recommendations.append({
                    'type': 'info',
                    'category': 'water',
                    'title': '饮水提醒',
                    'message': f'今天还需要喝{water_goal - today_health.water}ml水才能达到目标。',
                    'priority': 'medium'
                })
        
        # 检查步数
        steps_goal = self.user.steps_goal or 8000
        if today_health:
            if today_health.steps < 1000:
                recommendations.append({
                    'type': 'warning',
                    'category': 'steps',
                    'title': '活动不足',
                    'message': '今天步数较少，建议起身活动一下，散步10分钟有助于提高精力。',
                    'priority': 'high'
                })
            elif today_health.steps < steps_goal * 0.3:
                recommendations.append({
                    'type': 'info',
                    'category': 'steps',
                    'title': '运动提醒',
                    'message': f'距离今天的步数目标还差{steps_goal - today_health.steps}步，利用碎片时间多走动吧。',
                    'priority': 'medium'
                })
        
        # 检查情绪
        if today_emotion:
            if today_emotion.mood <= 2:
                recommendations.append({
                    'type': 'warning',
                    'category': 'emotion',
                    'title': '情绪低落',
                    'message': '今天心情不太好，可以尝试做些让自己开心的事，比如听音乐、看喜欢的视频或与朋友聊天。',
                    'priority': 'high'
                })
            
            if today_emotion.stress >= 4:
                recommendations.append({
                    'type': 'warning',
                    'category': 'emotion',
                    'title': '压力较大',
                    'message': '感觉压力较大，建议进行5分钟深呼吸或冥想，暂时放下工作休息一下。',
                    'priority': 'high'
                })
            
            if today_emotion.energy <= 2:
                recommendations.append({
                    'type': 'info',
                    'category': 'emotion',
                    'title': '精力不足',
                    'message': '精力水平较低，建议补充水分，适当休息，或吃一些健康的零食补充能量。',
                    'priority': 'medium'
                })
        
        # 检查任务
        pending_tasks = Task.query.filter(
            Task.user_id == self.user.id,
            Task.status != 'done'
        ).count()
        
        overdue_tasks = Task.query.filter(
            Task.user_id == self.user.id,
            Task.status != 'done',
            Task.due_date < self.today
        ).count()
        
        if overdue_tasks > 0:
            recommendations.append({
                'type': 'warning',
                'category': 'task',
                'title': '任务逾期',
                'message': f'有{overdue_tasks}个任务已逾期，建议优先处理这些任务。',
                'priority': 'high'
            })
        
        if pending_tasks > 10:
            recommendations.append({
                'type': 'info',
                'category': 'task',
                'title': '任务堆积',
                'message': f'目前有{pending_tasks}个待办任务，建议使用四象限法优先处理重要且紧急的任务。',
                'priority': 'medium'
            })
        
        # 按优先级排序建议
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 2))
        
        return recommendations
    
    def check_all_achievements(self):
        """检查所有成就条件"""
        new_achievements = []
        
        # 检查各成就条件
        achievement_checks = {
            'first_log': self._check_first_log,
            'week_streak': self._check_week_streak,
            'steps_master': self._check_steps_master,
            'water_wizard': self._check_water_wizard,
            'sleep_champion': self._check_sleep_champion,
            'task_complete': self._check_task_complete,
            'emotion_tracker': self._check_emotion_tracker,
            'balance_master': self._check_balance_master
        }
        
        for key, check_func in achievement_checks.items():
            if self._has_achievement(key):
                continue
            
            if check_func():
                achievement = self._unlock_achievement(key)
                if achievement:
                    new_achievements.append(achievement)
        
        return new_achievements
    
    def _has_achievement(self, key):
        """检查用户是否已有某成就"""
        achievement = Achievement.query.filter_by(key=key).first()
        if not achievement:
            return False
        
        user_achievement = UserAchievement.query.filter_by(
            user_id=self.user.id,
            achievement_id=achievement.id
        ).first()
        
        return user_achievement is not None
    
    def _unlock_achievement(self, key):
        """解锁成就"""
        achievement = Achievement.query.filter_by(key=key).first()
        if not achievement:
            return None
        
        user_achievement = UserAchievement(
            user_id=self.user.id,
            achievement_id=achievement.id
        )
        
        try:
            db.session.add(user_achievement)
            db.session.commit()
            return achievement
        except Exception as e:
            db.session.rollback()
            return None
    
    def _check_first_log(self):
        """检查是否有第一条健康日志"""
        return HealthLog.query.filter_by(user_id=self.user.id).count() >= 1
    
    def _check_week_streak(self):
        """检查是否连续7天记录健康数据"""
        for i in range(6):
            d = self.today - timedelta(days=i)
            log = HealthLog.query.filter_by(
                user_id=self.user.id,
                date=d
            ).first()
            if not log:
                return False
        return True
    
    def _check_steps_master(self):
        """检查是否单日步数超过10000"""
        return HealthLog.query.filter(
            HealthLog.user_id == self.user.id,
            HealthLog.steps >= 10000
        ).count() >= 1
    
    def _check_water_wizard(self):
        """检查是否单日饮水量达到2000ml"""
        return HealthLog.query.filter(
            HealthLog.user_id == self.user.id,
            HealthLog.water >= 2000
        ).count() >= 1
    
    def _check_sleep_champion(self):
        """检查是否连续3天睡眠达到8小时"""
        for i in range(2):
            d = self.today - timedelta(days=i)
            log = HealthLog.query.filter_by(
                user_id=self.user.id,
                date=d
            ).first()
            if not log or log.sleep_hours < 8:
                return False
        return True
    
    def _check_task_complete(self):
        """检查是否完成10个任务"""
        return Task.query.filter_by(
            user_id=self.user.id,
            status='done'
        ).count() >= 10
    
    def _check_emotion_tracker(self):
        """检查是否记录30天情绪数据"""
        return Emotion.query.filter_by(user_id=self.user.id).count() >= 30
    
    def _check_balance_master(self):
        """检查是否生活平衡指数连续7天超过80分"""
        for i in range(6):
            d = self.today - timedelta(days=i)
            score = BalanceScore.query.filter_by(
                user_id=self.user.id,
                date=d
            ).first()
            if not score or score.total_score < 80:
                return False
        return True
