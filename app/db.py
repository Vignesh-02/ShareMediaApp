import os
from collections.abc import AsyncGenerator
import uuid

from dotenv import load_dotenv
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime
from fastapi_users.db import SQLAlchemyUserDatabase, SQLAlchemyBaseUserTableUUID
from fastapi import Depends

load_dotenv()
# Use cloud DB (e.g. Neon) when DATABASE_URL is set; otherwise local SQLite
_raw_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///testing.db")
if _raw_url.startswith("postgresql://"):
    DATABASE_URL = _raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
else:
    DATABASE_URL = _raw_url

# we cannot inherit directly from Declarative Base
class Base(DeclarativeBase):
    pass


class User(SQLAlchemyBaseUserTableUUID, Base):
    # creating a user table so that posts can be linked to a user
    posts = relationship("Post", back_populates="user")


# Datamdodel that we are gonna store in the db

# we will link it to individual users soon
class Post(Base):
    __tablename__ = "posts"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False)
    caption=Column(Text)
    url=Column(String, nullable=False)
    file_type=Column(String, nullable=False)
    file_name=Column(String, nullable=False)
    created_at = Column(DateTime,default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="posts")

# creating the database engine
engine = create_async_engine(DATABASE_URL)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)

async def create_db_and_tables():
    async with engine.begin() as conn:
        # finds all the classes that inherit from the declarative class
        # and it's going to create them inside of the database
        await conn.run_sync(Base.metadata.create_all)

# allow us to access the database and write and read from it asynchronously
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User)

