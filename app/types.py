"""Типы данных для казино-бота."""
from typing import TypedDict, Literal, Union, Optional
from decimal import Decimal

# Типы для игр
GameType = Literal["dice", "football", "basketball", "boul", "darts"]
GameOutcome = Literal["even", "odd", "goal", "miss", "duel"]

class GameConfig(TypedDict):
    """Конфигурация игры."""
    type: GameType
    name: str
    coefficent: float
    callback_data: GameOutcome

# Типы для платежей
PaymentStatus = Literal["active", "paid", "expired"]

class InvoiceInfo(TypedDict):
    """Информация о счете."""
    invoice_id: int
    status: PaymentStatus
    hash: str
    amount: Decimal
    asset: str
    pay_url: str
    bot_invoice_url: str

# Типы для пользователей
UserId = int

class UserStats(TypedDict):
    """Статистика пользователя."""
    id: UserId
    bet_sum: float
    wins: int
    losses: int

class GlobalStats(TypedDict):
    """Глобальная статистика."""
    total_wins: int
    total_losses: int
    total_bets: float

# Типы для результатов операций
class OperationResult(TypedDict):
    """Результат операции."""
    success: bool
    message: str
    data: Optional[dict]

# Типы для конфигурации
class BotConfig(TypedDict):
    """Конфигурация бота."""
    BOT_TOKEN: str
    CRYPTO_PAY_TOKEN: str
    ADMIN_LIST: list[int]
    max_bet: float
    min_bet: float
    channel_id: str
    games: list[GameConfig]

# Исключения
class BotException(Exception):
    """Базовое исключение бота."""
    pass

class ValidationError(BotException):
    """Ошибка валидации данных."""
    pass

class PaymentError(BotException):
    """Ошибка платежа."""
    pass

class DatabaseError(BotException):
    """Ошибка базы данных."""
    pass

class GameError(BotException):
    """Ошибка игры."""
    pass