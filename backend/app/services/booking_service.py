from datetime import datetime, timedelta
import random
import string
from typing import Dict, Any, List, Optional
from db.init_db import load_db, save_db
from schema.booking import Booking
from schema.user import User
from schema.train import Train

PAYMENT_HOLD_MINUTES = 15


def _normalize_text(value: Any) -> str:
    return str(value).strip().upper()


def _is_active_payment_hold(booking: Any) -> bool:
    """Pending bookings should reserve a seat only for a short hold window."""
    try:
        status = booking["status"]
        created_at = booking["created_at"]
    except (KeyError, TypeError):
        return False

    if _normalize_text(status) != "PENDING_PAYMENT":
        return False

    if not created_at:
        return False

    try:
        created_time = datetime.fromisoformat(str(created_at))
    except ValueError:
        return False

    return datetime.now() - created_time <= timedelta(minutes=PAYMENT_HOLD_MINUTES)

def generate_pnr() -> str:
    return ''.join(random.choices(string.digits, k=10))

def validate_user(user_id: str) -> Dict[str, Any]:
    db = load_db()
    user_id = user_id.strip()
    for user in db["users"]:
        if user["user_id"].strip() == user_id:
            if user.get("status") == "active":
                return {"valid": True, "user": user}
            return {"valid": False, "error": "User is inactive"}
    return {"valid": False, "error": "User not found"}

def search_trains(source: str, destination: str, date: str) -> Dict[str, Any]:
    print(f"DEBUG: search_trains called with source={source}, dest={destination}, date={date}")
    db = load_db()
    results = []
    source = source.strip().lower()
    destination = destination.strip().lower()
    for train in db["trains"]:
        if train["source"].strip().lower() == source and train["destination"].strip().lower() == destination:
            if train["status"] == "active":
                results.append(train)
    
    print(f"DEBUG: search_trains results count={len(results)}")
    if not results:
        return {"found": False, "error": f"No trains available from {source} to {destination}"}
    return {"found": True, "trains": results}

def check_seat_availability(train_id: str, class_type: str, date: str) -> Dict[str, Any]:
    print(f"DEBUG: check_seat_availability called with train_id={train_id}, class={class_type}, date={date}")
    db = load_db()
    train_id = _normalize_text(train_id)
    class_type = _normalize_text(class_type)
    date = date.strip()
    
    for av in db["availability"]:
        print(f"DEBUG: Checking av record train={av['train_id']}, date={av['date']}, class={av['class_type']}")
        if _normalize_text(av["train_id"]) == train_id and av["date"].strip() == date and _normalize_text(av["class_type"]) == class_type:
            # Check which slots are already booked
            booked_slots = [
                b["slot"] for b in db["bookings"] 
                if _normalize_text(b["train_id"]) == train_id 
                and b["date"].strip() == date 
                and _normalize_text(b["class_type"]) == class_type
                and (
                    _normalize_text(b["status"]) == "CONFIRMED"
                    or _is_active_payment_hold(b)
                )
            ]
            available_slots = [s for s in av["slots"] if s not in booked_slots]
            print(f"DEBUG: Matching record found. Available: {len(available_slots)}")
            if available_slots:
                return {"available": True, "slots": available_slots}
            else:
                return {"available": False, "error": "Seats not available"}
                
    print(f"DEBUG: No matching availability record found.")
    return {"available": False, "error": f"No availability for {class_type} on this date"}

def create_booking(user_id: str, train_id: str, class_type: str, date: str, slot: str) -> Dict[str, Any]:
    db = load_db()
    
    booking_id = f"BK{len(db['bookings']) + 1:03d}"
    pnr = generate_pnr()
    
    booking: Booking = {
        "booking_id": booking_id,
        "pnr_number": pnr,
        "user_id": user_id,
        "train_id": train_id,
        "class_type": class_type,
        "date": date,
        "slot": slot,
        "status": "pending_payment",
        "created_at": datetime.now().isoformat()
    }
    
    db["bookings"].append(booking)
    save_db(db)
    return {"booking_id": booking_id, "pnr_number": pnr, "status": "pending_payment"}

def update_booking_status(booking_id: str, status: str) -> Dict[str, Any]:
    db = load_db()
    for booking in db["bookings"]:
        if booking["booking_id"] == booking_id:
            booking["status"] = status
            save_db(db)
            return {"updated": True, "status": status}
    return {"updated": False, "error": "Booking not found"}

def cancel_booking(pnr_number: str) -> Dict[str, Any]:
    db = load_db()
    for booking in db["bookings"]:
        if booking["pnr_number"] == pnr_number:
            booking["status"] = "cancelled"
            save_db(db)
            return {"cancelled": True, "pnr": pnr_number}
    return {"cancelled": False, "error": "Booking not found"}

def update_booking(booking_id: str, **kwargs) -> Dict[str, Any]:
    db = load_db()
    for booking in db["bookings"]:
        if booking["booking_id"] == booking_id:
            for key, value in kwargs.items():
                if key in booking:
                    booking[key] = value
            save_db(db)
            return {"updated": True, "booking": booking}
    return {"updated": False, "error": "Booking not found"}
