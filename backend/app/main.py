from fastapi import FastAPI

from app.api.user import router as user_router
from app.api.users import router as users_router

app = FastAPI(
    title="RealWorld API",
    version="0.1.0",
    description="Backend API for the RealWorld full-stack application.",
)
app.include_router(users_router)
app.include_router(user_router)


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
