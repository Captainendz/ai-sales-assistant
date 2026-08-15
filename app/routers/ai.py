from email import message

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import json

from app.schemas.ai import CustomerMessage
from app.ai.openai_client import client

from app.database import get_db
from app.models.product import Product
from app.models.order import Order
from app.models.conversation import Conversation
from app.auth.dependencies import get_current_user

from datetime import datetime, timedelta


router = APIRouter()

@router.post("/ai/extract-order")
def extract_order(
    message: CustomerMessage,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    # ==========================================
    # 0. CHECK FOR EXISTING CONVERSATION
    # ==========================================

    conversation = db.query(Conversation).filter(
        Conversation.user_id == current_user.id,
        Conversation.status.in_([
            "collecting_information",
            "awaiting_confirmation"
        ])
    ).order_by(
        Conversation.id.desc()
    ).first()


    # ==========================================
    # 0.1 HANDLE DUPLICATE ORDER CONFIRMATION
    # ==========================================

    if conversation and conversation.awaiting_duplicate_confirmation:

        customer_reply = message.message.strip().lower()

        print("========== DUPLICATE CONFIRMATION DEBUG ==========")
        print("Conversation ID:", conversation.id)
        print("Conversation status:", conversation.status)
        print(
            "Duplicate confirmation:",
            conversation.awaiting_duplicate_confirmation
        )
        print("Customer message:", message.message)
        print("===================================================")

        # ==========================================
        # CUSTOMER CONFIRMS DUPLICATE ORDER
        # ==========================================

        if customer_reply in [
            "yes",
            "y",
            "yeah",
            "yep",
            "yes please",
            "confirm",
            "confirmed"
        ]:

            # Find the product again
            product = db.query(Product).filter(
                Product.name == conversation.product_name
            ).first()

            if not product:

                return {
                    "message": "Sorry, I could not find the product.",
                    "confirmation": "yes",
                    "confirmation_type": "duplicate_order"
                }

            # Check stock again
            if product.stock_quantity < conversation.quantity:

                conversation.status = "cancelled"
                conversation.awaiting_duplicate_confirmation = False

                db.commit()

                return {
                    "message": (
                        f"Sorry, there is not enough stock "
                        f"for {product.name}."
                    ),
                    "confirmation": "yes",
                    "confirmation_type": "duplicate_order",
                    "available_stock": product.stock_quantity,
                    "requested_quantity": conversation.quantity
                }

            # ==========================================
            # CREATE DUPLICATE ORDER
            # ==========================================

            new_order = Order(
                user_id=current_user.id,
                product_id=product.id,
                customer_name=conversation.customer_name,
                phone=conversation.phone,
                address=conversation.address,
                quantity=conversation.quantity
            )

            # Reduce stock
            product.stock_quantity -= conversation.quantity

            # Update conversation
            conversation.status = "completed"
            conversation.awaiting_duplicate_confirmation = False

            # Save order
            db.add(new_order)

            db.commit()

            db.refresh(new_order)

            return {
                "message": "Order confirmed and created successfully.",
                "confirmation": "yes",
                "confirmation_type": "duplicate_order",
                "order": {
                    "id": new_order.id,
                    "product_id": new_order.product_id,
                    "product_name": product.name,
                    "quantity": new_order.quantity,
                    "customer_name": new_order.customer_name,
                    "phone": new_order.phone,
                    "address": new_order.address,
                    "status": new_order.status,
                    "stock_remaining": product.stock_quantity
                }
            }

        # ==========================================
        # CUSTOMER CANCELS DUPLICATE ORDER
        # ==========================================

        if customer_reply in [
            "no",
            "n",
            "no thanks",
            "nope",
            "cancel",
            "cancelled"
        ]:

            conversation.status = "cancelled"
            conversation.awaiting_duplicate_confirmation = False

            db.commit()

            return {
                "message": "Okay, I cancelled the duplicate order.",
                "confirmation": "no",
                "confirmation_type": "duplicate_order"
            }

        # ==========================================
        # UNKNOWN DUPLICATE CONFIRMATION RESPONSE
        # ==========================================

        return {
            "message": (
                "Please reply Yes to place the duplicate order "
                "or No to cancel it."
            ),
            "confirmation_required": True,
            "confirmation_type": "duplicate_order"
        }


    # ==========================================
    # 0.2 HANDLE NEW ORDER CONFIRMATION
    # ==========================================

    if (
        conversation
        and conversation.status == "awaiting_confirmation"
        and not conversation.awaiting_duplicate_confirmation
    ):
        customer_reply = message.message.strip().lower()


        # ==========================================
        # CUSTOMER CHANGES ORDER QUANTITY
        # ==========================================

        import re

        quantity_match = re.search(
            r"\b(?:make it|change it to|change to|increase it to|"
            r"reduce it to|i want|want)\s+(\d+)\b",
            customer_reply
        )

        if quantity_match:

            new_quantity = int(quantity_match.group(1))

            conversation.quantity = new_quantity
            conversation.status = "awaiting_confirmation"
            conversation.awaiting_duplicate_confirmation = False

            db.commit()
            db.refresh(conversation)

            return {
                "message": (
                    f"Okay, I've changed your order quantity to "
                    f"{new_quantity} {conversation.product_name}.\n\n"
                    f"Would you like to place this order? "
                    f"Please reply Yes or No."
                ),
                "confirmation_required": True,
                "confirmation_type": "new_order",
                "order_summary": {
                    "product_name": conversation.product_name,
                    "quantity": new_quantity,
                    "customer_name": conversation.customer_name,
                    "phone": conversation.phone,
                    "address": conversation.address
                }
            }





        print("========== NEW ORDER CONFIRMATION DEBUG ==========")
        print("Conversation ID:", conversation.id)
        print("Conversation status:", conversation.status)
        print(
            "Duplicate confirmation:",
            conversation.awaiting_duplicate_confirmation
        )
        print("Customer message:", message.message)
        print("===================================================")

        # ==========================================
        # CUSTOMER CONFIRMS NEW ORDER
        # ==========================================

        if customer_reply in [
            "yes",
            "y",
            "yeah",
            "yep",
            "yes please",
            "confirm",
            "confirmed"
        ]:

            # Find the product again
            product = db.query(Product).filter(
                Product.name == conversation.product_name
            ).first()

            if not product:

                return {
                    "message": "Sorry, I could not find the product.",
                    "confirmation": "yes",
                    "confirmation_type": "new_order"
                }

            # ==========================================
            # CHECK STOCK AGAIN
            # ==========================================

            if product.stock_quantity < conversation.quantity:

                conversation.status = "cancelled"
                conversation.awaiting_duplicate_confirmation = False

                db.commit()

                return {
                    "message": (
                        f"Sorry, there is not enough stock "
                        f"for {product.name}."
                    ),
                    "confirmation": "yes",
                    "confirmation_type": "new_order",
                    "available_stock": product.stock_quantity,
                    "requested_quantity": conversation.quantity
                }

            # ==========================================
            # CREATE NEW ORDER
            # ==========================================

            new_order = Order(
                user_id=current_user.id,
                product_id=product.id,
                customer_name=conversation.customer_name,
                phone=conversation.phone,
                address=conversation.address,
                quantity=conversation.quantity
            )

            # Reduce stock
            product.stock_quantity -= conversation.quantity

            # Mark conversation as completed
            conversation.status = "completed"

            # Make sure duplicate flag is disabled
            conversation.awaiting_duplicate_confirmation = False

            # Save everything
            db.add(new_order)

            db.commit()

            db.refresh(new_order)

            return {
                "message": "Order confirmed and created successfully.",
                "confirmation": "yes",
                "confirmation_type": "new_order",
                "order": {
                    "id": new_order.id,
                    "product_id": new_order.product_id,
                    "product_name": product.name,
                    "quantity": new_order.quantity,
                    "customer_name": new_order.customer_name,
                    "phone": new_order.phone,
                    "address": new_order.address,
                    "status": new_order.status,
                    "stock_remaining": product.stock_quantity
                }
            }

        # ==========================================
        # CUSTOMER CANCELS NEW ORDER
        # ==========================================

        if customer_reply in [
            "no",
            "n",
            "no thanks",
            "nope",
            "cancel",
            "cancelled"
        ]:

            conversation.status = "cancelled"
            conversation.awaiting_duplicate_confirmation = False

            db.commit()

            return {
                "message": "Okay, your order has been cancelled.",
                "confirmation": "no",
                "confirmation_type": "new_order"
            }

        # ==========================================
        # UNKNOWN NEW ORDER CONFIRMATION RESPONSE
        # ==========================================

        return {
            "message": (
                "Please reply Yes to confirm the order "
                "or No to cancel it."
            ),
            "confirmation_required": True,
            "confirmation_type": "new_order"
        }
    # ==========================================
    # 1. ASK AI TO UNDERSTAND THE MESSAGE
    # ==========================================

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=f"""
You are an AI sales assistant for a small business.

Your job is to understand what the customer wants.

Classify the customer's message into exactly ONE of these intents:

1. "greeting"
   The customer is greeting the assistant.

2. "price_inquiry"
   The customer wants to know the price of a product.

3. "stock_inquiry"
   The customer wants to know whether a product is available or how many are in stock.

4. "product_inquiry"
   The customer wants information about products or asks what products are available.

5. "place_order"
   The customer wants to buy/order a product.

6. "other"
   The message does not clearly belong to any of the above categories.

IMPORTANT CONVERSATION RULE:

If an existing conversation is provided below and the customer message
provides missing information such as their name, address, or phone number,
you MUST classify the message as "place_order".

For example:

Existing conversation:
Product: Swagger Auth Test
Quantity: 1
Customer name:
Address:
Phone:

Customer message:
"My name is Nuhu"

The correct intent is:
"place_order"

And the customer_name must be:
"Nuhu"

Return ONLY valid JSON.

The JSON must contain exactly these fields:

{{
    "intent": "string",
    "product_name": "string",
    "quantity": 0,
    "customer_name": "string",
    "address": "string",
    "phone": "string"
}}

Rules:

- For "greeting", use empty strings and quantity 0.
- For "price_inquiry", identify the product name if mentioned.
- For "stock_inquiry", identify the product name if mentioned.
- For "product_inquiry", identify the product name if mentioned.
- For "place_order", extract the product name, quantity, customer name, address and phone if provided.

- If an existing conversation is provided and the customer gives a new quantity,
  treat that quantity as an update to the existing order.

- For example:

  Existing conversation:
  Product: Swagger Auth Test
  Quantity: 1

  Customer message:
  "Actually make it 2."

  Return:
  intent = "place_order"
  product_name = "Swagger Auth Test"
  quantity = 2

- If the customer says "make it 2", "change it to 2",
  "I want 2 instead", "increase it to 2", or similar,
  use the new quantity.

- If the customer provides a new address, use the new address.

- If the customer provides a new phone number, use the new phone number.

- If the customer provides a new name, use the new name.

- If information is not provided, use an empty string.

- For quantity, use 0 if the customer did not specify a quantity
  and there is no quantity already stored in the existing conversation.

- Do not invent information.

Important:

- "Hi", "Hello", "Hey", "Good morning", and similar messages MUST be classified as "greeting".
- "How much is..." MUST be classified as "price_inquiry".
- "Do you have..." or "Is ... available?" MUST be classified as "stock_inquiry".
- "I want...", "I need...", "I'd like...", or similar purchasing requests MUST be classified as "place_order".
- If there is an existing unfinished order conversation, any response that provides missing order information MUST also be classified as "place_order".

Existing conversation:
- Product: {conversation.product_name if conversation else ""}
- Quantity: {conversation.quantity if conversation else 0}
- Customer name: {conversation.customer_name if conversation else ""}
- Address: {conversation.address if conversation else ""}
- Phone: {conversation.phone if conversation else ""}

Customer message:
{message.message}
"""
)

    ai_response = response.output_text

    # Remove Markdown code fences if the AI adds them
    ai_response = ai_response.replace("```json", "").replace("```", "").strip()

    # ==========================================
    # 2. CONVERT AI RESPONSE TO PYTHON DICTIONARY
    # ==========================================

    try:
        order_data = json.loads(ai_response)

    except json.JSONDecodeError:
        return {
            "message": "AI returned invalid JSON",
            "customer_message": message.message,
            "ai_response": ai_response
        }

    
    print("========== CONVERSATION DEBUG ==========")
    print("Conversation:", conversation)
    print("Conversation ID:", conversation.id if conversation else None)
    print("Status:", conversation.status if conversation else None)
    print(
        "Duplicate flag:",
        conversation.awaiting_duplicate_confirmation
        if conversation else None
    )
    print("Incoming message:", message.message)
    print("========================================")









    # ==========================================
    # 3. HANDLE GREETING
    # ==========================================

    if order_data["intent"] == "greeting":

        return {
            "message": "Hello! How can I help you today?",
            "ai_order": order_data
        }

    # ==========================================
    # 4. HANDLE OTHER
    # ==========================================

    if order_data["intent"] == "other":

        return {
            "message": "I'm sorry, I didn't quite understand that. Could you please tell me what you need help with?",
            "ai_order": order_data
        }

    # ==========================================
    # 5. GET PRODUCT NAME
    # ==========================================

    product_name = order_data["product_name"].strip().lower()

    # If we need a product but AI didn't identify one
    if not product_name:

        return {
            "message": "I couldn't identify the product you are asking about.",
            "ai_order": order_data
        }

    # ==========================================
    # 6. FIND PRODUCT IN DATABASE
    # ==========================================

    products = db.query(Product).all()

    product = None

    for p in products:

        db_name = p.name.strip().lower()

        # Exact match
        if product_name == db_name:
            product = p
            break

        # Singular / plural match
        if product_name.rstrip("s") == db_name.rstrip("s"):
            product = p
            break

        # Partial match
        if product_name in db_name or db_name in product_name:
            product = p
            break

    # Product does not exist
    if product is None:

        return {
            "message": "Product not found",
            "product_requested": order_data["product_name"],
            "ai_order": order_data
        }

    # ==========================================
    # 7. HANDLE PRICE INQUIRY
    # ==========================================

    if order_data["intent"] == "price_inquiry":

        return {
            "message": f"{product.name} costs {product.price}.",
            "product": {
                "id": product.id,
                "name": product.name,
                "price": product.price
            }
        }

    # ==========================================
    # 8. HANDLE STOCK INQUIRY
    # ==========================================

    if order_data["intent"] == "stock_inquiry":

        if product.stock_quantity > 0:

            return {
                "message": f"Yes, {product.name} is available.",
                "product": {
                    "id": product.id,
                    "name": product.name,
                    "stock": product.stock_quantity
                }
            }

        else:

            return {
                "message": f"Sorry, {product.name} is currently out of stock.",
                "product": {
                    "id": product.id,
                    "name": product.name,
                    "stock": 0
                }
            }

    # ==========================================
    # 9. HANDLE PRODUCT INQUIRY
    # ==========================================

    if order_data["intent"] == "product_inquiry":

        return {
            "message": f"Here is the information for {product.name}.",
            "product": {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "category": product.category,
                "stock": product.stock_quantity
            }
        }

    # ==========================================
    # 10. ONLY PLACE_ORDER CAN CREATE AN ORDER
    # ==========================================

    if order_data["intent"] == "place_order":

        requested_quantity = int(order_data["quantity"])
        available_stock = int(product.stock_quantity)

        # ==========================================
        # UPDATE EXISTING CONVERSATION
        # ==========================================

        if conversation:

            # Keep the current product
            conversation.product_name = product.name

            # Update quantity only if customer provided one
            if requested_quantity > 0:
                conversation.quantity = requested_quantity

            # Update customer name if provided
            if order_data.get("customer_name"):
                conversation.customer_name = order_data["customer_name"]

            # Update address if provided
            if order_data.get("address"):
                conversation.address = order_data["address"]

            # Update phone if provided
            if order_data.get("phone"):
                conversation.phone = order_data["phone"]

            db.commit()
            db.refresh(conversation)

        # ==========================================
        # CREATE NEW CONVERSATION IF NONE EXISTS
        # ==========================================

        if conversation is None:

            conversation = Conversation(
                user_id=current_user.id,
                product_name=product.name,
                quantity=requested_quantity,
                customer_name=order_data.get("customer_name", ""),
                address=order_data.get("address", ""),
                phone=order_data.get("phone", ""),
                status="collecting_information",
                awaiting_duplicate_confirmation=False
            )

            db.add(conversation)
            db.commit()
            db.refresh(conversation)

        # ==========================================
        # USE STORED CONVERSATION VALUES
        # ==========================================

        if requested_quantity <= 0:
            requested_quantity = conversation.quantity

        if not order_data.get("customer_name"):
            order_data["customer_name"] = conversation.customer_name

        if not order_data.get("address"):
            order_data["address"] = conversation.address

        if not order_data.get("phone"):
            order_data["phone"] = conversation.phone

        # ==========================================
        # CHECK QUANTITY
        # ==========================================

        if requested_quantity <= 0:

            return {
                "message": f"How many {product.name} would you like to order?",
                "ai_order": order_data
            }

        # ==========================================
        # CHECK CUSTOMER NAME
        # ==========================================

        if not order_data["customer_name"]:

            return {
                "message": "Sure! What is your name?",
                "ai_order": order_data
            }

        # ==========================================
        # CHECK ADDRESS
        # ==========================================

        if not order_data["address"]:

            return {
                "message": "What is your delivery address?",
                "ai_order": order_data
            }

        # ==========================================
        # CHECK PHONE
        # ==========================================

        phone = order_data.get("phone", "").strip()

        if not phone:

            return {
                "message": "What is your phone number?",
                "ai_order": order_data
            }

        # ==========================================
        # CHECK STOCK
        # ==========================================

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

        # ==========================================
        # CHECK FOR RECENT SIMILAR ORDER
        # ==========================================

        recent_time = datetime.utcnow() - timedelta(minutes=5)

        recent_order = db.query(Order).filter(
            Order.user_id == current_user.id,
            Order.product_id == product.id,
            Order.quantity == requested_quantity,
            Order.customer_name == order_data["customer_name"],
            Order.phone == phone,
            Order.address == order_data["address"],
            Order.created_at >= recent_time
        ).order_by(
            Order.created_at.desc()
        ).first()

        # ==========================================
        # DUPLICATE ORDER FOUND
        # ==========================================

        if recent_order:

            conversation.status = "awaiting_confirmation"
            conversation.awaiting_duplicate_confirmation = True

            db.commit()

            return {
                "message": (
                    f"You recently ordered {recent_order.quantity} "
                    f"{product.name}. "
                    f"Would you like to place another order for "
                    f"{requested_quantity} {product.name}?"
                ),
                "confirmation_required": True,
                "confirmation_type": "duplicate_order",
                "previous_order": {
                    "id": recent_order.id,
                    "quantity": recent_order.quantity,
                    "created_at": recent_order.created_at
                }
            }

        # ==========================================
        # ASK FOR FINAL ORDER CONFIRMATION
        # ==========================================

        conversation.status = "awaiting_confirmation"
        conversation.awaiting_duplicate_confirmation = False

        db.commit()

        return {
            "message": (
                f"Please confirm your order:\n\n"
                f"Product: {product.name}\n"
                f"Quantity: {requested_quantity}\n"
                f"Customer: {order_data['customer_name']}\n"
                f"Address: {order_data['address']}\n"
                f"Phone: {phone}\n"
                f"Price per item: {product.price}\n"
                f"Total: {product.price * requested_quantity}\n\n"
                f"Would you like to place this order? "
                f"Please reply Yes or No."
            ),
            "confirmation_required": True,
            "confirmation_type": "new_order",
            "order_summary": {
                "product_id": product.id,
                "product_name": product.name,
                "quantity": requested_quantity,
                "customer_name": order_data["customer_name"],
                "phone": phone,
                "address": order_data["address"],
                "price": product.price,
                "total": product.price * requested_quantity
            }
        }

    # ==========================================
    # 11. FALLBACK
    # ==========================================

    return {
        "message": "I could not determine what you want to do.",
        "ai_order": order_data
    }