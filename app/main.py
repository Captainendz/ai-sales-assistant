from fastapi import FastAPI

# IMPORTANT: create app FIRST
app = FastAPI(title="AI Sales Assistant API")


# Routers
from app.routers.products import router as product_router
from app.routers.orders import router as order_router
from app.auth.auth import router as auth_router
from app.routers.ai import router as ai_router
from app.models.conversation import Conversation

app.include_router(product_router)
app.include_router(order_router)
app.include_router(auth_router)
app.include_router(ai_router)


# Database
from app.database import Base, engine


# Models (import BEFORE create_all)
from app.models.user import User
from app.models.product import Product
from app.models.order import Order
from app.models.message import Message


# Create tables
Base.metadata.create_all(bind=engine)


# Home route
@app.get("/")
def home():
    return {"message": "AI Sales Backend is running 🚀"}