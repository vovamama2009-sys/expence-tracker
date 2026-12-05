from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Boolean, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import date

import os
DB_DIR = os.environ.get("DB_DIR", "./data")
os.makedirs(DB_DIR, exist_ok=True)
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_DIR}/expense.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # income | expense
    color = Column(String(20), default="#6366f1")

    transactions = relationship("Transaction", back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(20), nullable=False)  # income | expense
    amount = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    date = Column(Date, nullable=False, default=date.today)
    comment = Column(Text, default="")

    category = relationship("Category", back_populates="transactions")


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    tax_enabled = Column(Boolean, default=False)
    tax_rate = Column(Float, default=0.13)


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed default settings
        if not db.query(Settings).first():
            db.add(Settings(tax_enabled=False, tax_rate=0.13))
            db.commit()

        # Seed default categories if empty
        if db.query(Category).count() == 0:
            defaults = [
                Category(name="Зарплата", type="income", color="#22c55e"),
                Category(name="Подработка", type="income", color="#16a34a"),
                Category(name="Продукты", type="expense", color="#ef4444"),
                Category(name="Транспорт", type="expense", color="#f97316"),
                Category(name="Жильё", type="expense", color="#eab308"),
                Category(name="Развлечения", type="expense", color="#a855f7"),
                Category(name="Здоровье", type="expense", color="#06b6d4"),
                Category(name="Другое", type="expense", color="#64748b"),
            ]
            db.add_all(defaults)
            db.commit()
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()