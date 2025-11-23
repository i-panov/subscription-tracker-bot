"""
Обработчик команды /start и главного меню
"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from src.models.database import Database

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    db = Database()
    
    # Создаем главное меню
    keyboard = [
        [InlineKeyboardButton("📋 Мои абонементы", callback_data="show_subscriptions")],
        [InlineKeyboardButton("➕ Добавить абонемент", callback_data="add_subscription")],
        [InlineKeyboardButton("🏃 Отметить занятие", callback_data="mark_workout")],
        [InlineKeyboardButton("⏰ Продлить абонемент", callback_data="extend_subscription")],
        [InlineKeyboardButton("📊 История", callback_data="show_history")],
        [InlineKeyboardButton("🗑️ Удалить абонемент", callback_data="delete_subscription")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = f"""
🎯 *Трекер Абонементов*

Добро пожаловать, {user.first_name}!

Я помогу вам отслеживать ваши абонементы и занятия.

Выберите действие из меню ниже:
    """
    
    if update.callback_query:
        # Если это callback-запрос, обновляем сообщение
        await update.callback_query.edit_message_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    else:
        # Если это команда, отправляем новое сообщение
        await update.message.reply_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )