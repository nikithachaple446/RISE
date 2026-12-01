from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import ROOT_DIR, get_settings
from .database import Base, engine, SessionLocal
from .routers import auth, catalog, identify, profile, progress, research
from .seed import seed_if_empty

settings = get_settings()
FRONTEND_DIR = ROOT_DIR / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title="RISE API",
    description="Student guidance platform — Research, Identify, Skill, Evolve.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def sanitized_validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
                for error in exc.errors()
            ]
        },
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(catalog.router)
app.include_router(research.router)
app.include_router(identify.router)
app.include_router(progress.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "RISE"}


if FRONTEND_DIR.exists():
    @app.get("/")
    def index_page() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/{page_name}.html")
    def html_page(page_name: str) -> FileResponse:
        path = FRONTEND_DIR / f"{page_name}.html"
        if path.exists():
            return FileResponse(path)
        return FileResponse(FRONTEND_DIR / "index.html")

    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
