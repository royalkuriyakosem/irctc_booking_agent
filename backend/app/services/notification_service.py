from typing import Dict, Any

def send_notification(user_id: str, message: str) -> Dict[str, Any]:
    # Mock sending notification
    print(f"NOTIFICATION to {user_id}: {message}")
    return {"sent": True, "message": message}
