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

import logging
from typing import Optional
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Filter
import config as cfg
from ru.h1guro.cryptopay import get_balance
from app.database.requests import get_stats, get_user_count
from app.types import PaymentError, DatabaseError
from app.validators import UserValidator

logger = logging.getLogger(__name__)
admin = Router()

class AdminProtect(Filter):
    def __init__(self):
        self.admins = cfg.ADMIN_LIST

    async def __call__(self, message: Message) -> bool:
        try:
            if not message.from_user:
                return False
            user_id = UserValidator.validate_user_id(message.from_user.id)
            is_admin = user_id in self.admins
            if is_admin:
                logger.info(f"Админ {user_id} выполняет команду")
            else:
                logger.warning(f"Пользователь {user_id} пытается выполнить админскую команду")
            return is_admin
        except Exception as e:
            logger.error(f"Ошибка при проверке админских прав: {e}")
            return False

@admin.message(F.text == '/admin', AdminProtect())
async def admin_panel(message: Message) -> None:
    """Админская панель с статистикой."""
    try:
        logger.info(f"Админ {message.from_user.id} запросил статистику")

        # Получаем баланс
        try:
            balance_data = await get_balance()
            if balance_data:
                positive_balances = [bal for bal in balance_data if bal.available > 0]

                if positive_balances:
                    balance_message = '💸 <b>Баланс CryptoPay:</b>\n'
                    total_usd = 0
                    for bal in positive_balances:
                        balance_message += f'  • {bal.currency_code}: {bal.available}\n'
                        # Приблизительно переводим в USD (для USDT соотношение 1:1)
                        if bal.currency_code in ['USDT', 'USD']:
                            total_usd += float(bal.available)

                    if total_usd > 0:
                        balance_message += f'\n<b>Общий баланс (прибл.): ${total_usd:.2f}</b>'
                else:
                    balance_message = '💸 <b>Баланс CryptoPay:</b> 0'
            else:
                balance_message = '❌ <b>Ошибка получения баланса</b>'

        except PaymentError as e:
            logger.error(f"Ошибка платежной системы: {e}")
            balance_message = '❌ <b>Ошибка платежной системы</b>'
        except Exception as e:
            logger.error(f"Неожиданная ошибка при получении баланса: {e}")
            balance_message = '❌ <b>Ошибка получения баланса</b>'

        # Получаем статистику
        try:
            stats = await get_stats()
            user_count = await get_user_count()

            if stats:
                stats_message = (
                    f'\n\n📈 <b>Статистика бота:</b>\n'
                    f'  • 👥 Пользователей: {user_count}\n'
                    f'  • 🏆 Выиграно: {stats.total_wins}\n'
                    f'  • 💸 Проиграно: {stats.total_losses}\n'
                    f'  • 💰 Всего ставок: ${stats.total_bets:.2f}\n'
                    f'  • 🎯 Всего игр: {stats.total_games}\n'
                    f'  • 📈 Процент побед: {stats.win_rate}%'
                )
            else:
                stats_message = '\n\n❌ <b>Ошибка получения статистики</b>'

        except DatabaseError as e:
            logger.error(f"Ошибка базы данных: {e}")
            stats_message = '\n\n❌ <b>Ошибка базы данных</b>'
        except Exception as e:
            logger.error(f"Неожиданная ошибка при получении статистики: {e}")
            stats_message = '\n\n❌ <b>Ошибка получения статистики</b>'

        # Отправляем объединенное сообщение
        admin_info = (
            f'🔧 <b>Админская панель</b>\n'
            f'{balance_message}'
            f'{stats_message}'
        )

        await message.answer(admin_info, parse_mode='HTML')

    except Exception as e:
        logger.error(f"Критическая ошибка в админской панели: {e}")
        await message.answer(
            '❌ <b>Произошла критическая ошибка</b>\n'
            f'Обратитесь к разработчику: {cfg.support_link}',
            parse_mode='HTML'
        )

