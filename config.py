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

from typing import List
from app.types import GameConfig

BOT_TOKEN: str = "7746094010:AAEMllu3G0ZbDZDUlwKs7wPVLviDFbraLbw"
CRYPTO_PAY_TOKEN: str = "506050:AArqeGI7hDuIMoifyq2cwvamBrnWrvQSTTd"
ADMIN_LIST: List[int] = [33333333, 123213213]

games: List[GameConfig] = [
    {
        "type": "dice",
        "name": "Куб чёт",
        "coefficent": 1.1,
        "callback_data": "even"
    },
    {
        "type": "dice",
        "name": "Куб нечёт",
        "coefficent": 1.1,
        "callback_data": "odd"
    },
    {
        "type": "football",
        "name": "Футбол гол",
        "coefficent": 1.1,
        "callback_data": "goal"
    },
    {
        "type": "football",
        "name": "Футбол мимо",
        "coefficent": 1.1,
        "callback_data": "miss"
    },
    {
        "type": "darts",
        "name": "Дартс дуэль",
        "coefficent": 1.1,
        "callback_data": "duel"
    },
    {
        "type": "boul",
        "name": "Боулинг дуэль",
        "coefficent": 1.1,
        "callback_data": "duel"
    },
    {
        "type": "basketball",
        "name": "Баскетбол попал",
        "coefficent": 1.1,
        "callback_data": "goal"
    },
    {
        "type": "basketball",
        "name": "Баскетбол мимо",
        "coefficent": 1.1,
        "callback_data": "miss"
    },
    {
        "type": "mines",
        "name": "Мины 💎",
        "coefficent": 2.0,
        "callback_data": "mines"
    },

]

mines_config = {
    "min_mines": 1,
    "max_mines": 20,
    "field_size": 25,
    "mine_coefficients": {
        1: 1.1,
        2: 1.3,
        3: 1.5,
        4: 1.8,
        5: 2.1,
        6: 2.5,
        7: 3.0,
        8: 3.5,
        9: 4.2,
        10: 5.0,
        11: 6.0,
        12: 7.2,
        13: 8.5,
        14: 10.0,
        15: 12.0,
        16: 15.0,
        17: 18.0,
        18: 22.0,
        19: 27.0,
        20: 35.0
    }
}
max_bet: float = 100.0
min_bet: float = 0.1
channel_id: str = "123213213"
hello_msg: str = """
Привет, {first_name}
Это казино бот💰"""

bet_msg: str = """
<b>✅ Новая ставка!</b>
<b>Сумма ставки:</b> {bet_amount}$
<b>Режим игры:</b> {game_type}
<b>Тип игры:</b> {game_id}
<b>Имя пользователя:</b> {first_name}
"""

win_msg: str = """
✅ Ставка выиграла!
Сумма выигрыша: {win_amount:.2f}$
"""

lose_msg: str = """
❌ Ставка проиграла!
"""

pm_win_msg: str = """
Победа! Заберите свой выигрыш!
"""

pm_lose_msg: str = """
Проигрыш!
"""

pm_error_win_msg: str = """Победа!
Выигрыш будет начислен администрацией вручную! Для этого отпишите админу в лс {support_link}"""

support_link: str = "https://t.me/h1gurodev"
rules_link: str = "https://t.me/h1cloud/1"
news_link: str = "https://t.me/h1cloud"
game_link: str = "https://t.me/h1cloud"

def validate_config() -> bool:
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не может быть пустым")
    if not CRYPTO_PAY_TOKEN:
        raise ValueError("CRYPTO_PAY_TOKEN не может быть пустым")
    if min_bet <= 0:
        raise ValueError("Минимальная ставка должна быть больше 0")
    if max_bet <= min_bet:
        raise ValueError("Максимальная ставка должна быть больше минимальной")
    if not ADMIN_LIST:
        raise ValueError("Список администраторов не может быть пустым")
    if not games:
        raise ValueError("Список игр не может быть пустым")
    return True
