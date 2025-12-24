"""Обработчики пользовательских команд для казино-бота."""
import logging
from typing import Optional
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
import config as cfg
from app.database.requests import add_user, get_user, add_bet_sum
import app.keyboard as keyboard
from app.states import UserStates
from app.validators import (
    BetValidator, UserValidator, GameValidator, PaymentValidator,
    sanitize_user_input
)
from app.types import ValidationError, PaymentError, DatabaseError
from app.security import rate_limiter, security_monitor, log_security_event
from ru.h1guro.cryptopay import create_pay, get_pay
from app.games import dice_games, football_games, basketball_games, boul_games, darts_games
from app.mines import mines_game_handler, handle_mines_callback

logger = logging.getLogger(__name__)
router = Router()



@router.message(F.text == '/start')
async def main(message: Message):
    await add_user(message.from_user.id)
    await message.answer(cfg.hello_msg.format(first_name=message.from_user.first_name, username=message.from_user.username, name=message.from_user.full_name), reply_markup=keyboard.main_keyboard)

@router.callback_query(F.data == 'start')
async def start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(cfg.hello_msg.format(first_name=callback.from_user.first_name, username=callback.from_user.username, name=callback.from_user.full_name), reply_markup=keyboard.main_keyboard)
    await state.clear()

@router.callback_query(F.data == 'make_bet')
async def make_bet(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Выберите игру", reply_markup=await keyboard.games_list())
    await state.clear()

@router.callback_query(F.data.startswith('game:'))
async def game_callback(callback: CallbackQuery, state: FSMContext):
    game_type, game_id = callback.data.split(':')[1:]

    if game_type == 'mines':
        await callback.message.edit_text("<b>💎 Выберите количество мин:</b>", parse_mode="HTML", reply_markup=await keyboard.mines_count_keyboard())
        await state.update_data(game_type=game_type)
        await state.update_data(game_id=game_id)
        await state.set_state(UserStates.mines_count)
    else:
        await callback.message.edit_text(f"<b>🚀 Введите сумму ставки:</b>", parse_mode="HTML", reply_markup=keyboard.back_keyboard)
        await state.update_data(game_type=game_type)
        await state.update_data(game_id=game_id)
        await state.set_state(UserStates.bet_amount)

@router.message(UserStates.bet_amount)
async def bet_amount(message: Message, state: FSMContext):
    if cfg.min_bet > float(message.text):
        await message.answer(f"<b>❌ Минимальная ставка: {cfg.min_bet}$</b>", parse_mode='HTML')
        return
    if cfg.max_bet < float(message.text):
        await message.answer(f"<b>❌ Максимальная ставка: {cfg.max_bet}$</b>", parse_mode='HTML')
        return
    data = await state.get_data()
    game_type = data.get('game_type')
    game_id = data.get('game_id')
    try:
        bet_amount = float(message.text)
    except ValueError:
        await message.answer("<b>❌ Введите число. Например: 10.05.</b>", parse_mode='HTML')
        return
    await state.update_data(bet_amount=bet_amount)
    try:
        invoice = await create_pay(bet_amount)
        url = invoice.bot_invoice_url
        invoice_id = invoice.invoice_id
        await message.answer(f"<b>Счет на {bet_amount:.2f}$:</b>", parse_mode='HTML', reply_markup=await keyboard.pay_keyboard(url, invoice_id))
        await state.update_data(invoice_id=invoice_id)
    except Exception as e:
        await message.answer(f"<b>❌ Произошла ошибка при создании счета</b>. Отпишите в тех.поддержку: {cfg.support_link}", parse_mode='HTML')

@router.callback_query(F.data.startswith('check_pay:'))
async def check_payment(callback: CallbackQuery, state: FSMContext) -> None:
    """Проверка статуса оплаты."""
    try:
        # Валидация invoice_id
        invoice_id = PaymentValidator.validate_invoice_id(callback.data.split(':')[1])

        # Получаем данные состояния
        data = await state.get_data()
        bet_amount = data.get('bet_amount')
        game_type = data.get('game_type')
        game_id = data.get('game_id')

        if not all([bet_amount, game_type, game_id]):
            await callback.answer("Ошибка: данные ставки не найдены")
            await state.clear()
            return

        # Проверка статуса оплаты
        try:
            invoice_data = await get_pay(invoice_id)
            if not invoice_data or len(invoice_data) == 0:
                await callback.answer("Ошибка: счет не найден")
                return

            invoice = invoice_data[0]
            if invoice.status == 'paid':
                # Оплата подтверждена
                await callback.message.edit_text(
                    "✅ Оплата подтверждена!\n"
                    "⏱ Ставка будет отыграна в течение 10 секунд в нашем канале",
                    reply_markup=keyboard.channel_keyboard
                )

                # Добавляем сумму ставки в статистику
                await add_bet_sum(callback.from_user.id, bet_amount)

                # Запускаем соответствующую игру
                game_handlers = {
                    'dice': dice_games,
                    'football': football_games,
                    'darts': darts_games,
                    'boul': boul_games,
                    'basketball': basketball_games
                }

                if game_type == 'mines':
                    mines_count = data.get('mines_count')
                    if mines_count:
                        await mines_game_handler(bet_amount, mines_count, callback.from_user.id)
                        logger.info(f"Запущена игра {game_type} с {mines_count} минами на {bet_amount}$ для пользователя {callback.from_user.id}")
                    else:
                        logger.error(f"Не найдено количество мин для игры")
                        await callback.answer("Ошибка: не найдено количество мин")
                else:
                    handler = game_handlers.get(game_type)
                    if handler:
                        await handler(bet_amount, game_type, game_id, callback.from_user.id)
                        logger.info(f"Запущена игра {game_type}:{game_id} на {bet_amount}$ для пользователя {callback.from_user.id}")
                    else:
                        logger.error(f"Неизвестный тип игры: {game_type}")
                        await callback.answer("Ошибка: неизвестный тип игры")

            else:
                await callback.answer('❌ Оплата не найдена!')
                return

        except PaymentError as e:
            logger.error(f"Ошибка проверки платежа: {e}")
            await callback.answer("Ошибка проверки платежа")
            return

        await state.clear()

    except ValidationError as e:
        logger.error(f"Ошибка валидации при проверке платежа: {e}")
        await callback.answer(f"Ошибка: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при проверке платежа: {e}")
        await callback.answer("Произошла ошибка")

@router.callback_query(F.data == 'profile')
async def profile(callback: CallbackQuery, state: FSMContext) -> None:
    """Отображение профиля пользователя."""
    try:
        if not callback.from_user:
            await callback.answer("Ошибка: не удалось получить данные пользователя")
            return

        user = await get_user(callback.from_user.id)
        if not user:
            # Если пользователь не найден, создаем его
            await add_user(callback.from_user.id)
            user = await get_user(callback.from_user.id)

        if not user:
            await callback.answer("Ошибка: не удалось загрузить профиль")
            return

        profile_text = (
            f"👤 Ваш профиль:\n\n"
            f"🆔 UserID: {callback.from_user.id}\n"
            f"💰 Сумма ставок: {user.bet_sum:.2f}$\n"
            f"🏆 Выиграно: {user.wins}\n"
            f"💸 Проиграно: {user.losses}\n"
            f"🎯 Всего игр: {user.total_games}\n"
            f"📈 Процент побед: {user.win_rate}%"
        )

        await callback.message.edit_text(
            profile_text,
            parse_mode='HTML',
            reply_markup=keyboard.profile_keyboard
        )
        await state.clear()
        await callback.answer()

    except DatabaseError as e:
        logger.error(f"Ошибка базы данных при получении профиля: {e}")
        await callback.answer("Ошибка загрузки профиля")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при отображении профиля: {e}")
        await callback.answer("Произошла ошибка")

@router.callback_query(F.data.startswith('mines_count:'))
async def mines_count_callback(callback: CallbackQuery, state: FSMContext):
    try:
        mines_count = int(callback.data.split(':')[1])
        await state.update_data(mines_count=mines_count)
        await callback.message.edit_text(f"<b>🚀 Введите сумму ставки:</b>\nВыбрано мин: {mines_count}", parse_mode="HTML", reply_markup=keyboard.back_keyboard)
        await state.set_state(UserStates.bet_amount)
        await callback.answer(f"Выбрано {mines_count} мин")
    except ValueError:
        await callback.answer("Ошибка: неверное количество мин")
    except Exception as e:
        logger.error(f"Ошибка при выборе количества мин: {e}")
        await callback.answer("Произошла ошибка")

@router.callback_query(F.data.startswith('mines_'))
async def mines_callback_handler(callback: CallbackQuery):
    try:
        await handle_mines_callback(callback, callback.data)
    except Exception as e:
        logger.error(f"Ошибка в обработчике callback мин: {e}")
        await callback.answer("Произошла ошибка")