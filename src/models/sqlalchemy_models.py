"""
SQLAlchemy модели для трекера абонементов
"""
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, Boolean, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from typing import Optional

Base = declarative_base()

class Subscription(Base):
    """Модель абонемента в SQLAlchemy"""
    __tablename__ = 'subscriptions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    total_classes = Column(Integer, nullable=False)
    used_classes = Column(Integer, default=0, nullable=False)
    start_date = Column(Date, nullable=False)
    duration_days = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Связи
    workouts = relationship("Workout", back_populates="subscription", cascade="all, delete-orphan")
    
    def remaining_classes(self) -> int:
        """Оставшееся количество занятий"""
        return self.total_classes - self.used_classes
    
    def is_expired(self) -> bool:
        """Проверка истечения абонемента"""
        if not self.duration_days:
            return False
        
        expiry_date = self.start_date + timedelta(days=self.duration_days)
        return datetime.now().date() > expiry_date
    
    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'total_classes': self.total_classes,
            'used_classes': self.used_classes,
            'start_date': self.start_date.isoformat(),
            'duration_days': self.duration_days,
            'remaining_classes': self.remaining_classes(),
            'is_expired': self.is_expired(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Workout(Base):
    """Модель занятия в SQLAlchemy"""
    __tablename__ = 'workouts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    subscription_id = Column(Integer, ForeignKey('subscriptions.id'), nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    workout_date = Column(Date, nullable=False)
    workout_time = Column(String(5), nullable=True)  # Формат HH:MM
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Связи
    subscription = relationship("Subscription", back_populates="workouts")
    
    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'user_id': self.user_id,
            'workout_date': self.workout_date.isoformat(),
            'workout_time': self.workout_time,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }