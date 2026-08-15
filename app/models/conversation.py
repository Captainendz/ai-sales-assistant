from sqlalchemy import Column, Integer, String, Boolean

from app.database import Base


class Conversation(Base):

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, nullable=False)

    product_name = Column(String)

    quantity = Column(Integer, default=0)

    customer_name = Column(String)

    address = Column(String)

    phone = Column(String)

    status = Column(String, default="collecting_information")

    awaiting_duplicate_confirmation = Column(
        Boolean,
        default=False
    )