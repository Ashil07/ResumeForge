"""Runtime dependencies handed to nodes through config["configurable"]["deps"].

They are NOT part of the checkpointed state (a DB session can't be saved),
so a resumed run gets fresh dependencies.
"""

import uuid
from dataclasses import dataclass

from langchain_core.runnables import RunnableConfig
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


@dataclass
class Deps:
    sessionmaker: async_sessionmaker[AsyncSession]
    user_id: uuid.UUID


def deps_of(config: RunnableConfig) -> Deps:
    return config["configurable"]["deps"]
