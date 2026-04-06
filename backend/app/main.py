import logging
import sys
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid
from netra import Netra

from .core.config import settings
from .core.metrics import setup_metrics, shutdown_metrics
from .db.init_db import init_db
from .agent.agent import get_response

class ChatRequest(BaseModel):
    prompt: str
    thread_id: Optional[str] = None

# Ensure the current directory is in path for relative imports if run as script
sys.path.append(os.path.dirname(__file__))

@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO)
    logging.info("Starting Booking Agent Application")
    
    # Initialize Netra
    setup_metrics()
    
    # Initialize DB
    init_db()
    logging.info("Database initialized")
    
    try:
        yield
    finally:
        logging.info("Shutting down Booking Agent Application")
        shutdown_metrics()

app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": f"Welcome to {settings.PROJECT_NAME} API"}

# In a real app, we would include routers here
# from api.booking import router as booking_router
# app.include_router(booking_router, prefix="/api/v1")

@app.post("/chat")
def chat(chat: ChatRequest, response: Response):
    try:
        thread_id = chat.thread_id or uuid.uuid4().hex
        Netra.set_session_id(thread_id)

        return {
            "response": get_response(chat.prompt, thread_id),
            "thread_id": thread_id
        }
    except Exception as e:
        logging.error(msg=e)
        response.status_code = 500
        return {
            "error": "An error occurred"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
