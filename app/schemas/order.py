from pydantic import BaseModel


class OrderCreate(BaseModel):
    product_id: int
    customer_name: str
    phone: str
    address: str
    quantity: int


class OrderStatusUpdate(BaseModel):
    status: str