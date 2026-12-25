
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.restaurants import router as restaurant_router
from app.api.auth import router as auth_router
from app.api.evaluation import router as evaluation_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.chat import router as chat_router

from app.mcp.server import mcp_app, mcp_server


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the MCP Streamable HTTP session manager.
    async with mcp_server.session_manager.run():
        yield
    # MCP session manager shuts down automatically here.


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform using MCP.",
    version="0.3.0",
    lifespan=lifespan,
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
        "version": "0.3.0",
    }


app.include_router(restaurant_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(evaluation_router, prefix="/api")
app.include_router(cart_router, prefix="/api")
app.include_router(orders_router, prefix="/api")
app.include_router(chat_router, prefix="/api")

# MCP Streamable HTTP endpoint
app.mount("/mcp", mcp_app)
