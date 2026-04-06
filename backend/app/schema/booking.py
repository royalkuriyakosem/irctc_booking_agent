from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class Booking(BaseModel):
    booking_id: str
    pnr_number: str
    user_id: str
    train_id: str
    class_type: str # e.g. "Sleeper", "3AC", "2AC", "1AC"
    date: str
    slot: str # Seat number or description
    status: str
    created_at: Optional[str] = None
    payment_id: Optional[str] = None
