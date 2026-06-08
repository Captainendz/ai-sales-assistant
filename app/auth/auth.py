from fastapi import APIRouter, HTTPException, Form
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models.user import User

router = APIRouter()

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto"
)


# REGISTER
@router.post("/register")
def register(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):

    db: Session = SessionLocal()

    try:

        # Check if email already exists
        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:

            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        # Hash password
        hashed_password = pwd_context.hash(password)

        # Create user
        new_user = User(
            name=name,
            email=email,
            password_hash=hashed_password
        )

        db.add(new_user)

        db.commit()

        db.refresh(new_user)

        return {
            "message": "User registered successfully",
            "user": {
                "id": new_user.id,
                "name": new_user.name,
                "email": new_user.email
            }
        }

    except SQLAlchemyError as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# LOGIN
@router.post("/login")
def login(
    email: str = Form(...),
    password: str = Form(...)
):

    db: Session = SessionLocal()

    try:

        user = db.query(User).filter(
            User.email == email
        ).first()

        if not user:

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        valid_password = pwd_context.verify(
            password,
            user.password_hash
        )

        if not valid_password:

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        return {
            "message": "Login successful",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email
            }
        }

    except SQLAlchemyError as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )