"""Валидаторы данных для казино-бота."""
import re
from decimal import Decimal, InvalidOperation
from typing import Union, Optional
from app.types import ValidationError, UserId


class BetValidator:
    """Валидатор ставок."""

    @staticmethod
    def validate_amount(amount: Union[str, float, int], min_bet: float, max_bet: float) -> float:
        """Валидирует сумму ставки."""
        try:
            if isinstance(amount, str):
                # Удаляем лишние пробелы и заменяем запятые на точки
                amount = amount.strip().replace(',', '.')
                # Проверяем, что строка содержит только цифры, точку и минус
                if not re.match(r'^-?\d+(\.\d+)?$', amount):
                    raise ValidationError("Некорректный формат суммы ставки")
                amount = float(amount)

            if not isinstance(amount, (int, float)):
                raise ValidationError("Сумма ставки должна быть числом")

            if amount <= 0:
                raise ValidationError("Сумма ставки должна быть положительной")

            if amount < min_bet:
                raise ValidationError(f"Минимальная ставка: {min_bet}$")

            if amount > max_bet:
                raise ValidationError(f"Максимальная ставка: {max_bet}$")

            # Ограничиваем до 2 знаков после запятой
            return round(amount, 2)

        except (ValueError, InvalidOperation):
            raise ValidationError("Некорректный формат суммы ставки")


class UserValidator:
    """Валидатор пользователей."""

    @staticmethod
    def validate_user_id(user_id: Optional[int]) -> UserId:
        """Валидирует ID пользователя."""
        if user_id is None:
            raise ValidationError("ID пользователя не может быть пустым")

        if not isinstance(user_id, int):
            raise ValidationError("ID пользователя должен быть числом")

        if user_id <= 0:
            raise ValidationError("ID пользователя должен быть положительным")

        return user_id

    @staticmethod
    def validate_username(username: Optional[str]) -> Optional[str]:
        """Валидирует username пользователя."""
        if username is None:
            return None

        if not isinstance(username, str):
            return None

        # Удаляем @ если есть
        username = username.lstrip('@')

        # Проверяем корректность username (только латинские буквы, цифры и подчеркивания)
        if not re.match(r'^[a-zA-Z0-9_]{1,32}$', username):
            return None

        return username

    @staticmethod
    def validate_first_name(first_name: Optional[str]) -> str:
        """Валидирует имя пользователя."""
        if not first_name:
            return "Пользователь"

        if not isinstance(first_name, str):
            return "Пользователь"

        # Ограничиваем длину имени и убираем HTML теги
        first_name = re.sub(r'<[^>]+>', '', first_name.strip())
        return first_name[:50] if len(first_name) > 50 else first_name


class GameValidator:
    """Валидатор игр."""

    @staticmethod
    def validate_game_type(game_type: Optional[str]) -> str:
        """Валидирует тип игры."""
        if not game_type:
            raise ValidationError("Тип игры не может быть пустым")

        if not isinstance(game_type, str):
            raise ValidationError("Тип игры должен быть строкой")

        valid_types = ["dice", "football", "basketball", "boul", "darts"]
        if game_type not in valid_types:
            raise ValidationError(f"Недопустимый тип игры: {game_type}")

        return game_type

    @staticmethod
    def validate_game_id(game_id: Optional[str]) -> str:
        """Валидирует ID игры."""
        if not game_id:
            raise ValidationError("ID игры не может быть пустым")

        if not isinstance(game_id, str):
            raise ValidationError("ID игры должен быть строкой")

        valid_ids = ["even", "odd", "goal", "miss", "duel"]
        if game_id not in valid_ids:
            raise ValidationError(f"Недопустимый ID игры: {game_id}")

        return game_id


class PaymentValidator:
    """Валидатор платежей."""

    @staticmethod
    def validate_invoice_id(invoice_id: Optional[Union[str, int]]) -> str:
        """Валидирует ID инвойса."""
        if not invoice_id:
            raise ValidationError("ID инвойса не может быть пустым")

        invoice_id_str = str(invoice_id)

        # Проверяем, что это числовой ID
        if not invoice_id_str.isdigit():
            raise ValidationError("ID инвойса должен быть числом")

        return invoice_id_str

    @staticmethod
    def validate_payment_amount(amount: float) -> float:
        """Валидирует сумму платежа."""
        if not isinstance(amount, (int, float)):
            raise ValidationError("Сумма платежа должна быть числом")

        if amount <= 0:
            raise ValidationError("Сумма платежа должна быть положительной")

        if amount > 10000:  # Максимальная сумма для безопасности
            raise ValidationError("Сумма платежа слишком большая")

        return round(amount, 2)


def sanitize_html(text: str) -> str:
    """Удаляет HTML теги из текста."""
    if not isinstance(text, str):
        return ""

    # Удаляем HTML теги
    text = re.sub(r'<[^>]+>', '', text)

    # Удаляем множественные пробелы
    text = re.sub(r'\s+', ' ', text)

    return text.strip()


def sanitize_user_input(text: str, max_length: int = 1000) -> str:
    """Санитизация пользовательского ввода."""
    if not isinstance(text, str):
        return ""

    # Удаляем HTML теги
    text = sanitize_html(text)

    # Ограничиваем длину
    if len(text) > max_length:
        text = text[:max_length]

    return text