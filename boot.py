#  _      _        _                    _
# | |__  / |  ___ | |  ___   _   _   __| |
# | '_ \ | | / __|| | / _ \ | | | | / _` |
# | | | || || (__ | || (_) || |_| || (_| |
# |_| |_||_| \___||_| \___/  \__,_| \__,_|

# ПРОСПОНСИРОВАНО ЛУЧШИМ ХОСТИНГОМ ДЛЯ СКРИПТОВ НА PYTHON/NODEJS.
# - Сервера от 30руб*
# - Быстрая скорость ботов
# - Стабильность
# t.me/h1cloudbot


# *актуально на момент 12.03.2025

import asyncio
import logging
import os
import signal
import sys
from datetime import datetime
from typing import NoReturn

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.user import router as user_router
from app.admin import admin as admin_router
from app.admin_new import admin_new as admin_new_router
from app.database.models import init_db, close_db
from app.types import BotException
import config as cfg

def setup_logging() -> None:
    os.makedirs('logs', exist_ok=True)
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    log_file = f"logs/{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logging.getLogger('aiogram').setLevel(logging.WARNING)
    logging.getLogger('aiohttp').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
    logger = logging.getLogger(__name__)
    logger.info(f"Логирование настроено. Логи сохраняются в: {log_file}")

async def create_bot() -> Bot:
    try:
        cfg.validate_config()
        bot = Bot(
            token=cfg.BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        logger = logging.getLogger(__name__)
        logger.info("Бот успешно создан")
        return bot
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при создании бота: {e}")
        raise BotException(f"Не удалось создать бота: {e}")


async def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(user_router)
    dp.include_router(admin_new_router)
    dp.include_router(admin_router)

    logger = logging.getLogger(__name__)
    logger.info("Диспетчер успешно создан")
    return dp


async def on_startup() -> None:
    logger = logging.getLogger(__name__)
    try:
        await init_db()
        logger.info("Обработчик запуска завершен успешно")
    except Exception as e:
        logger.error(f"Ошибка в обработчике запуска: {e}")
        raise


async def on_shutdown() -> None:
    logger = logging.getLogger(__name__)
    try:
        await close_db()
        logger.info("Обработчик остановки завершен успешно")
    except Exception as e:
        logger.error(f"Ошибка в обработчике остановки: {e}")


def setup_signal_handlers() -> None:
    logger = logging.getLogger(__name__)
    def signal_handler(signum, frame):
        logger.info(f"Получен сигнал {signum}. Останавливаем бота...")
        sys.exit(0)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, signal_handler)
    if hasattr(signal, 'SIGINT'):
        signal.signal(signal.SIGINT, signal_handler)


async def main() -> NoReturn:
    logger = logging.getLogger(__name__)
    try:
        logger.info("Начинаем запуск казино-бота...")
        bot = await create_bot()
        dp = await create_dispatcher()
        await on_startup()
        logger.info("Бот успешно запущен! Начинаем polling...")
        try:
            await dp.start_polling(bot)
        finally:
            await on_shutdown()
            await bot.session.close()
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки")
    except BotException as e:
        logger.error(f"Ошибка бота: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("Бот остановлен")

if __name__ == "__main__":
    setup_logging()
    setup_signal_handlers()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nПрограмма остановлена пользователем")
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        sys.exit(1)

