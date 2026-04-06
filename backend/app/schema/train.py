from pydantic import BaseModel

class Train(BaseModel):
    train_id: str
    name: str # e.g. "Express 101"
    source: str
    destination: str
    departure_time: str
    arrival_time: str
    price: float
    status: str
