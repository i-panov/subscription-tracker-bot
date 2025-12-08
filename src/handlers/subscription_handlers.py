"""Обработчики для работы с абонементами"""
import logging
from datetime import datetime, date
from enum import IntEnum

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

# Настройка логирования
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
class ConversationState(IntEnum):
    ADD_NAME = 1
    ADD_CLASSES = 2
    ADD_DATE = 3
    ADD_DURATION = 4
    EXTEND_SUBSCRIPTION_ID = 5
    EXTEND_CLASSES = 6
    MARK_WORKOUT_DATE = 7
    MARK_WORKOUT_TIME = 8


async def show_subscriptions_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список абонементов пользователя"""
    user_id = update.effective_user.id
    db = context.bot_data['db']

    subscriptions = db.get_user_subscriptions(user_id)

    if not subscriptions:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "📋 *Мои абонементы*\n\nУ вас пока нет абонементов.\nДобавьте первый абонемент!"

        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        return

    # Формируем список абонементов
    text = "📋 *Мои абонементы*\n\n"

    for sub in subscriptions:
        status = "❌ Истек" if sub.is_expired() else "✅ Активен"
        duration_info = f" ({sub.duration_days} дней)" if sub.duration_days else ""

        text += f"*{sub.name}*\n"
        text += f"├ Занятия: {sub.used_classes}/{sub.total_classes} ({sub.remaining_classes()} осталось)\n"
        text += f"├ Дата старта: {sub.start_date}{duration_info}\n"
        text += f"└ Статус: {status}\n\n"

    keyboard = [[InlineKeyboardButton("🔙 Назад в меню", callback_data="back_to_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.callback_query.edit_message_text(
        text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def add_subscription_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начать процесс добавления абонемента"""
    logger.info("=== add_subscription_handler вызван ===")

    text = "➕ *Добавление абонемента*\n\nВведите название абонемента:"

    if update.callback_query:
        logger.info("Обработка через callback_query")
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode='Markdown')
    else:
        logger.info("Обработка через команду")
        await update.message.reply_text(text, parse_mode='Markdown')

    logger.info(f"Возвращаю состояние ADD_NAME={ConversationState.ADD_NAME}")
    return ConversationState.ADD_NAME


async def add_subscription_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получить название абонемента"""
    logger.info(f"add_subscription_name вызвана, текст: {update.message.text}")

    name = update.message.text.strip()
    if not name:
        await update.message.reply_text("❌ Название не может быть пустым. Попробуйте снова:")
        return ConversationState.ADD_NAME

    context.user_data['new_subscription_name'] = name
    logger.info(f"Название сохранено: {name}, возвращаю состояние ADD_CLASSES={ConversationState.ADD_CLASSES}")

    await update.message.reply_text("✅ Название сохранено!\n\nТеперь введите количество занятий:")
    return ConversationState.ADD_CLASSES


async def add_subscription_classes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получить количество занятий"""
    logger.info(f"add_subscription_classes вызвана, текст: {update.message.text}")

    try:
        classes = int(update.message.text.strip())
        if classes <= 0:
            raise ValueError

        context.user_data['new_subscription_classes'] = classes
        logger.info(f"Количество занятий сохранено: {classes}")

        await update.message.reply_text(
            f"✅ Количество занятий: {classes}\n\n"
            f"Теперь введите дату старта (формат: ГГГГ-ММ-ДД, например: 2024-01-15):"
        )
        return ConversationState.ADD_DATE

    except ValueError:
        await update.message.reply_text("❌ Неверный формат. Введите положительное число:")
        return ConversationState.ADD_CLASSES


async def add_subscription_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получить дату старта"""
    logger.info(f"add_subscription_date вызвана, текст: {update.message.text}")

    date_str = update.message.text.strip()

    try:
        # Проверяем формат даты
        datetime.strptime(date_str, "%Y-%m-%d")
        context.user_data['new_subscription_date'] = date_str
        logger.info(f"Дата старта сохранена: {date_str}")

        await update.message.reply_text(
            f"✅ Дата старта: {date_str}\n\n"
            f"Хотите указать срок действия? (в днях)\n"
            f"Отправьте число или нажмите /skip чтобы пропустить:"
        )
        return ConversationState.ADD_DURATION

    except ValueError:
        await update.message.reply_text(
            "❌ Неверный формат даты. Используйте формат ГГГГ-ММ-ДД (например: 2024-01-15):"
        )
        return ConversationState.ADD_DATE


async def add_subscription_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получить срок действия абонемента"""
    logger.info(f"add_subscription_duration вызвана, текст: {update.message.text}")

    duration_text = update.message.text.strip()

    if duration_text.lower() == '/skip':
        duration_days = None
        logger.info("Срок действия пропущен")
    else:
        try:
            duration_days = int(duration_text)
            if duration_days <= 0:
                raise ValueError
            logger.info(f"Срок действия сохранён: {duration_days} дней")
        except ValueError:
            await update.message.reply_text("❌ Неверный формат. Введите положительное число или /skip:")
            return ConversationState.ADD_DURATION

    # Сохраняем абонемент в базу данных
    user_id = update.effective_user.id
    db = context.bot_data['db']

    try:
        subscription_id = db.add_subscription(
            user_id=user_id,
            name=context.user_data['new_subscription_name'],
            total_classes=context.user_data['new_subscription_classes'],
            start_date=context.user_data['new_subscription_date'],
            duration_days=duration_days
        )

        # Сохраняем данные для сообщения
        sub_name = context.user_data['new_subscription_name']
        sub_classes = context.user_data['new_subscription_classes']
        sub_date = context.user_data['new_subscription_date']

        # Очищаем данные
        context.user_data.clear()

        logger.info(f"Абонемент успешно добавлен: ID={subscription_id}")

        # Показываем подтверждение
        keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        duration_info = f" ({duration_days} дней)" if duration_days else ""

        text = f"✅ *Абонемент добавлен!*\n\n"
        text += f"├ Название: {sub_name}\n"
        text += f"├ Занятия: {sub_classes}\n"
        text += f"├ Дата старта: {sub_date}\n"
        text += f"└ Срок действия: {duration_info if duration_days else 'без ограничений'}\n\n"
        text += f"🆔 ID абонемента: {subscription_id}"

        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        return ConversationHandler.END

    except Exception as e:
        logger.error(f"Ошибка при сохранении абонемента: {e}")
        await update.message.reply_text(f"❌ Ошибка при сохранении абонемента: {e}")
        context.user_data.clear()
        return ConversationHandler.END


async def mark_workout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начать процесс отметки занятия"""
    logger.info("=== mark_workout_handler вызван ===")

    user_id = update.effective_user.id
    db = context.bot_data['db']

    # Получаем активные абонементы
    subscriptions = db.get_user_subscriptions(user_id)
    active_subscriptions = [s for s in subscriptions if not s.is_expired() and s.remaining_classes() > 0]

    if not active_subscriptions:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "🏃 *Отметка занятия*\n\nУ вас нет активных абонементов с оставшимися занятиями."

        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        return ConversationHandler.END

    # Создаем кнопки для выбора абонемента
    keyboard = []
    for sub in active_subscriptions:
        button_text = f"{sub.name} ({sub.remaining_classes()} осталось)"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"select_subscription_{sub.id}")])

    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = "🏃 *Отметка занятия*\n\nВыберите абонемент для отметки занятия:"

    await update.callback_query.edit_message_text(
        text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def mark_workout_custom_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода даты занятия"""
    logger.info(f"mark_workout_date_input вызвана, текст: {update.message.text}")

    date_str = update.message.text.strip()

    try:
        workout_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        # Проверка что дата не в будущем
        if workout_date > date.today():
            await update.message.reply_text("❌ Нельзя отметить будущее занятие! Введите корректную дату:")
            return ConversationState.MARK_WORKOUT_DATE

        workout_date_str = workout_date.strftime("%Y-%m-%d")
        context.user_data['workout_date'] = workout_date_str
        logger.info(f"Дата занятия сохранена: {workout_date_str}")

        # Проверяем, не отмечали ли уже занятие в этот день
        user_id = update.effective_user.id
        db = context.bot_data['db']

        if db.check_workout_exists(user_id, workout_date_str):
            keyboard = [
                [InlineKeyboardButton("✅ Да, добавить", callback_data="confirm_workout")],
                [InlineKeyboardButton("❌ Отменить", callback_data="mark_workout")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                f"⚠️ *Внимание!*\n\n"
                f"Вы уже отмечали занятие {workout_date_str}.\n"
                f"Добавить еще одно занятие?",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return ConversationState.MARK_WORKOUT_TIME
        else:
            # Если занятие не отмечали, запрашиваем время
            await update.message.reply_text(
                "⏰ *Время занятия (опционально)*\n\n"
                "Введите время занятия (формат ЧЧ:ММ) или нажмите /skip:",
                parse_mode='Markdown'
            )
            return ConversationState.MARK_WORKOUT_TIME

    except ValueError:
        await update.message.reply_text(
            "❌ Неверный формат даты. Используйте формат ГГГГ-ММ-ДД:"
        )
        return ConversationState.MARK_WORKOUT_DATE


async def mark_workout_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода времени занятия"""
    logger.info(f"mark_workout_time_input вызвана, текст: {update.message.text}")

    time_str = update.message.text.strip()

    if time_str.lower() == '/skip':
        workout_time = None
        logger.info("Время занятия пропущено")
    else:
        try:
            # Проверяем формат времени
            datetime.strptime(time_str, "%H:%M")
            workout_time = time_str
            logger.info(f"Время занятия сохранено: {workout_time}")
        except ValueError:
            await update.message.reply_text(
                "❌ Неверный формат времени. Используйте формат ЧЧ:ММ или /skip:"
            )
            return ConversationState.MARK_WORKOUT_TIME

    context.user_data['workout_time'] = workout_time
    return await save_workout(update, context)


async def save_workout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Сохранение занятия в базу данных"""
    logger.info("=== save_workout вызвана ===")

    user_id = update.effective_user.id
    db = context.bot_data['db']

    try:
        # Сохраняем данные в переменные перед очисткой
        subscription_id = context.user_data.get('selected_subscription_id')
        workout_date = context.user_data.get('workout_date')
        workout_time = context.user_data.get('workout_time')

        if not subscription_id or not workout_date:
            logger.error(f"Не хватает данных: subscription_id={subscription_id}, workout_date={workout_date}")
            await update.effective_chat.send_message(
                "❌ Ошибка: не хватает данных. Попробуйте заново."
            )
            context.user_data.clear()
            return ConversationHandler.END

        logger.info(f"Добавляю занятие: subscription_id={subscription_id}, date={workout_date}, time={workout_time}")

        # Добавляем занятие
        workout_id = db.add_workout(
            subscription_id=subscription_id,
            user_id=user_id,
            workout_date=workout_date,
            workout_time=workout_time
        )

        # Получаем обновленную информацию об абонементе
        subscription = db.get_subscription(subscription_id, user_id)

        # Очищаем данные
        context.user_data.clear()

        # Формируем сообщение о результате
        time_info = f" в {workout_time}" if workout_time else ""
        remaining = subscription.remaining_classes()

        text = f"✅ *Занятие отмечено!*\n\n"
        text += f"├ Абонемент: {subscription.name}\n"
        text += f"├ Дата: {workout_date}{time_info}\n"
        text += f"├ Занятий осталось: {remaining}\n"

        if remaining == 1:
            text += f"└ ⚠️ Внимание! Осталось одно занятие. Не забудьте продлить абонемент!\n"
        elif remaining == 0:
            text += f"└ ❌ Занятия закончились. Необходимо продлить абонемент.\n"
        else:
            text += f"└ Продолжайте тренироваться! 💪\n"

        keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        logger.info(f"Занятие успешно добавлено: ID={workout_id}")

        # Определяем откуда пришёл запрос
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

        return ConversationHandler.END

    except Exception as e:
        logger.error(f"Ошибка при сохранении занятия: {e}", exc_info=True)
        await update.effective_chat.send_message(f"❌ Ошибка при сохранении занятия: {e}")
        context.user_data.clear()
        return ConversationHandler.END


async def extend_subscription_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начать процесс продления абонемента"""
    user_id = update.effective_user.id
    db = context.bot_data['db']

    subscriptions = db.get_user_subscriptions(user_id)

    if not subscriptions:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "⏰ *Продление абонемента*\n\nУ вас нет абонементов для продления."

        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        return

    keyboard = []
    for sub in subscriptions:
        status = " (истек)" if sub.is_expired() else ""
        button_text = f"{sub.name}{status}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"extend_subscription_{sub.id}")])

    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = "⏰ *Продление абонемента*\n\nВыберите абонемент для продления:"

    await update.callback_query.edit_message_text(
        text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def delete_subscription_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начать процесс удаления абонемента"""
    user_id = update.effective_user.id
    db = context.bot_data['db']

    subscriptions = db.get_user_subscriptions(user_id)

    if not subscriptions:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "🗑️ *Удаление абонемента*\n\nУ вас нет абонементов для удаления."

        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        return

    keyboard = []
    for sub in subscriptions:
        button_text = f"❌ {sub.name}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"delete_subscription_{sub.id}")])

    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = "🗑️ *Удаление абонемента*\n\n⚠️ Внимание! Это действие нельзя отменить.\n\nВыберите абонемент для удаления:"

    await update.callback_query.edit_message_text(
        text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def show_history_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать историю занятий и покупок"""
    user_id = update.effective_user.id
    db = context.bot_data['db']

    history = db.get_user_history(user_id)

    if not history:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "📊 *История*\n\nУ вас пока нет записей в истории."

        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        return

    text = "📊 *История занятий и покупок*\n\n"

    for i, record in enumerate(history[:20]):
        if record['type'] == 'workout':
            time_info = f" {record['time']}" if record['time'] else ""
            text += f"🏃 *{record['date']}*{time_info}\n"
            text += f"   Занятие: {record['subscription_name']}\n\n"
        else:
            duration_info = f" ({record['duration_days']} дней)" if record['duration_days'] else ""
            text += f"💳 *{record['date']}*\n"
            text += f"   Покупка: {record['subscription_name']} - {record['classes_count']} занятий{duration_info}\n\n"

    if len(history) > 20:
        text += f"\n... и еще {len(history) - 20} записей"

    keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.callback_query.edit_message_text(
        text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def cancel_add_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отменить добавление абонемента"""
    context.user_data.clear()

    keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_to_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "❌ Добавление абонемента отменено.",
        reply_markup=reply_markup
    )
    return ConversationHandler.END
