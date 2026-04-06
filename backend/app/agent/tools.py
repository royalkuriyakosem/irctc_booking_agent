from typing import Optional
from langchain.tools import tool
from netra import Netra
from ..services.booking_service import (
    validate_user as _validate_user,
    search_trains as _search_trains,
    check_seat_availability as _check_seat_availability,
    create_booking as _create_booking,
    update_booking_status as _update_booking_status,
    cancel_booking as _cancel_booking,
    update_booking as _update_booking,
)
from ..services.payment_service import process_payment as _process_payment
from ..services.notification_service import send_notification as _send_notification



@tool
def validate_user(user_id: str):
    """Validate a user's identity based on their user_id. Returns status and user details."""
    return _validate_user(user_id)


@tool
def search_trains(source: str, destination: str, date: str):
    """Search for available trains on a given route and date. Returns a list of trains."""
    return _search_trains(source, destination, date)


@tool
def check_seat_availability(train_id: str, class_type: str, date: str):
    """Check for available seat slots for a specific train, class, and date."""
    return _check_seat_availability(train_id, class_type, date)


@tool
def create_booking(user_id: str, train_id: str, class_type: str, date: str, slot: str):
    """Create a new booking in 'pending_payment' status. Returns booking_id and PNR."""
    return _create_booking(user_id, train_id, class_type, date, slot)


@tool
def process_payment(booking_id: str, amount: float):
    """Process payment for an existing booking. Returns success or failure."""
    # The payment service might need user_id, but the agent's flow says process_payment(booking_id, amount)
    # We'll assume the payment service handles retrieval or validation within it.
    # For now, we'll keep it simple to match the prompt's implied signature.
    return _process_payment(booking_id=booking_id, amount=amount)


@tool
def update_booking_status(booking_id: str, status: str):
    """Update the status of a booking (e.g., 'confirmed', 'failed', 'cancelled')."""
    return _update_booking_status(booking_id, status)


@tool
def send_notification(user_id: str, message: str):
    """Send a notification to a user."""
    return _send_notification(user_id, message)


@tool
def cancel_booking(pnr_number: str):
    """Cancel a booking using its PNR number."""
    return _cancel_booking(pnr_number)


@tool
def update_booking(booking_id: str, train_id: Optional[str] = None, date: Optional[str] = None, class_type: Optional[str] = None):
    """Update booking details for rescheduling."""
    updates = {}
    if train_id: updates["train_id"] = train_id
    if date: updates["date"] = date
    if class_type: updates["class_type"] = class_type
    return _update_booking(booking_id, **updates)
