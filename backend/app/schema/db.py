from typing import List, TypedDict
from .user import User
from .train import Train
from .booking import Booking
from .payment import Payment

class AvailabilityEntry(TypedDict):
    train_id: str
    date: str
    class_type: str # e.g. "3AC"
    slots: List[str]

class Database(TypedDict):
    users: List[User]
    trains: List[Train]
    bookings: List[Booking]
    payments: List[Payment]
    availability: List[AvailabilityEntry]
