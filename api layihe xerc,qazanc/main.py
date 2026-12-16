import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from database import init_db
from middleware import TimingLoggingMiddleware
from routers import stats, transactions, users

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # expenses.db və cədvəllər avtomatik yaranır
    yield


app = FastAPI(
    title="Xərc İzləyicisi API",
    description="Token autentifikasiyası ilə şəxsi gəlir/xərc izləmə xidməti.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(TimingLoggingMiddleware)

app.include_router(users.router)
app.include_router(transactions.router)
app.include_router(stats.router)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", reload=True)
