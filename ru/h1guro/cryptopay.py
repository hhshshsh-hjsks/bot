"""Модуль для работы с CryptoPay API."""
import logging
from typing import Optional, List, Union
from aiocryptopay import AioCryptoPay, Networks
from aiocryptopay.models.invoice import Invoice
from aiocryptopay.models.check import Check
import config as cfg
from app.types import PaymentError
from app.validators import PaymentValidator

logger = logging.getLogger(__name__)

# Создаем экземпляр CryptoPay API
try:
    if not cfg.CRYPTO_PAY_TOKEN:
        logger.error("CRYPTO_PAY_TOKEN не настроен")
        raise ValueError("CRYPTO_PAY_TOKEN не может быть пустым")

    cp = AioCryptoPay(token=cfg.CRYPTO_PAY_TOKEN, network=Networks.MAIN_NET)
    logger.info("CryptoPay API успешно инициализирован")
except Exception as e:
    logger.error(f"Ошибка инициализации CryptoPay API: {e}")
    cp = None

async def create_pay(amount: float) -> Optional[Invoice]:
    """Создает счет на оплату."""
    try:
        if cp is None:
            raise PaymentError("CryptoPay API не инициализирован")

        # Валидация суммы
        validated_amount = PaymentValidator.validate_payment_amount(amount)

        logger.info(f"Создание счета на сумму {validated_amount}$")

        invoice = await cp.create_invoice(
            amount=validated_amount,
            fiat='USD',
            currency_type='fiat',
            description=f"Оплата ставки в казино-боте на сумму {validated_amount}$"
        )

        if not invoice:
            raise PaymentError("Не удалось создать счет")

        logger.info(f"Счет успешно создан: {invoice.invoice_id}")
        return invoice

    except Exception as e:
        logger.error(f"Ошибка при создании счета на {amount}$: {e}")
        raise PaymentError(f"Не удалось создать счет: {e}")

async def get_pay(invoice_id: Union[str, int]) -> Optional[List[Invoice]]:
    """Получает информацию о счете."""
    try:
        if cp is None:
            raise PaymentError("CryptoPay API не инициализирован")

        # Валидация invoice_id
        validated_invoice_id = PaymentValidator.validate_invoice_id(invoice_id)

        logger.info(f"Получение информации о счете {validated_invoice_id}")

        invoices = await cp.get_invoices(invoice_ids=validated_invoice_id)

        if not invoices:
            logger.warning(f"Счет {validated_invoice_id} не найден")
            return None

        return invoices

    except Exception as e:
        logger.error(f"Ошибка при получении информации о счете {invoice_id}: {e}")
        raise PaymentError(f"Не удалось получить информацию о счете: {e}")


async def create_check(amount: float) -> Union[str, bool]:
    """Создает чек для выплаты выигрыша."""
    try:
        if cp is None:
            logger.error("CryptoPay API не инициализирован")
            return False

        # Валидация суммы
        validated_amount = PaymentValidator.validate_payment_amount(amount)

        logger.info(f"Создание чека на сумму {validated_amount} USDT")

        check = await cp.create_check(
            asset='USDT',
            amount=validated_amount,
            pin_to_user_id=None,
            pin_to_username=None
        )

        if not check or not hasattr(check, 'bot_check_url'):
            logger.error(f"Не удалось создать чек на {validated_amount} USDT")
            return False

        logger.info(f"Чек успешно создан: {check.check_id}")
        return check.bot_check_url

    except Exception as e:
        logger.error(f"Ошибка при создании чека на {amount} USDT: {e}")
        return False

async def get_balance() -> Optional[List]:
    """Получает баланс кошелька."""
    try:
        if cp is None:
            raise PaymentError("CryptoPay API не инициализирован")

        logger.info("Получение баланса кошелька")

        balance = await cp.get_balance()

        if balance:
            logger.info(f"Баланс получен успешно. Найдено {len(balance)} валют")
        else:
            logger.warning("Баланс пуст или не получен")

        return balance

    except Exception as e:
        logger.error(f"Ошибка при получении баланса: {e}")
        raise PaymentError(f"Не удалось получить баланс: {e}")


async def get_exchange_rates() -> Optional[dict]:
    """Получает курсы валют (если доступно)."""
    try:
        if cp is None:
            raise PaymentError("CryptoPay API не инициализирован")

        logger.info("Получение курсов валют")

        # Проверяем, есть ли метод для получения курсов
        if hasattr(cp, 'get_exchange_rates'):
            rates = await cp.get_exchange_rates()
            return rates
        else:
            logger.info("Метод получения курсов валют недоступен")
            return None

    except Exception as e:
        logger.error(f"Ошибка при получении курсов валют: {e}")
        return None

