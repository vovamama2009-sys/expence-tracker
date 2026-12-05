from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, List
from datetime import date
import os

from .database import get_db, init_db, Category, Transaction, Settings
from . import schemas

app = FastAPI(
    title="Expense Tracker API",
    description="API для учёта личных доходов и расходов",
    version="1.0.0"
)

# Init DB on startup
@app.on_event("startup")
def on_startup():
    init_db()


# ========== Health ==========
@app.get("/api/health", response_model=schemas.HealthOut, tags=["Служебные"])
def health():
    return schemas.HealthOut()


# ========== Categories ==========
@app.get("/api/categories", response_model=List[schemas.CategoryOut], tags=["Категории"])
def list_categories(
    type: Optional[str] = Query(None, pattern="^(income|expense)$"),
    db: Session = Depends(get_db)
):
    q = db.query(Category)
    if type:
        q = q.filter(Category.type == type)
    return q.order_by(Category.id).all()


@app.post("/api/categories", response_model=schemas.CategoryOut, status_code=201, tags=["Категории"])
def create_category(data: schemas.CategoryCreate, db: Session = Depends(get_db)):
    cat = Category(**data.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@app.put("/api/categories/{category_id}", response_model=schemas.CategoryOut, tags=["Категории"])
def update_category(category_id: int, data: schemas.CategoryUpdate, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(cat, k, v)
    db.commit()
    db.refresh(cat)
    return cat


@app.delete("/api/categories/{category_id}", status_code=200, tags=["Категории"])
def delete_category(category_id: int, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    # Check if used
    used = db.query(Transaction).filter(Transaction.category_id == category_id).count()
    if used > 0:
        raise HTTPException(status_code=400, detail="Нельзя удалить категорию, которая используется в транзакциях")
    db.delete(cat)
    db.commit()
    return {"detail": "Категория удалена"}


# ========== Transactions ==========
@app.get("/api/transactions", response_model=List[schemas.TransactionOut], tags=["Транзакции"])
def list_transactions(
    type: Optional[str] = Query(None, pattern="^(income|expense)$"),
    category_id: Optional[int] = None,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    q = db.query(Transaction)
    if type:
        q = q.filter(Transaction.type == type)
    if category_id:
        q = q.filter(Transaction.category_id == category_id)
    if from_date:
        q = q.filter(Transaction.date >= from_date)
    if to_date:
        q = q.filter(Transaction.date <= to_date)
    return q.order_by(Transaction.date.desc(), Transaction.id.desc()).offset(offset).limit(limit).all()


@app.post("/api/transactions", response_model=schemas.TransactionOut, status_code=201, tags=["Транзакции"])
def create_transaction(data: schemas.TransactionCreate, db: Session = Depends(get_db)):
    # Validate category exists and matches type
    cat = db.query(Category).filter(Category.id == data.category_id).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Категория не найдена")
    if cat.type != data.type:
        raise HTTPException(status_code=400, detail="Тип категории не совпадает с типом транзакции")

    tx = Transaction(**data.model_dump())
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@app.get("/api/transactions/{tx_id}", response_model=schemas.TransactionOut, tags=["Транзакции"])
def get_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")
    return tx


@app.put("/api/transactions/{tx_id}", response_model=schemas.TransactionOut, tags=["Транзакции"])
def update_transaction(tx_id: int, data: schemas.TransactionUpdate, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")

    update_data = data.model_dump(exclude_unset=True)
    if "category_id" in update_data or "type" in update_data:
        cat_id = update_data.get("category_id", tx.category_id)
        tx_type = update_data.get("type", tx.type)
        cat = db.query(Category).filter(Category.id == cat_id).first()
        if not cat:
            raise HTTPException(status_code=400, detail="Категория не найдена")
        if cat.type != tx_type:
            raise HTTPException(status_code=400, detail="Тип категории не совпадает с типом транзакции")

    for k, v in update_data.items():
        setattr(tx, k, v)
    db.commit()
    db.refresh(tx)
    return tx


@app.delete("/api/transactions/{tx_id}", status_code=200, tags=["Транзакции"])
def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")
    db.delete(tx)
    db.commit()
    return {"detail": "Транзакция удалена"}


# ========== Settings ==========
@app.get("/api/settings", response_model=schemas.SettingsOut, tags=["Настройки"])
def get_settings(db: Session = Depends(get_db)):
    s = db.query(Settings).first()
    if not s:
        s = Settings(tax_enabled=False, tax_rate=0.13)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@app.put("/api/settings", response_model=schemas.SettingsOut, tags=["Настройки"])
def update_settings(data: schemas.SettingsUpdate, db: Session = Depends(get_db)):
    s = db.query(Settings).first()
    if not s:
        s = Settings()
        db.add(s)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return s


# ========== Taxes ==========
@app.get("/api/taxes/calculate", response_model=schemas.TaxCalculateOut, tags=["Налоги"])
def calculate_tax(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    db: Session = Depends(get_db)
):
    s = db.query(Settings).first()
    if not s or not s.tax_enabled:
        return schemas.TaxCalculateOut(enabled=False, message="Расчёт налогов отключён")

    total_income = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.type == "income",
        Transaction.date >= from_date,
        Transaction.date <= to_date
    ).scalar()

    tax_amount = round(total_income * s.tax_rate, 2)

    return schemas.TaxCalculateOut(
        enabled=True,
        period={"from": str(from_date), "to": str(to_date)},
        total_income=round(total_income, 2),
        tax_rate=s.tax_rate,
        tax_amount=tax_amount
    )


# ========== Reports ==========
@app.get("/api/reports/summary", response_model=schemas.ReportSummary, tags=["Отчёты"])
def report_summary(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    db: Session = Depends(get_db)
):
    total_income = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.type == "income",
        Transaction.date >= from_date,
        Transaction.date <= to_date
    ).scalar()

    total_expense = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.type == "expense",
        Transaction.date >= from_date,
        Transaction.date <= to_date
    ).scalar()

    # By category (expenses mostly, but all)
    by_cat = db.query(
        Category.name,
        func.sum(Transaction.amount).label("amount")
    ).join(Transaction).filter(
        Transaction.date >= from_date,
        Transaction.date <= to_date
    ).group_by(Category.name).order_by(func.sum(Transaction.amount).desc()).all()

    by_category = [schemas.CategorySummary(name=r.name, amount=round(r.amount, 2)) for r in by_cat]

    # Tax info
    s = db.query(Settings).first()
    tax_info = {"enabled": False, "amount": 0.0}
    if s and s.tax_enabled:
        tax_amount = round(total_income * s.tax_rate, 2)
        tax_info = {"enabled": True, "amount": tax_amount}

    return schemas.ReportSummary(
        total_income=round(total_income, 2),
        total_expense=round(total_expense, 2),
        balance=round(total_income - total_expense, 2),
        by_category=by_category,
        tax=tax_info
    )


# ========== Static frontend ==========
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found. API is running at /docs"}