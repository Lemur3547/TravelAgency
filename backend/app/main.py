from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.clients import router as clients_router
from .routers.client_requests import router as client_requests_router
from .routers.destinations import router as destinations_router
from .routers.departures import router as departures_router
from .routers.auth import router as auth_router
from .routers.employees import router as employees_router
from .database import SessionLocal
from . import models
from .reference_data import ensure_reference_data
from .routers.orders import router as orders_router
from .routers.tour_operators import router as tour_operators_router
from .routers.tours import router as tours_router


BACKEND_DIR = Path(__file__).resolve().parents[1]


@asynccontextmanager
async def lifespan(app: FastAPI):
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    with SessionLocal.begin() as session:
        ensure_reference_data(session, models)
    yield


app = FastAPI(title="TravelAgency API", version="0.1.0", lifespan=lifespan)

origins = [
    "http://localhost:5173",  # Адрес вашего React-приложения на Vite
    "http://127.0.0.1:5173",  # Альтернативный локальный адрес
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,            # Разрешить запросы с этих адресов
    allow_credentials=True,           # Разрешить отправку cookies и заголовков авторизации
    allow_methods=["*"],              # Разрешить все HTTP-методы (GET, POST, PUT, DELETE и др.)
    allow_headers=["*"],              # Разрешить любые заголовки
)

app.include_router(clients_router)
app.include_router(client_requests_router)
app.include_router(destinations_router)
app.include_router(departures_router)
app.include_router(tour_operators_router)
app.include_router(tours_router)
app.include_router(orders_router)
app.include_router(auth_router)
app.include_router(employees_router)


@app.get("/api")
async def root():
    return {"message": "Hello, FastAPI!"}


@app.get("/api/health")
async def health_check():
    return {"status": "super gut!"}