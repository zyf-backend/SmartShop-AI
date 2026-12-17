from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from rag.engine import run_agent


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, description="本轮用户提问")
    history: list[ChatMessage] = Field(
        default_factory=list,
        description="当前问题之前的多轮对话，按时间顺序。用于理解'它多少钱'这类指代",
    )


router = APIRouter()


@router.post("/chat")
async def chat(req: ChatRequest):
    # 历史由调用方（前端/网关）维护；后端保持无状态，便于水平扩容
    return await run_agent(req.question, [m.model_dump() for m in req.history])