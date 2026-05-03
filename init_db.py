from app import create_app, db
from models import Achievement
from config import Config

def init_database():
    app = create_app()
    
    with app.app_context():
        # 创建所有表
        db.create_all()
        print('数据库表创建完成')
        
        # 初始化成就数据
        init_achievements()
        
        print('\n初始化完成！')
        print('您现在可以运行 python app.py 启动应用')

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
            print(f'添加成就: {data["name"]}')
    
    db.session.commit()
    print('成就数据初始化完成')

if __name__ == '__main__':
    init_database()
