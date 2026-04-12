from netra import Netra
from netra.instrumentation.instruments import InstrumentSet
from core.config import settings


def setup_metrics():
    Netra.init(
        app_name=settings.PROJECT_NAME,
        environment=settings.ENVIRONMENT,
        headers=f"x-api-key={settings.NETRA_API_KEY}",
        debug_mode=True,
        block_instruments={
            InstrumentSet.FASTAPI,
            # InstrumentSet.LANGCHAIN,
            InstrumentSet.HTTPX,
            # InstrumentSet.OPENAI
        },
    )


def shutdown_metrics():
    Netra.shutdown()
