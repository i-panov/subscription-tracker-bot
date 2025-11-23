"""
Обработчик callback-запросов (нажатий на кнопки)
"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from src.models.database import Database

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Основной обработчик callback-запросов"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    db = Database()
    
    try:
        # Навигация по меню
        if data == "back_to_menu":
            from src.handlers.start_handler import start_handler
            return await start_handler(update, context)
        
        elif data == "show_subscriptions":
            from src.handlers.subscription_handlers import show_subscriptions_handler
            return await show_subscriptions_handler(update, context)
        
        elif data == "add_subscription":
            from src.handlers.subscription_handlers import add_subscription_handler
            return await add_subscription_handler(update, context)
        
        elif data == "mark_workout":
            from src.handlers.subscription_handlers import mark_workout_handler
            return await mark_workout_handler(update, context)
        
        elif data == "extend_subscription":
            from src.handlers.subscription_handlers import extend_subscription_handler
            return await extend_subscription_handler(update, context)
        
        elif data == "delete_subscription":
            from src.handlers.subscription_handlers import delete_subscription_handler
            return await delete_subscription_handler(update, context)
        
        elif data == "show_history":
            from src.handlers.subscription_handlers import show_history_handler
            return await show_history_handler(update, context)
        
        # Выбор абонемента для отметки занятия
        elif data.startswith("select_subscription_"):
            from src.handlers.subscription_handlers import mark_workout_date
            return await mark_workout_date(update, context)
        
        # Выбор абонемента для продления
        elif data.startswith("extend_subscription_"):
            subscription_id = int(data.split('_')[2])
            subscription = db.get_subscription(subscription_id, user_id)
            
            if not subscription:
                await query.edit_message_text("❌ Абонемент не найден.")
                return
            
            # Запрашиваем количество дополнительных занятий
            context.user_data['extend_subscription_id'] = subscription_id
            
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="extend_subscription")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            text = f"⏰ *Продление абонемента: {subscription.name}*\n\nВведите количество дополнительных занятий:"
            
            await query.edit_message_text(
                text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
            # Отправляем новое сообщение для ввода
            await update.effective_chat.send_message("Введите количество дополнительных занятий:")
        
        # Выбор абонемента для удаления
        elif data.startswith("delete_subscription_"):
            subscription_id = int(data.split('_')[2])
            subscription = db.get_subscription(subscription_id, user_id)
            
            if not subscription:
                await query.edit_message_text("❌ Абонемент не найден.")
                return
            
            keyboard = [
                [InlineKeyboardButton("❌ Да, удалить", callback_data=f"confirm_delete_{subscription_id}")],
                [InlineKeyboardButton("🔙 Отменить", callback_data="delete_subscription")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            text = f"🗑️ *Подтверждение удаления*\n\nВы действительно хотите удалить абонемент:\n*{subscription.name}*\n\n⚠️ Это действие нельзя отменить!"
            
            await query.edit_message_text(
                text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        
        # Подтверждение удаления
        elif data.startswith("confirm_delete_"):
            subscription_id = int(data.split('_')[2])
            
            if db.delete_subscription(subscription_id, user_id):
                keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    "✅ Абонемент успешно удален!",
                    reply_markup=reply_markup
                )
            else:
                await query.edit_message_text("❌ Ошибка при удалении абонемента.")
        
        # Выбор даты занятия
        elif data.startswith("workout_date_"):
            if data == "workout_date_custom":
                from src.handlers.subscription_handlers import mark_workout_custom_date
                return await mark_workout_custom_date(update, context)
            else:
                # Сегодняшняя дата
                date_str = data.replace("workout_date_", "")
                
                # Получаем subscription_id из предыдущего контекста
                if 'selected_subscription_id' not in context.user_data:
                    await query.edit_message_text("❌ Ошибка. Выберите абонемент заново.")
                    return
                
                context.user_data['workout_date'] = date_str
                
                # Проверяем, не отмечали ли уже занятие в этот день
                if db.check_workout_exists(user_id, date_str):
                    keyboard = [
                        [InlineKeyboardButton("✅ Да, добавить", callback_data="confirm_workout")],
                        [InlineKeyboardButton("❌ Отменить", callback_data="mark_workout")]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    
                    await query.edit_message_text(
                        f"⚠️ *Внимание!*\n\nВы уже отмечали занятие {date_str}.\nДобавить еще одно занятие?",
                        reply_markup=reply_markup,
                        parse_mode='Markdown'
                    )
                    return
                else:
                    # Если занятие не отмечали, запрашиваем время
                    from src.handlers.subscription_handlers import mark_workout_time
                    return await mark_workout_time(update, context)
        
        # Подтверждение двойного занятия
        elif data == "confirm_workout":
            from src.handlers.subscription_handlers import save_workout
            return await save_workout(update, context)
        
        # Неизвестный callback
        else:
            await query.edit_message_text(
                "❌ Неизвестная команда. Возвращаю в главное меню.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")
                ]])
            )
            
    except Exception as e:
        # Обработка ошибок
        await query.edit_message_text(
            f"❌ Произошла ошибка: {e}\nВозвращаю в главное меню.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")
            ]])
        )