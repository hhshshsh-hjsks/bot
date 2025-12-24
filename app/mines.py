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

import random
import logging
from typing import Dict, List, Set, Optional
from dataclasses import dataclass
import config as cfg
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.database.requests import add_win, add_loss
from ru.h1guro.cryptopay import create_check
import app.keyboard as keyboard

logger = logging.getLogger(__name__)
bot = Bot(token=cfg.BOT_TOKEN)

@dataclass
class MinesGame:
    user_id: int
    bet_amount: float
    mines_count: int
    field_size: int
    mines_positions: Set[int]
    opened_cells: Set[int]
    current_multiplier: float
    is_active: bool
    game_id: str

active_mines_games: Dict[int, MinesGame] = {}

def generate_mines_field(mines_count: int, field_size: int = 25) -> Set[int]:
    mines_positions = set()
    while len(mines_positions) < mines_count:
        mines_positions.add(random.randint(0, field_size - 1))
    return mines_positions

def calculate_multiplier(opened_count: int, mines_count: int, field_size: int) -> float:
    safe_cells = field_size - mines_count
    if opened_count == 0:
        return 1.0
    base_multiplier = cfg.mines_config["mine_coefficients"].get(mines_count, 2.0)
    multiplier = base_multiplier * (1 + (opened_count * 0.2))
    return round(multiplier, 2)

def create_mines_keyboard(game: MinesGame) -> InlineKeyboardMarkup:
    keyboard_buttons = []
    for row in range(5):
        row_buttons = []
        for col in range(5):
            cell_index = row * 5 + col
            if cell_index in game.opened_cells:
                if cell_index in game.mines_positions:
                    row_buttons.append(InlineKeyboardButton(text="💣", callback_data=f"mines_dead_{cell_index}"))
                else:
                    row_buttons.append(InlineKeyboardButton(text="💎", callback_data=f"mines_dead_{cell_index}"))
            else:
                row_buttons.append(InlineKeyboardButton(text="⬜", callback_data=f"mines_open_{cell_index}"))
        keyboard_buttons.append(row_buttons)

    control_buttons = []
    if len(game.opened_cells) > 0 and game.is_active:
        current_win = game.bet_amount * game.current_multiplier
        control_buttons.append([InlineKeyboardButton(
            text=f"💰 Забрать {current_win:.2f}$",
            callback_data=f"mines_cashout_{game.user_id}"
        )])

    keyboard_buttons.extend(control_buttons)
    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)

async def start_mines_game(user_id: int, bet_amount: float, mines_count: int) -> MinesGame:
    game_id = f"{user_id}_{random.randint(1000, 9999)}"
    mines_positions = generate_mines_field(mines_count)

    game = MinesGame(
        user_id=user_id,
        bet_amount=bet_amount,
        mines_count=mines_count,
        field_size=cfg.mines_config["field_size"],
        mines_positions=mines_positions,
        opened_cells=set(),
        current_multiplier=1.0,
        is_active=True,
        game_id=game_id
    )

    active_mines_games[user_id] = game
    return game

async def open_cell(user_id: int, cell_index: int) -> tuple[bool, str, Optional[float]]:
    if user_id not in active_mines_games:
        return False, "Игра не найдена", None

    game = active_mines_games[user_id]
    if not game.is_active:
        return False, "Игра завершена", None

    if cell_index in game.opened_cells:
        return False, "Клетка уже открыта", None

    game.opened_cells.add(cell_index)

    if cell_index in game.mines_positions:
        game.is_active = False
        await add_loss(user_id)
        del active_mines_games[user_id]
        return False, "💣 МИНА! Вы проиграли!", 0.0
    else:
        game.current_multiplier = calculate_multiplier(
            len(game.opened_cells),
            game.mines_count,
            game.field_size
        )
        current_win = game.bet_amount * game.current_multiplier
        return True, f"💎 Алмаз! Текущий выигрыш: {current_win:.2f}$", current_win

async def cashout_mines_game(user_id: int) -> tuple[bool, float]:
    if user_id not in active_mines_games:
        return False, 0.0

    game = active_mines_games[user_id]
    if not game.is_active or len(game.opened_cells) == 0:
        return False, 0.0

    win_amount = game.bet_amount * game.current_multiplier
    game.is_active = False

    await add_win(user_id)
    del active_mines_games[user_id]

    return True, win_amount

async def mines_game_handler(bet_amount: float, mines_count: int, user_id: int):
    try:
        user = await bot.get_chat(user_id)
        first_name = user.first_name
        username = user.username

        game = await start_mines_game(user_id, bet_amount, mines_count)

        game_text = (
            f"💎 <b>ИГРА МИНЫ</b>\n\n"
            f"👤 Игрок: {first_name}\n"
            f"💰 Ставка: {bet_amount}$\n"
            f"💣 Мин на поле: {mines_count}\n"
            f"📊 Коэффициент: x{cfg.mines_config['mine_coefficients'][mines_count]}\n\n"
            f"Найдите алмазы и избегайте мин!\n"
            f"Каждый найденный алмаз увеличивает выигрыш!"
        )

        msg = await bot.send_message(
            cfg.channel_id,
            game_text,
            parse_mode='HTML',
            reply_markup=create_mines_keyboard(game)
        )

        await bot.send_message(
            user_id,
            f"🎮 Игра началась!\n"
            f"Перейдите в канал для игры: {cfg.game_link}",
            reply_markup=keyboard.channel_keyboard
        )

        logger.info(f"Создана игра в мины для пользователя {user_id}, ставка {bet_amount}$, мин: {mines_count}")

    except Exception as e:
        logger.error(f"Ошибка в игре мины: {e}")
        await bot.send_message(user_id, "❌ Произошла ошибка при создании игры")

async def handle_mines_callback(callback_query, callback_data: str):
    try:
        user_id = callback_query.from_user.id
        action_parts = callback_data.split('_')

        if len(action_parts) < 2:
            await callback_query.answer("❌ Неверная команда")
            return

        action = action_parts[1]

        if action == "open":
            if len(action_parts) < 3:
                await callback_query.answer("❌ Неверная команда")
                return

            cell_index = int(action_parts[2])

            if user_id not in active_mines_games:
                await callback_query.answer("❌ Игра не найдена или уже завершена")
                return

            game = active_mines_games[user_id]
            if callback_query.from_user.id != game.user_id:
                await callback_query.answer("❌ Это не ваша игра!")
                return

            success, message, win_amount = await open_cell(user_id, cell_index)

            if success:
                new_keyboard = create_mines_keyboard(game)
                await callback_query.message.edit_reply_markup(reply_markup=new_keyboard)
                await callback_query.answer(message)
            else:
                game.opened_cells.add(cell_index)
                final_keyboard = create_mines_keyboard(game)
                await callback_query.message.edit_reply_markup(reply_markup=final_keyboard)
                await callback_query.answer(message)

                if win_amount == 0:
                    await bot.send_message(
                        user_id,
                        f"💣 <b>МИНА!</b>\n\n"
                        f"Вы подорвались на мине и потеряли ставку {game.bet_amount}$\n"
                        f"Попробуйте еще раз!",
                        parse_mode='HTML'
                    )

        elif action == "cashout":
            if user_id not in active_mines_games:
                await callback_query.answer("❌ Игра не найдена")
                return

            game = active_mines_games[user_id]
            if callback_query.from_user.id != game.user_id:
                await callback_query.answer("❌ Это не ваша игра!")
                return

            success, win_amount = await cashout_mines_game(user_id)

            if success:
                for cell in game.mines_positions:
                    game.opened_cells.add(cell)
                final_keyboard = create_mines_keyboard(game)
                await callback_query.message.edit_reply_markup(reply_markup=final_keyboard)

                await callback_query.answer(f"💰 Вы забрали {win_amount:.2f}$!")

                try:
                    check = await create_check(win_amount)
                    if check:
                        await bot.send_message(
                            user_id,
                            f"🎉 <b>ПОБЕДА!</b>\n\n"
                            f"💎 Найдено алмазов: {len(game.opened_cells) - len(game.mines_positions)}\n"
                            f"💰 Выигрыш: {win_amount:.2f}$\n"
                            f"📊 Множитель: x{game.current_multiplier}",
                            parse_mode='HTML',
                            reply_markup=await keyboard.get_check(check)
                        )
                    else:
                        await bot.send_message(
                            user_id,
                            cfg.pm_error_win_msg.format(support_link=cfg.support_link)
                        )
                        for admin in cfg.ADMIN_LIST:
                            await bot.send_message(
                                admin,
                                f"❌ Ошибка при создании чека! {user_id} {win_amount}$"
                            )
                except Exception as e:
                    logger.error(f"Ошибка при создании чека: {e}")
                    await bot.send_message(
                        user_id,
                        cfg.pm_error_win_msg.format(support_link=cfg.support_link)
                    )
            else:
                await callback_query.answer("❌ Нельзя забрать выигрыш")

        elif action == "dead":
            await callback_query.answer("❌ Клетка уже открыта")

    except Exception as e:
        logger.error(f"Ошибка при обработке callback мин: {e}")
        await callback_query.answer("❌ Произошла ошибка")