from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

from app.auth import login, login_page, logout, password_gate, validate_auth_settings
from app.api.matches import router as matches_router
from app.api.research import router as research_router
from app.api.startups import router as startups_router
from app.models.database import create_db_and_tables

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_auth_settings()
    create_db_and_tables()
    yield


app = FastAPI(title="SignalScout", description="Evidence-backed investor research", lifespan=lifespan)
app.middleware("http")(password_gate)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(startups_router)
app.include_router(research_router)
app.include_router(matches_router)


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/login", include_in_schema=False)
def show_login():
    return login_page()


@app.post("/login", include_in_schema=False)
async def submit_login(request: Request):
    return await login(request)


@app.post("/logout", include_in_schema=False)
def submit_logout():
    return logout()


@app.get("/", include_in_schema=False)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")
