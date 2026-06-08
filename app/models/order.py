from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from datetime import datetime

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    product_id = Column(Integer, ForeignKey("products.id"))

    customer_name = Column(String, nullable=False)

    phone = Column(String)

    address = Column(String)

    quantity = Column(Integer, default=1)

    status = Column(String, default="pending")

    created_at = Column(DateTime, default=datetime.utcnow)