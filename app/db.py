from collections.abc import AsyncGenerator
import uuid
from fastapi import Depends
from sqlalchemy import Column, String,Text,DateTime,ForeignKey
from sqlalchemy.orm import DeclarativeBase,relationship
import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker 
from fastapi_users.db import SQLAlchemyBaseUserTable, SQLAlchemyUserDatabase
# DATABASE_URL = "postgresql+asyncpg://postgres:password@localhost:5432/fastapi_db"
DATABASE_URL = "sqlite+aiosqlite:///./test.db"

class Base(DeclarativeBase):
    pass 


class User(SQLAlchemyBaseUserTable, Base):
   __tablename__ = "user"
   id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
   posts = relationship("Post", back_populates="user")

class Post(Base):
    __tablename__="posts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"),nullable=False)
    caption = Column(Text)
    url = Column(String,nullable=False)
    file_type = Column(String,nullable=False)
    file_name = Column(String,nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="posts")

    def __repr__(self):
        return f"Post(id={self.id}, caption={self.caption}, url={self.url}, file_type={self.file_type}, file_name={self.file_name}, created_at={self.created_at})"

engine = create_async_engine(DATABASE_URL, echo=True)
async_session_maker = async_sessionmaker(bind=engine, expire_on_commit=False)


#this function will create the database and tables if they do not exist and have it run at the start of the application
async def craete_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all) 

#this function will be used to get a database session for each request and will be used as a dependency in the routes that need to interact with the database
#access from database and let us use it in our routes and then close the session after the request is done
async def get_async_session() -> AsyncGenerator[AsyncSession, None ]:
    async with async_session_maker() as session:
        yield session      

async def get_user_db(session: AsyncSession=Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User)    