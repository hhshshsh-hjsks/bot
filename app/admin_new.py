#  _      _        _                    _
# | |__  / |  ___ | |  ___   _   _   __| |
# | '_ \ | | / __|| | / _ \ | | | | / _` |
# | | | || || (__ | || (_) || |_| || (_| |
# |_| |_||_| \___||_| \___/  \\__,_| \\__,_|

# ПРОСПОНСИРОВАНО ЛУЧШИМ ХОСТИНГОМ ДЛЯ СКРИПТОВ НА PYTHON/NODEJS.
# - Сервера от 30руб*
# - Быстрая скорость ботов
# - Стабильность
# t.me/h1cloudbot


# *актуально на момент 12.03.2025

import logging
import os
from typing import Optional, List
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Filter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import config as cfg
from ru.h1guro.cryptopay import get_balance
from app.database.requests import get_stats, get_user_count, get_all_users
from app.types import PaymentError, DatabaseError
from app.validators import UserValidator

logger = logging.getLogger(__name__)
admin_new = Router()

class AdminStates(StatesGroup):
    broadcast_message = State()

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

@admin_new.message(F.text == '/admin', AdminProtect())
async def admin_panel(message: Message) -> None:
    try:
        logger.info(f"Админ {message.from_user.id} запросил статистику")
        try:
            balance_data = await get_balance()
            if balance_data:
                positive_balances = [bal for bal in balance_data if bal.available > 0]
                if positive_balances:
                    balance_message = '💸 <b>Баланс CryptoPay:</b>\n'
                    total_usd = 0
                    for bal in positive_balances:
                        balance_message += f'  • {bal.currency_code}: {bal.available}\n'
                        if bal.currency_code in ['USDT', 'USD']:
                            total_usd += float(bal.available)
                    if total_usd > 0:
                        balance_message += f'\n<b>Общий баланс (прибл.): ${total_usd:.2f}</b>'
                else:
                    balance_message = '💸 <b>Баланс CryptoPay:</b> 0'
            else:
                balance_message = '❌ <b>Ошибка получения баланса</b>'
        except Exception as e:
            logger.error(f"Ошибка при получении баланса: {e}")
            balance_message = '❌ <b>Ошибка получения баланса</b>'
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
        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            stats_message = '\n\n❌ <b>Ошибка получения статистики</b>'
        admin_info = (
            f'🔧 <b>Админская панель</b>\n'
            f'{balance_message}'
            f'{stats_message}'
            f'\n\n<b>📋 Доступные команды:</b>\n'
            f'/users - Список активных пользователей\n'
            f'/logs - Последние логи\n'
            f'/broadcast - Рассылка сообщения\n'
            f'/restart - Перезапустить бота'
        )
        await message.answer(admin_info, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Критическая ошибка в админской панели: {e}")
        await message.answer(
            '❌ <b>Произошла критическая ошибка</b>\n'
            f'Обратитесь к разработчику: {cfg.support_link}',
            parse_mode='HTML'
        )

@admin_new.message(F.text == '/users', AdminProtect())
async def get_users_list(message: Message) -> None:
    try:
        users = await get_all_users()
        if not users:
            await message.answer('📭 <b>Пользователи не найдены</b>', parse_mode='HTML')
            return
        users_info = '👥 <b>Топ 20 пользователей по ставкам:</b>\n\n'
        sorted_users = sorted(users, key=lambda x: x.bet_sum, reverse=True)[:20]
        for i, user in enumerate(sorted_users, 1):
            users_info += (
                f'{i}. ID: {user.id}\n'
                f'   💰 Ставок: ${user.bet_sum:.2f}\n'
                f'   🎯 Игр: {user.total_games} (W:{user.wins}/L:{user.losses})\n\n'
            )
        await message.answer(users_info, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Ошибка при получении списка пользователей: {e}")
        await message.answer('❌ <b>Ошибка получения списка пользователей</b>', parse_mode='HTML')

@admin_new.message(F.text == '/logs', AdminProtect())
async def get_logs(message: Message) -> None:
    try:
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            await message.answer('📭 <b>Логи не найдены</b>', parse_mode='HTML')
            return
        log_files = sorted([f for f in os.listdir(logs_dir) if f.endswith('.log')], reverse=True)
        if not log_files:
            await message.answer('📭 <b>Файлы логов не найдены</b>', parse_mode='HTML')
            return
        latest_log = os.path.join(logs_dir, log_files[0])
        try:
            with open(latest_log, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                last_lines = lines[-20:] if len(lines) > 20 else lines
                log_content = ''.join(last_lines)
                if len(log_content) > 4000:
                    log_content = log_content[-4000:]
                await message.answer(f'📋 <b>Последние логи:</b>\n\n<code>{log_content}</code>', parse_mode='HTML')
        except Exception as e:
            await message.answer(f'❌ <b>Ошибка чтения лога:</b> {str(e)}', parse_mode='HTML')
    except Exception as e:
        logger.error(f"Ошибка при получении логов: {e}")
        await message.answer('❌ <b>Ошибка получения логов</b>', parse_mode='HTML')

@admin_new.message(F.text == '/broadcast', AdminProtect())
async def start_broadcast(message: Message, state: FSMContext) -> None:
    await message.answer(
        '📢 <b>Рассылка сообщения</b>\n\n'
        'Отправьте сообщение для рассылки всем пользователям:\n'
        '(или /cancel для отмены)',
        parse_mode='HTML'
    )
    await state.set_state(AdminStates.broadcast_message)

@admin_new.message(AdminStates.broadcast_message, AdminProtect())
async def send_broadcast(message: Message, state: FSMContext) -> None:
    if message.text == '/cancel':
        await message.answer('❌ <b>Рассылка отменена</b>', parse_mode='HTML')
        await state.clear()
        return
    try:
        users = await get_all_users()
        if not users:
            await message.answer('📭 <b>Пользователи для рассылки не найдены</b>', parse_mode='HTML')
            await state.clear()
            return
        success_count = 0
        error_count = 0
        status_msg = await message.answer('📤 <b>Начинаю рассылку...</b>', parse_mode='HTML')
        from aiogram import Bot
        bot = Bot(token=cfg.BOT_TOKEN)
        for user in users:
            try:
                await bot.send_message(user.id, message.text)
                success_count += 1
            except Exception:
                error_count += 1
        await status_msg.edit_text(
            f'✅ <b>Рассылка завершена!</b>\n\n'
            f'📤 Отправлено: {success_count}\n'
            f'❌ Ошибок: {error_count}',
            parse_mode='HTML'
        )
        await state.clear()
    except Exception as e:
        logger.error(f"Ошибка при рассылке: {e}")
        await message.answer('❌ <b>Ошибка при рассылке</b>', parse_mode='HTML')
        await state.clear()

@admin_new.message(F.text == '/restart', AdminProtect())
async def restart_bot(message: Message) -> None:
    await message.answer(
        '🔄 <b>Перезапуск бота...</b>\n'
        'Бот будет перезапущен через 5 секунд.',
        parse_mode='HTML'
    )
    logger.info(f"Админ {message.from_user.id} запросил перезапуск бота")
    import asyncio
    import sys
    await asyncio.sleep(5)
    sys.exit(0)