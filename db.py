from datetime import datetime, date
from sqlalchemy import create_engine, ForeignKey, JSON, Text, select, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col, sessionmaker
import config

class Base(DeclarativeBase):
    id: Mapped[int] = col(primary_key=True)
    created_at: Mapped[datetime] = col(default=datetime.now)
def user_fk(): return col(ForeignKey("user.id"), index=True)
class User(Base):
    __tablename__ = "user"
    username: Mapped[str] = col(unique=True)
    password_hash: Mapped[str]
class Document(Base):
    __tablename__ = "document"
    user_id: Mapped[int] = user_fk()
    filename: Mapped[str]
    page_count: Mapped[int]
    status: Mapped[str]
class Chunk(Base):
    __tablename__ = "chunk"
    document_id: Mapped[int] = col(ForeignKey("document.id"), index=True)
    text: Mapped[str] = col(Text)
    page: Mapped[int]
    embedding: Mapped[list | None] = col(JSON, nullable=True)
class Message(Base):
    __tablename__ = "message"
    user_id: Mapped[int] = user_fk()
    document_id: Mapped[int]
    role: Mapped[str]
    content: Mapped[str] = col(Text)
class Quiz(Base):
    __tablename__ = "quiz"
    user_id: Mapped[int] = user_fk()
    title: Mapped[str]
    difficulty: Mapped[str]
    questions: Mapped[list] = col(JSON)
class Attempt(Base):
    __tablename__ = "attempt"
    user_id: Mapped[int] = user_fk()
    quiz_id: Mapped[int] = col(ForeignKey("quiz.id"))
    score: Mapped[int]
    total: Mapped[int]
class CardSet(Base):
    __tablename__ = "card_set"
    user_id: Mapped[int] = user_fk()
    title: Mapped[str]
    cards: Mapped[list] = col(JSON)
class Task(Base):
    __tablename__ = "task"
    user_id: Mapped[int] = user_fk()
    subject: Mapped[str]
    topic: Mapped[str]
    due: Mapped[date]
    done: Mapped[bool] = col(default=False)

engine = create_engine(config.DB_URL)
Session = sessionmaker(engine, expire_on_commit=False)
Base.metadata.create_all(engine)
def add(*rows):
    with Session.begin() as s: s.add_all(rows)
    return rows[0]
def rows(model, **by):
    with Session() as s: return list(s.scalars(select(model).filter_by(**by).order_by(model.id)))
def remove(model, **by):
    with Session.begin() as s: s.execute(delete(model).filter_by(**by))
