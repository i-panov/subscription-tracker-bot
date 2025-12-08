"""
Модели данных для трекера абонементов
"""
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

# Настройка логирования
logger = logging.getLogger(__name__)

# Импорты для SQLAlchemy
from sqlalchemy import and_, desc
from src.models.database_engine import get_db_session, init_database
from src.models.sqlalchemy_models import Subscription, Workout

class Database:
    """Класс для работы с базой данных через SQLAlchemy"""

    def __init__(self):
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
                db.flush()  # Чтобы получить ID до коммита
                subscription_id = subscription.id
                logger.info(f"Абонемент добавлен: ID {subscription_id}, пользователь {user_id}")
                return subscription_id
        except Exception as e:
            logger.error(f"Ошибка добавления абонемента: {e}")
            raise

    def get_user_subscriptions(self, user_id: int) -> List[Subscription]:
        """Получение всех абонементов пользователя"""
        try:
            with get_db_session() as db:
                subscriptions = db.query(Subscription) \
                    .filter(Subscription.user_id == user_id) \
                    .order_by(desc(Subscription.created_at)) \
                    .all()
                return subscriptions
        except Exception as e:
            logger.error(f"Ошибка получения абонементов: {e}")
            return []

    def get_subscription(self, subscription_id: int, user_id: int) -> Optional[Subscription]:
        """Получение конкретного абонемента"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription) \
                    .filter(and_(
                    Subscription.id == subscription_id,
                    Subscription.user_id == user_id
                )) \
                    .first()
                return subscription
        except Exception as e:
            logger.error(f"Ошибка получения абонемента: {e}")
            return None

    def update_subscription_usage(self, subscription_id: int, user_id: int) -> bool:
        """Обновление количества использованных занятий"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription) \
                    .filter(and_(
                    Subscription.id == subscription_id,
                    Subscription.user_id == user_id
                )) \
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
                db.flush()

                # Обновляем счётчик использованных занятий
                subscription = db.query(Subscription) \
                    .filter(and_(
                    Subscription.id == subscription_id,
                    Subscription.user_id == user_id
                )) \
                    .first()
                if subscription:
                    subscription.used_classes += 1

                workout_id = workout.id
                logger.info(f"Занятие добавлено: ID {workout_id}, пользователь {user_id}")
                return workout_id
        except Exception as e:
            logger.error(f"Ошибка добавления занятия: {e}")
            raise

    def check_workout_exists(self, user_id: int, workout_date: str) -> bool:
        """Проверка существования занятия в определенную дату"""
        try:
            with get_db_session() as db:
                workout_date_obj = datetime.strptime(workout_date, "%Y-%m-%d").date()
                count = db.query(Workout) \
                    .filter(and_(
                    Workout.user_id == user_id,
                    Workout.workout_date == workout_date_obj
                )) \
                    .count()
                return count > 0
        except Exception as e:
            logger.error(f"Ошибка проверки занятия: {e}")
            return False

    def delete_subscription(self, subscription_id: int, user_id: int) -> bool:
        """Удаление абонемента"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription) \
                    .filter(and_(
                    Subscription.id == subscription_id,
                    Subscription.user_id == user_id
                )) \
                    .first()
                if subscription:
                    db.delete(subscription)
                    logger.info(f"Абонемент удалён: ID {subscription_id}")
                    return True
                return False
        except Exception as e:
            logger.error(f"Ошибка удаления абонемента: {e}")
            return False

    def extend_subscription(self, subscription_id: int, user_id: int, additional_classes: int) -> bool:
        """Продление абонемента (добавление занятий)"""
        try:
            with get_db_session() as db:
                subscription = db.query(Subscription) \
                    .filter(and_(
                    Subscription.id == subscription_id,
                    Subscription.user_id == user_id
                )) \
                    .first()
                if subscription:
                    subscription.total_classes += additional_classes
                    logger.info(f"Абонемент продлён: ID {subscription_id}, добавлено {additional_classes} занятий")
                    return True
                return False
        except Exception as e:
            logger.error(f"Ошибка продления абонемента: {e}")
            return False

    def get_user_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Получение истории пользователя (занятия и покупки)"""
        try:
            with get_db_session() as db:
                # Получаем занятия
                workouts_query = db.query(Workout, Subscription) \
                    .join(Subscription, Workout.subscription_id == Subscription.id) \
                    .filter(Workout.user_id == user_id) \
                    .order_by(desc(Workout.workout_date), desc(Workout.workout_time)) \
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

                # Получаем покупки абонементов
                subscriptions_query = db.query(Subscription) \
                    .filter(Subscription.user_id == user_id) \
                    .order_by(desc(Subscription.created_at)) \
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

                # Объединяем и сортируем по дате
                all_history = workouts + purchases
                all_history.sort(key=lambda x: x['date'], reverse=True)

                return all_history
        except Exception as e:
            logger.error(f"Ошибка получения истории: {e}")
            return []
