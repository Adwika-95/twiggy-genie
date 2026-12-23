from fastapi import FastAPI

from app.api.restaurants import router as restaurant_router
from app.api.auth import router as auth_router
from app.api.evaluation import router as evaluation_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform using MCP.",
    version="0.2.0",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie",
        "version": "0.2.0",
    }


app.include_router(restaurant_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(evaluation_router, prefix="/api")
app.include_router(cart_router, prefix="/api")
app.include_router(orders_router, prefix="/api")