import logging
import sys
import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Any
import uuid
from netra import Netra

from core.config import settings
from core.auto_conversation import run_auto_conversation
from core.metrics import setup_metrics, shutdown_metrics
from core.simulation import run_booking_simulation
from db.init_db import init_db
from agent.agent import get_response

class ChatRequest(BaseModel):
    prompt: str
    thread_id: Optional[str] = None


class SimulationRequest(BaseModel):
    dataset_id: str
    name: Optional[str] = None
    context: Optional[dict[str, Any]] = None
    max_concurrency: int = Field(default=5, ge=1, le=20)
    runs: int = Field(default=1, ge=1, le=20)


class AutoConversationRequest(BaseModel):
    n: int = Field(..., ge=1, le=30)
    threads: int = Field(default=3, ge=1, le=20)
    prompt: Optional[str] = None
    thread_prefix: Optional[str] = None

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
        "*"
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


@app.post("/simulate")
async def simulate(simulation: SimulationRequest, response: Response):
    try:
        if simulation.runs == 1:
            result = await asyncio.to_thread(
                run_booking_simulation,
                simulation.dataset_id,
                simulation.name,
                simulation.context,
                simulation.max_concurrency,
            )
            return {
                "runs": 1,
                "results": [result],
            }

        tasks = []
        for index in range(simulation.runs):
            run_name = simulation.name
            if run_name:
                run_name = f"{run_name}-{index + 1}"

            tasks.append(
                asyncio.to_thread(
                    run_booking_simulation,
                    simulation.dataset_id,
                    run_name,
                    simulation.context,
                    simulation.max_concurrency,
                )
            )

        results = await asyncio.gather(*tasks)
        return {
            "runs": simulation.runs,
            "results": results,
        }
    except Exception as e:
        logging.error(msg=e)
        response.status_code = 500
        return {
            "error": "An error occurred while running simulation"
        }


@app.post("/auto-conversation")
async def auto_conversation(request: AutoConversationRequest, response: Response):
    try:
        result = await asyncio.to_thread(
            run_auto_conversation,
            request.n,
            request.threads,
            request.prompt,
            request.thread_prefix,
        )
        return result
    except Exception as e:
        logging.error(msg=e)
        response.status_code = 500
        return {
            "error": "An error occurred while running auto conversation"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
