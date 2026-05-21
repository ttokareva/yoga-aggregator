from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from app.api.routes import router
from app.config import settings
from app.db.seed import seed
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # seed только при пустой БД — иначе каждый рестарт API тормозит старт
    from app.db.models import City
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        if db.query(City).count() == 0:
            seed()
    finally:
        db.close()
    yield


app = FastAPI(
    title="Йога рядом API",
    description="Агрегатор йога-занятий для путешественников",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(admin_router)
