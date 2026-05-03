import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'balance-life-cockpit-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 健康目标默认值
    DEFAULT_STEPS_GOAL = 8000
    DEFAULT_WATER_GOAL = 2000  # 毫升
    DEFAULT_SLEEP_GOAL = 8  # 小时
    
    # 成就徽章配置
    ACHIEVEMENTS = {
        'first_log': {'name': '起步者', 'description': '记录第一条健康日志', 'icon': '🌟'},
        'week_streak': {'name': '坚持一周', 'description': '连续7天记录健康数据', 'icon': '🔥'},
        'steps_master': {'name': '步数大师', 'description': '单日步数超过10000步', 'icon': '🏃'},
        'water_wizard': {'name': '饮水达人', 'description': '单日饮水量达到2000ml', 'icon': '💧'},
        'sleep_champion': {'name': '睡眠冠军', 'description': '连续3天睡眠达到8小时', 'icon': '😴'},
        'task_complete': {'name': '任务达人', 'description': '完成10个任务', 'icon': '✅'},
        'emotion_tracker': {'name': '情绪观察者', 'description': '记录30天情绪数据', 'icon': '🌈'},
        'balance_master': {'name': '平衡大师', 'description': '生活平衡指数连续7天超过80分', 'icon': '🏆'}
    }
