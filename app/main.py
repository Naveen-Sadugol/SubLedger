from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db import Base, engine
from app.errors import AppError
from app.routes import customers, invoices, ledger, payments, plans, subscriptions

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SubLedger", version="1.0.0")


@app.exception_handler(AppError)
def handle_app_error(_request: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


app.include_router(plans.router)
app.include_router(customers.router)
app.include_router(subscriptions.router)
app.include_router(invoices.router)
app.include_router(payments.router)
app.include_router(ledger.router)


@app.get("/health")
def health():
    return {"status": "ok"}
