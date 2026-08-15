from pydantic import BaseModel


class OrderExtraction(BaseModel):
    intent: str
    product_name: str
    quantity: int
    customer_name: str
    address: str
    phone: str


class CustomerMessage(BaseModel):
    message: str