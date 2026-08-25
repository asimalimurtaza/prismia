from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database.postgres import init_db
from app.api.v1.router import api_v1_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise Multi-Agent AI Recruitment System Backend Framework",
    version=settings.VERSION
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Versioned API Routes
app.include_router(api_v1_router)


@app.on_event("startup")
def on_startup():
    try:
        init_db()
        print("[OK] Database tables verified and initialized.")
    except Exception as e:
        print(f"[ERROR] Database startup warning: {e}")


@app.get("/")
def root():
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs_url": "/docs"
    }