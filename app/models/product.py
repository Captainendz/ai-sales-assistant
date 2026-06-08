from sqlalchemy import Column, Integer, String, Float, ForeignKey

from app.database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    name = Column(String, nullable=False)

    description = Column(String)

    price = Column(Float, nullable=False)

    stock_quantity = Column(Integer, default=0)

    category = Column(String)

    image_url = Column(String)