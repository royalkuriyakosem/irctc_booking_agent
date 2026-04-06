from app.core.config import settings
from langchain_openai import ChatOpenAI

# Initialize ChatOpenAI if API Key is present, otherwise fallback to mock
if settings.OPENAI_API_KEY:
    llm = ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        model="gpt-4o",  # or your preferred model
        temperature=0.7
    )
else:
    # Minimal mock for local development without keys
    class MockLLM:
        def invoke(self, messages):
            first_msg = messages[-1]["content"] if isinstance(messages[-1], dict) else messages[-1].content
            return type("Response", (), {"content": f"Mock Response to: {first_msg}"})()

    llm = MockLLM()
