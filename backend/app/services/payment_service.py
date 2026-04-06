from datetime import datetime
from typing import Dict, Any
from ..db.init_db import load_db, save_db
from ..schema.payment import Payment

def process_payment(booking_id: str, amount: float) -> Dict[str, Any]:
    db = load_db()
    booking = next((b for b in db["bookings"] if b["booking_id"] == booking_id), None)
    if not booking:
        return {"payment_status": "failed", "error": "Booking not found"}
    if booking["status"] != "pending_payment":
        return {"payment_status": "failed", "error": f"Booking status is {booking['status']}"}

    user_id = booking["user_id"]
    payment_id = f"PAY{len(db['payments']) + 1:03d}"
    payment_status = "success" if amount != 13.37 else "failed"

    payment: Payment = {
        "payment_id": payment_id,
        "booking_id": booking_id,
        "user_id": user_id,
        "amount": amount,
        "status": payment_status,
        "timestamp": datetime.now().isoformat()
    }
    db["payments"].append(payment)
    save_db(db)
    
    return {"payment_status": payment_status, "payment_id": payment_id}
