from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from barber.infrastructure.db.models import DialogSessionRow


class SqlDialogStore:
    """Dialog state per chat in `dialog_sessions`; every call is its own short transaction."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory

    async def load(self, channel: str, chat_id: str) -> dict[str, Any] | None:
        async with self._factory() as session:
            return await session.scalar(
                select(DialogSessionRow.state).where(
                    DialogSessionRow.channel == channel, DialogSessionRow.chat_id == chat_id
                )
            )

    async def save(self, channel: str, chat_id: str, state: dict[str, Any]) -> None:
        stmt = insert(DialogSessionRow).values(channel=channel, chat_id=chat_id, state=state)
        stmt = stmt.on_conflict_do_update(
            index_elements=["channel", "chat_id"],
            set_={"state": stmt.excluded.state, "updated_at": func.now()},
        )
        async with self._factory() as session:
            await session.execute(stmt)
            await session.commit()
