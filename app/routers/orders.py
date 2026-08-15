from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.order import OrderCreate, OrderStatusUpdate
from app.models.order import Order
from app.models.product import Product
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()


# CREATE ORDER
@router.post("/orders")
def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    product = db.query(Product).filter(
        Product.id == order.product_id
    ).first()


    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )
    
    if product.stock_quantity < order.quantity:
        raise HTTPException(
        status_code=400,
        detail="Insufficient stock"
    )


    product.stock_quantity -= order.quantity

    new_order = Order(
        user_id=current_user.id,
        product_id=order.product_id,
        customer_name=order.customer_name,
        phone=order.phone,
        address=order.address,
        quantity=order.quantity
    )

    db.add(new_order)

    db.commit()

    db.refresh(new_order)

    return {
        "message": "Order created successfully",
        "order": new_order
    }


# GET ALL ORDERS
@router.get("/orders")
def get_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    orders = db.query(Order).filter(
        Order.user_id == current_user.id
    ).all()

    return orders


# GET SINGLE ORDER
@router.get("/orders/{order_id}")
def get_single_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# UPDATE ORDER STATUS
@router.put("/orders/{order_id}")
def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    order.status = status_update.status

    db.commit()

    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order": order
    }