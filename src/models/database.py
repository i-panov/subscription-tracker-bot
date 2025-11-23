"""
Модели данных для трекера абонементов
"""
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from src.config import Config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

class Database:
    """Класс для работы с базой данных"""
    
    def __init__(self):
        self.db_path = Config.DATABASE_PATH
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Таблица абонементов
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS subscriptions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        name TEXT NOT NULL,
                        total_classes INTEGER NOT NULL,
                        used_classes INTEGER DEFAULT 0,
                        start_date TEXT NOT NULL,
                        duration_days INTEGER,
                        created_at TEXT NOT NULL
                    )
                ''')
                
                # Таблица занятий
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS workouts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        subscription_id INTEGER NOT NULL,
                        user_id INTEGER NOT NULL,
                        workout_date TEXT NOT NULL,
                        workout_time TEXT,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (subscription_id) REFERENCES subscriptions (id)
                    )
                ''')
                
                # Индексы для быстрого поиска
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_subscriptions_user 
                    ON subscriptions (user_id)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_workouts_user_date 
                    ON workouts (user_id, workout_date)
                ''')
                
                conn.commit()
                logger.info("База данных инициализирована успешно")
                
        except Exception as e:
            logger.error(f"Ошибка инициализации базы данных: {e}")
            raise
    
    def add_subscription(self, user_id: int, name: str, total_classes: int, 
                        start_date: str, duration_days: Optional[int] = None) -> int:
        """Добавление нового абонемента"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO subscriptions 
                    (user_id, name, total_classes, start_date, duration_days, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, name, total_classes, start_date, duration_days, 
                      datetime.now().isoformat()))
                
                subscription_id = cursor.lastrowid
                conn.commit()
                logger.info(f"Абонемент добавлен: ID {subscription_id}")
                return subscription_id
                
        except Exception as e:
            logger.error(f"Ошибка добавления абонемента: {e}")
            raise
    
    def get_user_subscriptions(self, user_id: int) -> List[Subscription]:
        """Получение всех абонементов пользователя"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, user_id, name, total_classes, used_classes, 
                           start_date, duration_days, created_at
                    FROM subscriptions 
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                ''', (user_id,))
                
                subscriptions = []
                for row in cursor.fetchall():
                    subscription = Subscription(*row)
                    subscriptions.append(subscription)
                
                return subscriptions
                
        except Exception as e:
            logger.error(f"Ошибка получения абонементов: {e}")
            return []
    
    def get_subscription(self, subscription_id: int, user_id: int) -> Optional[Subscription]:
        """Получение конкретного абонемента"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, user_id, name, total_classes, used_classes, 
                           start_date, duration_days, created_at
                    FROM subscriptions 
                    WHERE id = ? AND user_id = ?
                ''', (subscription_id, user_id))
                
                row = cursor.fetchone()
                if row:
                    return Subscription(*row)
                return None
                
        except Exception as e:
            logger.error(f"Ошибка получения абонемента: {e}")
            return None
    
    def update_subscription_usage(self, subscription_id: int, user_id: int) -> bool:
        """Обновление количества использованных занятий"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE subscriptions 
                    SET used_classes = used_classes + 1
                    WHERE id = ? AND user_id = ?
                ''', (subscription_id, user_id))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Ошибка обновления абонемента: {e}")
            return False
    
    def add_workout(self, subscription_id: int, user_id: int, 
                   workout_date: str, workout_time: Optional[str] = None) -> int:
        """Добавление записи о занятии"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO workouts 
                    (subscription_id, user_id, workout_date, workout_time, created_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (subscription_id, user_id, workout_date, workout_time, 
                      datetime.now().isoformat()))
                
                workout_id = cursor.lastrowid
                conn.commit()
                
                # Обновляем счетчик использованных занятий
                self.update_subscription_usage(subscription_id, user_id)
                
                logger.info(f"Занятие добавлено: ID {workout_id}")
                return workout_id
                
        except Exception as e:
            logger.error(f"Ошибка добавления занятия: {e}")
            raise
    
    def check_workout_exists(self, user_id: int, workout_date: str) -> bool:
        """Проверка существования занятия в определенную дату"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT COUNT(*) FROM workouts 
                    WHERE user_id = ? AND workout_date = ?
                ''', (user_id, workout_date))
                
                count = cursor.fetchone()[0]
                return count > 0
                
        except Exception as e:
            logger.error(f"Ошибка проверки занятия: {e}")
            return False
    
    def delete_subscription(self, subscription_id: int, user_id: int) -> bool:
        """Удаление абонемента"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Удаляем связанные занятия
                cursor.execute('''
                    DELETE FROM workouts 
                    WHERE subscription_id = ?
                ''', (subscription_id,))
                
                # Удаляем абонемент
                cursor.execute('''
                    DELETE FROM subscriptions 
                    WHERE id = ? AND user_id = ?
                ''', (subscription_id, user_id))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Ошибка удаления абонемента: {e}")
            return False
    
    def get_user_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Получение истории пользователя (занятия и покупки)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # История занятий
                cursor.execute('''
                    SELECT 'workout' as type, w.workout_date as date, 
                           w.workout_time as time, s.name as subscription_name,
                           NULL as classes_count, NULL as duration_days,
                           w.created_at
                    FROM workouts w
                    JOIN subscriptions s ON w.subscription_id = s.id
                    WHERE w.user_id = ?
                    ORDER BY w.workout_date DESC, w.workout_time DESC
                ''', (user_id,))
                
                workouts = []
                for row in cursor.fetchall():
                    workouts.append({
                        'type': row[0],
                        'date': row[1],
                        'time': row[2],
                        'subscription_name': row[3],
                        'classes_count': row[4],
                        'duration_days': row[5],
                        'created_at': row[6]
                    })
                
                # История покупок абонементов
                cursor.execute('''
                    SELECT 'purchase' as type, s.start_date as date,
                           NULL as time, s.name as subscription_name,
                           s.total_classes as classes_count, s.duration_days,
                           s.created_at
                    FROM subscriptions s
                    WHERE s.user_id = ?
                    ORDER BY s.created_at DESC
                ''', (user_id,))
                
                purchases = []
                for row in cursor.fetchall():
                    purchases.append({
                        'type': row[0],
                        'date': row[1],
                        'time': row[2],
                        'subscription_name': row[3],
                        'classes_count': row[4],
                        'duration_days': row[5],
                        'created_at': row[6]
                    })
                
                # Объединяем и сортируем по дате
                all_history = workouts + purchases
                all_history.sort(key=lambda x: x['date'], reverse=True)
                
                return all_history
                
        except Exception as e:
            logger.error(f"Ошибка получения истории: {e}")
            return []