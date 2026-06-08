from pydantic import BaseModel


class OrderCreate(BaseModel):
    product_id: int
    customer_name: str
    phone: str
    address: str
    quantity: int


class OrderResponse(BaseModel):
    id: int
    product_id: int
    customer_name: str
    phone: str
    address: str
    quantity: int
    status: str

    class Config:
        from_attributes = True