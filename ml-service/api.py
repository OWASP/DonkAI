import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Configured before importing routers below: that import chain instantiates
# Database() (routers -> deps -> database.py), which logs during connection
# setup - logging has to be configured before that happens.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

from rule_based_chatbot import get_chatbot
from routers import (
    auth_router,
    chat_router,
    sessions_router,
    challenges_router,
    vulnerabilities_router,
)
from routers import chat as chat_module

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    try:
        chatbot = get_chatbot()
        chat_module.set_chatbot(chatbot)
        logger.info("Rule-based chatbot initialised")
    except Exception:
        logger.exception("Chatbot init failed")
        raise

    yield

    # --- SHUTDOWN ---
    logger.info("Shutting down application...")
    chat_module.set_chatbot(None)
    logger.info("Rule-based chatbot shutdown")

app = FastAPI(
    title="DonkAI API - OWASP Top 10 LLM",
    version="2.0.0",
    description="Educational lab exposing all 10 OWASP LLM vulnerabilities.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(sessions_router)
app.include_router(challenges_router)
app.include_router(vulnerabilities_router)

# ---------------------------------------------------------------------------
# Utility endpoints
# ---------------------------------------------------------------------------

@app.get("/")
async def root():
    return {
        "message": "DonkAI API - OWASP Top 10 LLM",
        "status": "running",
        "warning": "Contains intentional security flaws for educational purposes.",
    }


@app.get("/health")
async def health_check():
    from routers.chat import _chatbot
    return {
        "status": "healthy",
        "chatbot": "ready" if _chatbot is not None else "not initialised",
        "database": "connected",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
