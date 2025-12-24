"""Модели базы данных для казино-бота."""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, mapped_column, Mapped, DeclarativeBase
from sqlalchemy import Column, Integer, String, Float, Boolean, BigInteger
import asyncio
import logging
from app.types import DatabaseError

logger = logging.getLogger(__name__)

DATABASE_URL = "sqlite+aiosqlite:///db.db"

# Настройки движка базы данных
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # Отключаем echo для production
    pool_pre_ping=True,  # Проверка соединения
    pool_recycle=3600,  # Пересоздание соединений каждый час
)

async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    pass

class User(Base):
    """Модель пользователя."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    bet_sum: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    wins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        return f"<User(id={self.id}, bet_sum={self.bet_sum}, wins={self.wins}, losses={self.losses})>"

    @property
    def total_games(self) -> int:
        """Общее количество игр."""
        return self.wins + self.losses

    @property
    def win_rate(self) -> float:
        """Процент побед."""
        if self.total_games == 0:
            return 0.0
        return round((self.wins / self.total_games) * 100, 2)

class Stats(Base):
    """Модель глобальной статистики."""
    __tablename__ = "stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    total_wins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_bets: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    def __repr__(self) -> str:
        return f"<Stats(wins={self.total_wins}, losses={self.total_losses}, bets={self.total_bets})>"

    @property
    def total_games(self) -> int:
        """Общее количество игр."""
        return self.total_wins + self.total_losses

    @property
    def win_rate(self) -> float:
        """Процент побед."""
        if self.total_games == 0:
            return 0.0
        return round((self.total_wins / self.total_games) * 100, 2)

async def init_db() -> None:
    """Инициализация базы данных."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("База данных успешно инициализирована")
    except Exception as e:
        logger.error(f"Ошибка инициализации базы данных: {e}")
        raise DatabaseError(f"Не удалось инициализировать базу данных: {e}")


async def close_db() -> None:
    """Закрытие соединения с базой данных."""
    try:
        await engine.dispose()
        logger.info("Соединение с базой данных закрыто")
    except Exception as e:
        logger.error(f"Ошибка при закрытии соединения с базой данных: {e}")


def get_session() -> AsyncSession:
    """Получение сессии базы данных."""
    return async_session()


if __name__ == "__main__":
    asyncio.run(init_db())