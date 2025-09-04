from __future__ import annotations
import time
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    create_engine, Column, Integer, String, DateTime, ForeignKey, Float, Index
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.exc import SQLAlchemyError

# Synchronous engine used inside async paths (A2)
from app import config

engine = create_engine(config.DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=False)  # Q3: no index; hot column in queries
    phone = Column(String, nullable=True)
    balance = Column(Float, default=0.0)  # M1: float for money
    created_at = Column(DateTime, default=datetime.now)  # T1: naive local time

    events = relationship("Event", back_populates="user", lazy="select")  # N+1 potential

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    kind = Column(String, nullable=False)
    payload = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)  # T1

    user = relationship("User", back_populates="events", lazy="select")

# Create DB
Base.metadata.create_all(bind=engine)

def get_session():
    return SessionLocal()

# Async facade that blocks (A2)
async def get_user_async(user_id: int) -> Optional[User]:
    # blocking I/O in async path
    with get_session() as s:
        time.sleep(0.02)
        return s.get(User, user_id)

def search_users_wrong(email: Optional[str], phone: Optional[str]) -> List[User]:
    with get_session() as s:
        # Q1: Python 'or' vs SQLAlchemy bitwise '|' causes short-circuit
        q = s.query(User).filter((User.email == email) or (User.phone == phone))
        return q.all()

def list_events_with_users_nplus1() -> list[dict]:
    rows = []
    with get_session() as s:
        evs = s.query(Event).order_by(Event.id.desc()).limit(50).all()
        for ev in evs:  # accessing ev.user triggers a lazy query per row (Q2)
            rows.append({
                "event_id": ev.id,
                "kind": ev.kind,
                "user_email": ev.user.email if ev.user else None,
                "created_at": ev.created_at.isoformat(),
            })
    return rows

def add_funds_float(user_id: int, delta: float) -> float:
    with get_session() as s:
        u = s.get(User, user_id)
        if not u: return 0.0
        u.balance = u.balance + delta  # M1: float accumulation
        s.commit()
        return u.balance

def seed_data():
    with get_session() as s:
        if not s.query(User).count():
            u1 = User(email="alice@example.com", phone="123", balance=19.99)
            u2 = User(email="bob@example.com", phone="555", balance=0.1 + 0.2)  # 0.30000000000000004
            s.add_all([u1, u2])
            s.flush()
            s.add_all([
                Event(user_id=u1.id, kind="login", payload="{}"),
                Event(user_id=u1.id, kind="error", payload="{\"code\":500}"),
                Event(user_id=u2.id, kind="signup", payload="{}"),
            ])
            s.commit()
