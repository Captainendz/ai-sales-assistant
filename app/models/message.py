from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime

from app.database import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer)

    customer_phone = Column(String)

    message = Column(String)

    ai_response = Column(String)

    timestamp = Column(DateTime, default=datetime.utcnow)