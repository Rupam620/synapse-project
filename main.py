from fastapi import FastAPI

from app.database import Base, engine
from app.exceptions.handlers import register_exception_handlers
from app.routers import auth, menu, orders, restaurants

app = FastAPI(title="Backend API")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(menu.router)
app.include_router(orders.router)

register_exception_handlers(app)
