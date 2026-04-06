from pydantic import BaseModel
from typing import Optional

class Payment(BaseModel):
    payment_id: str
    booking_id: str
    user_id: str
    amount: float
    status: str
    timestamp: str
