from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.schemas.product import ProductCreate
from app.models.product import Product

from app.auth.dependencies import get_current_user
from app.models.user import User


router = APIRouter()


# CREATE PRODUCT
@router.post("/products")
def create_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:

        new_product = Product(
            user_id=current_user.id,
            name=product.name,
            description=product.description,
            price=product.price,
            stock_quantity=product.stock_quantity,
            category=product.category,
            image_url=product.image_url
        )

        db.add(new_product)

        db.commit()

        db.refresh(new_product)

        return {
            "message": "Product created successfully",
            "product": {
                "id": new_product.id,
                "name": new_product.name,
                "description": new_product.description,
                "price": float(new_product.price),
                "stock_quantity": new_product.stock_quantity,
                "category": new_product.category,
                "image_url": new_product.image_url,
                "owner_id": current_user.id
            }
        }

    except SQLAlchemyError as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# GET ALL PRODUCTS
@router.get("/products")
def get_products(
    db: Session = Depends(get_db)
):

    products = db.query(Product).all()

    return products


# GET SINGLE PRODUCT
@router.get("/products/{product_id}")
def get_single_product(
    product_id: int,
    db: Session = Depends(get_db)
):

    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# UPDATE PRODUCT
@router.put("/products/{product_id}")
def update_product(
    product_id: int,
    updated_product: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # SECURITY CHECK
    if product.user_id != current_user.id:

        raise HTTPException(
            status_code=403,
            detail="You are not allowed to edit this product"
        )

    product.name = updated_product.name
    product.description = updated_product.description
    product.price = updated_product.price
    product.stock_quantity = updated_product.stock_quantity
    product.category = updated_product.category
    product.image_url = updated_product.image_url

    db.commit()

    db.refresh(product)

    return {
        "message": "Product updated successfully",
        "product": product
    }


# DELETE PRODUCT
@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # SECURITY CHECK
    if product.user_id != current_user.id:

        raise HTTPException(
            status_code=403,
            detail="You are not allowed to delete this product"
        )

    db.delete(product)

    db.commit()

    return {
        "message": "Product deleted successfully",
        "deleted_product_id": product_id
    }