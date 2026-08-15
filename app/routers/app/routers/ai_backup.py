from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import json

from app.schemas.ai import CustomerMessage
from app.ai.openai_client import client

from app.database import get_db
from app.models.product import Product
from app.models.order import Order
from datetime import datetime

router = APIRouter()


@router.post("/ai/extract-order")
def extract_order(
    message: CustomerMessage,
    db: Session = Depends(get_db)
):

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=f"""
You are an AI sales assistant.

Extract order information from the customer's message.

Return ONLY valid JSON.

The JSON must contain exactly these fields:

{{
    "intent": "place_order",
    "product_name": "string",
    "quantity": 0,
    "customer_name": "string",
    "address": "string"
}}

If the customer is trying to place an order, use:
"intent": "place_order"

If they are not trying to place an order, use:
"intent": "other"

Customer message:
{message.message}
"""
    )

    ai_response = response.output_text

    # Remove Markdown code fences if the AI adds them
    ai_response = ai_response.replace("```json", "").replace("```", "").strip()

    try:
        order_data = json.loads(ai_response)

        # 1. Check intent FIRST
        if order_data["intent"] != "place_order":
            return {
                "message": "Customer is not placing an order.",
                "ai_order": order_data
            }

        # 2. Only orders reach this point
        product_name = order_data["product_name"].strip().lower()

        # Get all products from database
        products = db.query(Product).all()

        product = None

        # Compare AI product name with database products
        for p in products:

            db_name = p.name.strip().lower()

            # Exact match
            if product_name == db_name:
                product = p
                break

            # Singular/plural match
            if product_name.rstrip("s") == db_name.rstrip("s"):
                product = p
                break

            # Partial match
            if product_name in db_name or db_name in product_name:
                product = p
                break
        
        if product is None:
            return {
                "message": "Product not found",
                "ai_order": order_data
            }
        
        requested_quantity = int(order_data["quantity"])
        available_stock = int(product.stock_quantity)

        if requested_quantity > available_stock:
            return {
                "message": "Insufficient stock",
                "requested_quantity": requested_quantity,
                "available_stock": available_stock,
                "ai_order": order_data,
                "database_product": {
                    "id": product.id,
                    "name": product.name,
                    "price": product.price,
                    "stock": product.stock_quantity
                }
            }
        
        # Create the order
        new_order = Order(
            user_id=3,
            product_id=product.id,
            customer_name=order_data["customer_name"],
            phone="AI_ORDER",
            address=order_data["address"],
            quantity=requested_quantity
        )
        
        #Reduce the stock quantity of the product
        product.stock_quantity -= requested_quantity

        # Save everything
        db.add(new_order)
        db.commit()
        db.refresh(new_order)


        return {
            "message": "Order created successfully",
            "order": {
                "id": new_order.id,
                "product_id": new_order.product_id,
                "product_name": product.name,
                "quantity": new_order.quantity,
                "customer_name": new_order.customer_name,
                "address": new_order.address,
                "status": new_order.status,
                "stock_remaining": product.stock_quantity
            }
        }

    except json.JSONDecodeError:
        return {
            "message": "AI returned invalid JSON",
            "customer_message": message.message,
            "ai_response": ai_response
        }
    return {
        "message": "Order information extracted successfully",
        "customer_message": message.message,
        "ai_order": order_data,
        "product_found": product is not None,
        "database_product": None if product is None else {
            "id": product.id,
            "name": product.name,
            "price": product.price,
            "stock": product.stock_quantity
        }
    } 