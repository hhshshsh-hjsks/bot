"""Запросы к базе данных для казино-бота."""
from typing import Optional
import logging
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.database.models import User, async_session, Stats
from app.types import DatabaseError, UserId
from app.validators import UserValidator

logger = logging.getLogger(__name__)

async def add_user(user_id: int) -> bool:
    """Добавляет нового пользователя."""
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)

        async with async_session() as session:
            async with session.begin():
                # Проверяем, существует ли пользователь
                existing_user = await session.scalar(
                    select(User).where(User.id == validated_user_id)
                )

                if not existing_user:
                    new_user = User(id=validated_user_id)
                    session.add(new_user)
                    await session.commit()
                    logger.info(f"Пользователь {validated_user_id} добавлен в базу данных")
                    return True

                return False  # Пользователь уже существует

    except Exception as e:
        logger.error(f"Ошибка при добавлении пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось добавить пользователя: {e}")

async def get_user(user_id: int) -> Optional[User]:
    """Получает пользователя по ID."""
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)

        async with async_session() as session:
            user = await session.scalar(
                select(User).where(User.id == validated_user_id)
            )
            return user

    except Exception as e:
        logger.error(f"Ошибка при получении пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось получить пользователя: {e}")

async def get_or_create_user(session, user_id: int) -> User:
    """Получает или создает пользователя."""
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)

        user = await session.scalar(
            select(User).where(User.id == validated_user_id)
        )

        if not user:
            user = User(id=validated_user_id)
            session.add(user)
            await session.flush()  # Обеспечиваем сохранение

        return user

    except Exception as e:
        logger.error(f"Ошибка при получении/создании пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось получить/создать пользователя: {e}")

async def get_or_create_stats(session) -> Stats:
    """Получает или создает статистику."""
    try:
        stats = await session.scalar(select(Stats).where(Stats.id == 1))
        if not stats:
            stats = Stats(id=1)
            session.add(stats)
            await session.flush()
        return stats
    except Exception as e:
        logger.error(f"Ошибка при получении/создании статистики: {e}")
        raise DatabaseError(f"Не удалось получить/создать статистику: {e}")

async def add_bet_sum(user_id: int, bet_sum: float) -> bool:
    """Добавляет сумму ставки к статистике пользователя и общей статистике."""
    try:
        if bet_sum <= 0:
            raise ValueError("Сумма ставки должна быть положительной")

        async with async_session() as session:
            async with session.begin():
                user = await get_or_create_user(session, user_id)
                user.bet_sum += bet_sum

                stats = await get_or_create_stats(session)
                stats.total_bets += bet_sum

                await session.commit()
                logger.info(f"Добавлена сумма ставки {bet_sum} для пользователя {user_id}")
                return True

    except (SQLAlchemyError, IntegrityError) as e:
        logger.error(f"Ошибка базы данных при добавлении суммы ставки: {e}")
        raise DatabaseError(f"Не удалось добавить сумму ставки: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при добавлении суммы ставки: {e}")
        raise DatabaseError(f"Не удалось добавить сумму ставки: {e}")

async def add_win(user_id: int) -> bool:
    """Добавляет победу пользователю."""
    try:
        async with async_session() as session:
            async with session.begin():
                user = await get_or_create_user(session, user_id)
                user.wins += 1

                stats = await get_or_create_stats(session)
                stats.total_wins += 1

                await session.commit()
                logger.info(f"Добавлена победа пользователю {user_id}")
                return True

    except (SQLAlchemyError, IntegrityError) as e:
        logger.error(f"Ошибка базы данных при добавлении победы: {e}")
        raise DatabaseError(f"Не удалось добавить победу: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при добавлении победы: {e}")
        raise DatabaseError(f"Не удалось добавить победу: {e}")

async def add_loss(user_id: int) -> bool:
    """Добавляет поражение пользователю."""
    try:
        async with async_session() as session:
            async with session.begin():
                user = await get_or_create_user(session, user_id)
                user.losses += 1

                stats = await get_or_create_stats(session)
                stats.total_losses += 1

                await session.commit()
                logger.info(f"Добавлено поражение пользователю {user_id}")
                return True

    except (SQLAlchemyError, IntegrityError) as e:
        logger.error(f"Ошибка базы данных при добавлении поражения: {e}")
        raise DatabaseError(f"Не удалось добавить поражение: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при добавлении поражения: {e}")
        raise DatabaseError(f"Не удалось добавить поражение: {e}")

async def get_stats() -> Optional[Stats]:
    """Получает общую статистику."""
    try:
        async with async_session() as session:
            stats = await session.scalar(select(Stats).where(Stats.id == 1))
            return stats
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        raise DatabaseError(f"Не удалось получить статистику: {e}")


async def get_user_count() -> int:
    """Получает количество пользователей."""
    try:
        async with async_session() as session:
            result = await session.execute(select(User.id))
            return len(result.fetchall())
    except Exception as e:
        logger.error(f"Ошибка при получении количества пользователей: {e}")
        return 0
