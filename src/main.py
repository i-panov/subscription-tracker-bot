"""
Основной файл для запуска трекера абонементов
"""
import logging
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler, filters
from src.config import Config
from src.models.database import Database

# Импорт обработчиков
from src.handlers.start_handler import start_handler
from src.handlers.subscription_handlers import (
    add_subscription_handler,
    add_subscription_name,
    add_subscription_classes,
    add_subscription_date,
    add_subscription_duration,
    cancel_add_subscription,
    mark_workout_handler,
    mark_workout_date_input,
    mark_workout_time_input,
    show_subscriptions_handler,
    extend_subscription_handler,
    delete_subscription_handler,
    show_history_handler,
    # Импортируем константы состояний
    ADD_NAME, ADD_CLASSES, ADD_DATE, ADD_DURATION,
    MARK_WORKOUT_DATE, MARK_WORKOUT_TIME
)
from src.handlers.callback_handlers import callback_handler

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Основная функция запуска бота"""
    try:
        # Проверка конфигурации
        Config.validate()
        logger.info("Конфигурация проверена успешно")

        # Инициализация базы данных ОДИН РАЗ при старте
        db = Database()
        logger.info("База данных инициализирована")

        # Создание приложения бота
        application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()

        # ConversationHandler для добавления абонемента
        add_subscription_conv = ConversationHandler(
            entry_points=[
                CommandHandler("add", add_subscription_handler),
                CallbackQueryHandler(add_subscription_handler, pattern="^add_subscription$")
            ],
            states={
                ADD_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_subscription_name)],
                ADD_CLASSES: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_subscription_classes)],
                ADD_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_subscription_date)],
                ADD_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_subscription_duration)]
            },
            fallbacks=[CommandHandler("cancel", cancel_add_subscription)]
        )

        # ConversationHandler для отметки занятия
        mark_workout_conv = ConversationHandler(
            entry_points=[
                CommandHandler("workout", mark_workout_handler),
                CallbackQueryHandler(mark_workout_handler, pattern="^mark_workout$")
            ],
            states={
                MARK_WORKOUT_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, mark_workout_date_input)],
                MARK_WORKOUT_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, mark_workout_time_input)]
            },
            fallbacks=[CommandHandler("cancel", start_handler)]
        )

        # Регистрация обработчиков (порядок важен!)
        # Сначала ConversationHandler'ы - они должны перехватывать сообщения первыми
        application.add_handler(add_subscription_conv)
        application.add_handler(mark_workout_conv)

        # Потом команды
        application.add_handler(CommandHandler("start", start_handler))
        application.add_handler(CommandHandler("subscriptions", show_subscriptions_handler))
        application.add_handler(CommandHandler("extend", extend_subscription_handler))
        application.add_handler(CommandHandler("history", show_history_handler))
        application.add_handler(CommandHandler("delete", delete_subscription_handler))

        # В самом конце общий callback handler
        application.add_handler(CallbackQueryHandler(callback_handler))

        logger.info("Обработчики команд зарегистрированы")
        logger.info("Запуск бота...")

        # Запуск бота
        application.run_polling(allowed_updates=["message", "callback_query"])

    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")
        raise

if __name__ == "__main__":
    main()
