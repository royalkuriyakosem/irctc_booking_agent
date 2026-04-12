from core.config import settings
from langchain_openai import ChatOpenAI
from langchain_litellm import ChatLiteLLM
from langchain_core.language_models import BaseChatModel

# Initialize ChatOpenAI if API Key is present, otherwise fallback to mock
if settings.OPENAI_API_KEY:
    llm: BaseChatModel = ChatOpenAI(
        api_key=settings.OPENAI_API_KEY, #type: ignore
        model="gpt-4.1",  # or your preferred model
        temperature=0.7
    )
elif settings.LITELLM_API_KEY:
    llm: BaseChatModel = ChatLiteLLM(
        api_key=settings.LITELLM_API_KEY,
        model="litellm_proxy/gpt-4o",  # or your preferred model
        api_base="https://llm.keyvalue.systems"
    )
else:
    raise ValueError("No valid API key found for either OpenAI or LiteLLM. Please set OPENAI_API_KEY or LITELLM_API_KEY in your environment variables.")
