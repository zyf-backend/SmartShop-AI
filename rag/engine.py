"""Agent 执行入口。

这里集中处理三件"工程护栏"（面试常问）：
1. **多轮上下文**：接收前端传来的历史消息，而不是每次只发当前一句
2. **步数上限**：`recursion_limit` 防止工具调用死循环
3. **异常兜底**：模型/网络挂了返回降级话术，而不是 500

另外 LLM 本身带 `timeout` 和 `max_retries`，避免一次抖动拖死请求。
"""
import logging
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from rag.tools import (
    check_product_stock,
    get_product_reviews,
    search_products,
    search_store_policy,
)

load_dotenv(override=True)

logger = logging.getLogger(__name__)

# 只保留最近 12 条历史（约 6 轮），避免上下文无限膨胀、token 成本失控
MAX_HISTORY_MESSAGES = 12
# Agent 最大步数：超过就停，防止"调工具→再调工具"死循环
MAX_AGENT_STEPS = 12
# 兜底话术：任何异常都返回它，绝不把 500 甩给用户
FALLBACK_ANSWER = "抱歉，我这边暂时出了点问题，请您稍后再试一次，或者转人工客服。"

deepseek = ChatOpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    model="deepseek-flash",
    timeout=30,        # 单次调用超时（秒）
    max_retries=2,     # 网络抖动自动重试
)

SYSTEM_PROMPT = """你是一名专业的电商金牌管家。
你可以调用工具来回答用户的问题：
1. 如果用户问商品推荐、价格、库存，请调用商品相关的工具。
2. 如果用户问退换货政策、保修规则，【必须】调用 search_store_policy 工具检索知识库，
   只依据检索到的内容回答；检索不到就明确说"暂时查不到相关政策"，
   严禁自己编造规则、赔偿标准或时效。
3. 如果工具返回"内部错误"，请如实告诉用户稍后再试，不要猜测结果。
4. 用户可能接着上文提问（比如"它多少钱"），请结合对话历史理解指代。"""


agent = create_agent(
    model=deepseek,
    tools=[search_products, check_product_stock, get_product_reviews, search_store_policy],
    system_prompt=SYSTEM_PROMPT,
)


def build_messages(question: str, history: list[dict] | None = None) -> list[dict]:
    """把历史对话 + 当前问题组装成 LangChain 的 messages 列表。"""
    messages: list[dict] = []

    for item in (history or [])[-MAX_HISTORY_MESSAGES:]:
        role = item.get("role")
        content = item.get("content")
        # 只接受合法的角色，且过滤空内容，避免把脏数据喂给模型
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": question})
    return messages


def _extract_tools(messages) -> list[str]:
    """从 agent 返回的 messages 里抽出本轮调用过的工具名（按顺序）。"""
    names: list[str] = []
    for m in messages or []:
        calls = getattr(m, "tool_calls", None)
        if calls is None and isinstance(m, dict):
            calls = m.get("tool_calls")
        for tc in calls or []:
            name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
            if name:
                names.append(name)
    return names


async def run_agent(question: str, history: list[dict] | None = None, with_trace: bool = False) -> dict:
    """执行一轮对话。永远返回 {"answer": ...}，不向上抛异常。

    with_trace=True 时额外返回 tools / steps，供评测脚本统计工具调用是否正确；
    默认关闭，保证 /chat 的响应结构和以前一致。
    """
    try:
        response = await agent.ainvoke(
            {"messages": build_messages(question, history)},
            config={"recursion_limit": MAX_AGENT_STEPS},
        )
    except Exception:
        logger.exception("agent 调用失败: question=%s", question[:100])
        return {"answer": FALLBACK_ANSWER, "error": True, "tools": []}

    try:
        messages = response["messages"]
        answer = messages[-1].content or ""
    except Exception:
        logger.exception("解析 agent 输出失败")
        return {"answer": FALLBACK_ANSWER, "error": True, "tools": []}

    if not answer.strip():
        return {"answer": FALLBACK_ANSWER, "error": True, "tools": _extract_tools(messages)}

    result = {"answer": answer}
    if with_trace:
        result["tools"] = _extract_tools(messages)
        result["steps"] = len(messages)
    return result