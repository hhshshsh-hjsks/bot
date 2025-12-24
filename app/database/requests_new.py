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

from typing import Optional, List
import logging
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.database.models import User, async_session, Stats
from app.types import DatabaseError, UserId
from app.validators import UserValidator

logger = logging.getLogger(__name__)

async def get_all_users() -> List[User]:
    try:
        async with async_session() as session:
            result = await session.execute(select(User))
            users = result.scalars().all()
            return list(users)
    except Exception as e:
        logger.error(f"Ошибка при получении всех пользователей: {e}")
        raise DatabaseError(f"Не удалось получить список пользователей: {e}")

async def get_top_users(limit: int = 10) -> List[User]:
    try:
        async with async_session() as session:
            result = await session.execute(
                select(User).order_by(User.bet_sum.desc()).limit(limit)
            )
            users = result.scalars().all()
            return list(users)
    except Exception as e:
        logger.error(f"Ошибка при получении топ пользователей: {e}")
        raise DatabaseError(f"Не удалось получить топ пользователей: {e}")

async def get_users_by_wins(limit: int = 10) -> List[User]:
    try:
        async with async_session() as session:
            result = await session.execute(
                select(User).order_by(User.wins.desc()).limit(limit)
            )
            users = result.scalars().all()
            return list(users)
    except Exception as e:
        logger.error(f"Ошибка при получении пользователей по победам: {e}")
        raise DatabaseError(f"Не удалось получить пользователей по победам: {e}")

async def search_user(user_id: int) -> Optional[User]:
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)
        async with async_session() as session:
            user = await session.scalar(
                select(User).where(User.id == validated_user_id)
            )
            return user
    except Exception as e:
        logger.error(f"Ошибка при поиске пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось найти пользователя: {e}")

async def reset_user_stats(user_id: int) -> bool:
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)
        async with async_session() as session:
            async with session.begin():
                user = await session.scalar(
                    select(User).where(User.id == validated_user_id)
                )
                if user:
                    user.bet_sum = 0.0
                    user.wins = 0
                    user.losses = 0
                    await session.commit()
                    logger.info(f"Статистика пользователя {validated_user_id} сброшена")
                    return True
                return False
    except Exception as e:
        logger.error(f"Ошибка при сбросе статистики пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось сбросить статистику пользователя: {e}")

async def delete_user(user_id: int) -> bool:
    try:
        validated_user_id = UserValidator.validate_user_id(user_id)
        async with async_session() as session:
            async with session.begin():
                user = await session.scalar(
                    select(User).where(User.id == validated_user_id)
                )
                if user:
                    await session.delete(user)
                    await session.commit()
                    logger.info(f"Пользователь {validated_user_id} удален")
                    return True
                return False
    except Exception as e:
        logger.error(f"Ошибка при удалении пользователя {user_id}: {e}")
        raise DatabaseError(f"Не удалось удалить пользователя: {e}")

async def get_inactive_users(min_bet_sum: float = 0.0) -> List[User]:
    try:
        async with async_session() as session:
            result = await session.execute(
                select(User).where(User.bet_sum <= min_bet_sum)
            )
            users = result.scalars().all()
            return list(users)
    except Exception as e:
        logger.error(f"Ошибка при получении неактивных пользователей: {e}")
        raise DatabaseError(f"Не удалось получить неактивных пользователей: {e}")

async def get_stats_extended() -> dict:
    try:
        async with async_session() as session:
            all_users = await session.execute(select(User))
            users_list = all_users.scalars().all()

            total_users = len(users_list)
            active_users = len([u for u in users_list if u.bet_sum > 0])
            avg_bet = sum(u.bet_sum for u in users_list) / total_users if total_users > 0 else 0
            top_better = max(users_list, key=lambda u: u.bet_sum) if users_list else None

            stats = await session.scalar(select(Stats).where(Stats.id == 1))

            return {
                'total_users': total_users,
                'active_users': active_users,
                'inactive_users': total_users - active_users,
                'average_bet': avg_bet,
                'top_better_id': top_better.id if top_better else None,
                'top_bet_amount': top_better.bet_sum if top_better else 0,
                'global_stats': stats
            }
    except Exception as e:
        logger.error(f"Ошибка при получении расширенной статистики: {e}")
        raise DatabaseError(f"Не удалось получить расширенную статистику: {e}")