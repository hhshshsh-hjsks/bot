"""Модуль безопасности для казино-бота."""
import logging
import time
from typing import Dict, Set, Optional
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
import config as cfg
from app.types import ValidationError, UserId

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """Конфигурация ограничения частоты запросов."""
    max_requests: int
    time_window: int  # в секундах
    block_duration: int  # в секундах


class RateLimiter:
    """Ограничитель частоты запросов для предотвращения злоупотреблений."""

    def __init__(self):
        self.requests: Dict[UserId, deque] = defaultdict(deque)
        self.blocked_users: Dict[UserId, float] = {}

        # Настройки ограничений
        self.limits = {
            'bet': RateLimitConfig(max_requests=1000, time_window=60, block_duration=300),  
            'payment_check': RateLimitConfig(max_requests=2000, time_window=60, block_duration=180),  
            'profile': RateLimitConfig(max_requests=30, time_window=60, block_duration=60),  
            'admin': RateLimitConfig(max_requests=50, time_window=60, block_duration=600),
        }

    def is_allowed(self, user_id: UserId, action: str) -> bool:
        """Проверяет, разрешен ли запрос для пользователя."""
        try:
            current_time = time.time()

            # Проверяем, заблокирован ли пользователь
            if user_id in self.blocked_users:
                if current_time < self.blocked_users[user_id]:
                    logger.warning(f"Пользователь {user_id} заблокирован до {datetime.fromtimestamp(self.blocked_users[user_id])}")
                    return False
                else:
                    # Разблокируем пользователя
                    del self.blocked_users[user_id]
                    logger.info(f"Пользователь {user_id} разблокирован")

            # Получаем настройки лимита для действия
            limit_config = self.limits.get(action)
            if not limit_config:
                return True  # Нет ограничений для этого действия

            # Получаем историю запросов пользователя
            user_requests = self.requests[user_id]

            # Удаляем старые запросы вне временного окна
            cutoff_time = current_time - limit_config.time_window
            while user_requests and user_requests[0] < cutoff_time:
                user_requests.popleft()

            # Проверяем лимит
            if len(user_requests) >= limit_config.max_requests:
                # Блокируем пользователя
                self.blocked_users[user_id] = current_time + limit_config.block_duration
                logger.warning(
                    f"Пользователь {user_id} превысил лимит {action}: "
                    f"{len(user_requests)}/{limit_config.max_requests} за {limit_config.time_window}с. "
                    f"Заблокирован на {limit_config.block_duration}с"
                )
                return False

            # Записываем текущий запрос
            user_requests.append(current_time)
            return True

        except Exception as e:
            logger.error(f"Ошибка в rate limiter для пользователя {user_id}: {e}")
            return True  # В случае ошибки разрешаем запрос

    def cleanup_old_data(self) -> None:
        """Очищает старые данные для экономии памяти."""
        try:
            current_time = time.time()

            # Очищаем старые записи запросов
            for user_id in list(self.requests.keys()):
                user_requests = self.requests[user_id]
                # Находим максимальное временное окно
                max_window = max((config.time_window for config in self.limits.values()), default=3600)
                cutoff_time = current_time - max_window

                while user_requests and user_requests[0] < cutoff_time:
                    user_requests.popleft()

                # Удаляем пустые деки
                if not user_requests:
                    del self.requests[user_id]

            # Очищаем истекшие блокировки
            expired_blocks = [
                user_id for user_id, unblock_time in self.blocked_users.items()
                if current_time >= unblock_time
            ]
            for user_id in expired_blocks:
                del self.blocked_users[user_id]

            if expired_blocks:
                logger.info(f"Очищено {len(expired_blocks)} истекших блокировок")

        except Exception as e:
            logger.error(f"Ошибка при очистке данных rate limiter: {e}")


class SecurityMonitor:
    """Монитор безопасности для отслеживания подозрительной активности."""

    def __init__(self):
        self.suspicious_users: Set[UserId] = set()
        self.failed_payments: Dict[UserId, int] = defaultdict(int)
        self.large_bets: Dict[UserId, int] = defaultdict(int)

    def check_suspicious_activity(self, user_id: UserId, action: str, **kwargs) -> bool:
        """Проверяет подозрительную активность."""
        try:
            if action == 'payment_failed':
                self.failed_payments[user_id] += 1
                if self.failed_payments[user_id] > 5:  # 5 неудачных платежей
                    self._mark_suspicious(user_id, f"Много неудачных платежей: {self.failed_payments[user_id]}")
                    return True

            elif action == 'large_bet':
                bet_amount = kwargs.get('amount', 0)
                if bet_amount > cfg.max_bet * 0.8:  # Ставка больше 80% от максимума
                    self.large_bets[user_id] += 1
                    if self.large_bets[user_id] > 10:  # 10 крупных ставок
                        self._mark_suspicious(user_id, f"Много крупных ставок: {self.large_bets[user_id]}")
                        return True

            elif action == 'rapid_bets':
                # Эта проверка должна выполняться на уровне rate limiter
                pass

            return False

        except Exception as e:
            logger.error(f"Ошибка при проверке подозрительной активности для {user_id}: {e}")
            return False

    def _mark_suspicious(self, user_id: UserId, reason: str) -> None:
        """Отмечает пользователя как подозрительного."""
        if user_id not in self.suspicious_users:
            self.suspicious_users.add(user_id)
            logger.warning(f"Пользователь {user_id} отмечен как подозрительный: {reason}")

            # Уведомляем администраторов
            self._notify_admins(user_id, reason)

    def _notify_admins(self, user_id: UserId, reason: str) -> None:
        """Уведомляет администраторов о подозрительной активности."""
        # Здесь может быть логика отправки уведомлений администраторам
        logger.critical(f"SECURITY ALERT: Пользователь {user_id} - {reason}")

    def is_suspicious(self, user_id: UserId) -> bool:
        """Проверяет, является ли пользователь подозрительным."""
        return user_id in self.suspicious_users

    def clear_suspicious_status(self, user_id: UserId) -> bool:
        """Очищает статус подозрительного пользователя."""
        if user_id in self.suspicious_users:
            self.suspicious_users.remove(user_id)
            self.failed_payments.pop(user_id, None)
            self.large_bets.pop(user_id, None)
            logger.info(f"Статус подозрительного пользователя очищен для {user_id}")
            return True
        return False


# Глобальные экземпляры
rate_limiter = RateLimiter()
security_monitor = SecurityMonitor()


def validate_admin_access(user_id: UserId) -> bool:
    """Валидирует доступ администратора."""
    try:
        if user_id not in cfg.ADMIN_LIST:
            logger.warning(f"Попытка несанкционированного доступа к админ-функциям от пользователя {user_id}")
            return False

        if not rate_limiter.is_allowed(user_id, 'admin'):
            logger.warning(f"Администратор {user_id} превысил лимит запросов")
            return False

        return True

    except Exception as e:
        logger.error(f"Ошибка валидации админского доступа для {user_id}: {e}")
        return False


def log_security_event(event_type: str, user_id: Optional[UserId] = None, details: Optional[str] = None) -> None:
    """Логирует события безопасности."""
    try:
        timestamp = datetime.now().isoformat()
        log_message = f"SECURITY_EVENT: {event_type}"

        if user_id:
            log_message += f" | User: {user_id}"

        if details:
            log_message += f" | Details: {details}"

        log_message += f" | Timestamp: {timestamp}"

        logger.info(log_message)

    except Exception as e:
        logger.error(f"Ошибка при логировании события безопасности: {e}")


# Периодическая очистка данных (должна вызываться по расписанию)
def cleanup_security_data() -> None:
    """Очищает старые данные безопасности."""
    try:
        rate_limiter.cleanup_old_data()
        logger.info("Очистка данных безопасности завершена")
    except Exception as e:
        logger.error(f"Ошибка при очистке данных безопасности: {e}")