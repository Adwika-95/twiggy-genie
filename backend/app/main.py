
from fastapi import FastAPI

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform using MCP.",
    version="0.1.0",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie",
        "version": "0.1.0"
    }
