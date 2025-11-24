"""
Модели данных для трекера абонементов
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
# from src.config import Config  # not needed after edit

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Original dataclass definitions remain unchanged
@dataclass
class Subscription:
    """Модель абонемента"""
    id: Optional[int] = None
    user_id: int = 0
    name: str = ""
    total_classes: int = 0
    used_classes: int = 0
    start_date: str = ""
    duration_days: Optional[int] = None
    created_at: str = ""
    
    def remaining_classes(self) -> int:
        """Оставшееся количество занятий"""
        return self.total_classes - self.used_classes
    
    def is_expired(self) -> bool:
        """Проверка истечения абонемента"""
        if not self.duration_days:
            return False
        
        start_date = datetime.strptime(self.start_date, "%Y-%m-%d")
        expiry_date = start_date + timedelta(days=self.duration_days)
        return datetime.now() > expiry_date
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'total_classes': self.total_classes,
            'used_classes': self.used_classes,
            'start_date': self.start_date,
            'duration_days': self.duration_days,
            'remaining_classes': self.remaining_classes(),
            'is_expired': self.is_expired(),
            'created_at': self.created_at
        }

@dataclass
class Workout:
    """Модель занятия"""
    id: Optional[int] = None
    subscription_id: int = 0
    user_id: int = 0
    workout_date: str = ""
    workout_time: Optional[str] = None
    created_at: str = ""

# New imports for SQLAlchemy
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from src.models.database_engine import get_db_session, init_database
from src.models.sqlalchemy_models import Subscription, Workout

class Database:
    """Класс для работы с базой данных через SQLAlchemy"""
    
    def __init__(self):
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных"""
        try:
            init_database()
            logger.info("База данных инициализирована успешно")
        except Exception as e:
            logger.error(f"Ошибка инициализации базы данных: {e}")
            raise
    
    def add_subscription(self, user_id: int, name: str, total_classes: int, 
                        start_date: str, duration_days: Optional[int] = None) -> int:
        """Добавление нового абонемента"""
        try:
            with get_db_session() as db:
                start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
                subscription = Subscription(
                    user_id=user_id,
                    name=name,
                    total_classes=total_classes,
                    used_classes=0,
                    start_date=start_date_obj,
                    duration_days=duration_days,
                    created_at=datetime.utcnow()
                )
                db.add(subscription)
                db.refresh(subscription)
                logger.info(f"Абонемент добавлен: ID {subscription.id}")
                return subscription.id
        except Exception as e:
            logger.error(f"Ошибка добавления абонемента: {e}")
            raise
    
    def get_user_subscriptions(self, user_id: int) -> List[Subscription]:
        """Получение всех абонементов пользователя"""
        try:
            with get_db_session() as db:
                subscriptions = db.query(Subscription)\
                    .filter(Subscription.user_id == user_id)\
                    .order_by(desc(Subscription.created_at))\
                    .all()
                return subscriptions
        except Exception as e:
            logger.error(f"Ошибка получения абонементов: {e}")
            return []
    
    def get_subscription(self, subscription_id: int, user_id: int) -> Optional[Subscription]:
        """Получение конкретного абонемента"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription)\
                    .filter(and_(
                        Subscription.id == subscription_id,
                        Subscription.user_id == user_id
                    ))\
                    .first()
                return subscription
        except Exception as e:
            logger.error(f"Ошибка получения абонемента: {e}")
            return None
    
    def update_subscription_usage(self, subscription_id: int, user_id: int) -> bool:
        """Обновление количества использованных занятий"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription)\
                    .filter(and_(
                        Subscription.id == subscription_id,
                        Subscription.user_id == user_id
                    ))\
                    .first()
                if subscription:
                    subscription.used_classes += 1
                    return True
                return False
        except Exception as e:
            logger.error(f"Ошибка обновления абонемента: {e}")
            return False
    
    def add_workout(self, subscription_id: int, user_id: int, 
                   workout_date: str, workout_time: Optional[str] = None) -> int:
        """Добавление записи о занятии"""
        try:
            with get_db_session() as db:
                workout_date_obj = datetime.strptime(workout_date, "%Y-%m-%d").date()
                workout = Workout(
                    subscription_id=subscription_id,
                    user_id=user_id,
                    workout_date=workout_date_obj,
                    workout_time=workout_time,
                    created_at=datetime.utcnow()
                )
                db.add(workout)
                subscription = db.query(Subscription)\
                    .filter(and_(
                        Subscription.id == subscription_id,
                        Subscription.user_id == user_id
                    ))\
                    .first()
                if subscription:
                    subscription.used_classes += 1
                db.refresh(workout)
                logger.info(f"Занятие добавлено: ID {workout.id}")
                return workout.id
        except Exception as e:
            logger.error(f"Ошибка добавления занятия: {e}")
            raise
    
    def check_workout_exists(self, user_id: int, workout_date: str) -> bool:
        """Проверка существования занятия в определенную дату"""
        try:
            with get_db_session() as db:
                workout_date_obj = datetime.strptime(workout_date, "%Y-%m-%d").date()
                count = db.query(Workout)\
                    .filter(and_(
                        Workout.user_id == user_id,
                        Workout.workout_date == workout_date_obj
                    ))\
                    .count()
                return count > 0
        except Exception as e:
            logger.error(f"Ошибка проверки занятия: {e}")
            return False
    
    def delete_subscription(self, subscription_id: int, user_id: int) -> bool:
        """Удаление абонемента"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription)\
                    .filter(and_(
                        Subscription.id == subscription_id,
                        Subscription.user_id == user_id
                    ))\
                    .first()
                if subscription:
                    db.delete(subscription)
                    return True
                return False
        except Exception as e:
            logger.error(f"Ошибка удаления абонемента: {e}")
            return False
    
    def get_user_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Получение истории пользователя (занятия и покупки)"""
        try:
            with get_db_session() as db:
                workouts_query = db.query(Workout, Subscription)\
                    .join(Subscription, Workout.subscription_id == Subscription.id)\
                    .filter(Workout.user_id == user_id)\
                    .order_by(desc(Workout.workout_date), desc(Workout.workout_time))\
                    .all()
                workouts = []
                for workout, subscription in workouts_query:
                    workouts.append({
                        'type': 'workout',
                        'date': workout.workout_date.isoformat(),
                        'time': workout.workout_time,
                        'subscription_name': subscription.name,
                        'classes_count': None,
                        'duration_days': subscription.duration_days,
                        'created_at': workout.created_at.isoformat() if workout.created_at else None
                    })
                subscriptions_query = db.query(Subscription)\
                    .filter(Subscription.user_id == user_id)\
                    .order_by(desc(Subscription.created_at))\
                    .all()
                purchases = []
                for subscription in subscriptions_query:
                    purchases.append({
                        'type': 'purchase',
                        'date': subscription.start_date.isoformat(),
                        'time': None,
                        'subscription_name': subscription.name,
                        'classes_count': subscription.total_classes,
                        'duration_days': subscription.duration_days,
                        'created_at': subscription.created_at.isoformat() if subscription.created_at else None
                    })
                all_history = workouts + purchases
                all_history.sort(key=lambda x: x['date'], reverse=True)
                return all_history
        except Exception as e:
            logger.error(f"Ошибка получения истории: {e}")
            return []