from fastapi import FastAPI

app = FastAPI(
    title="RealWorld API",
    version="0.1.0",
    description="Backend API for the RealWorld full-stack application.",
)


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
