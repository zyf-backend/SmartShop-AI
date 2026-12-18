"""护栏测试：验证多轮/降级/步数上限/工具容错确实生效。

特点：不依赖真实模型和网络——agent 用假的替换，向量库被 monkeypatch，
所以这套测试可以离线秒级跑完，适合提交前自检。

运行（在项目根目录）：
    python -m pytest -q tests/
"""
from types import SimpleNamespace

from fastapi.testclient import TestClient

import rag.tools as tools_mod
from main import app
from rag.engine import (
    FALLBACK_ANSWER,
    MAX_AGENT_STEPS,
    MAX_HISTORY_MESSAGES,
    build_messages,
)
import rag.engine as engine
from rag.tools import TOOL_ERROR_MESSAGE, search_store_policy

# 不用 with 语句：避免触发 lifespan 里的建库逻辑（那是集成测试的事）
client = TestClient(app)


# ---------- 替身 ----------

class FakeAgentOK:
    """记录收到的输入，返回一个固定答案。"""

    def __init__(self):
        self.seen_payloads = []
        self.seen_configs = []

    async def ainvoke(self, payload, config=None):
        self.seen_payloads.append(payload)
        self.seen_configs.append(config)
        msg = SimpleNamespace(content="可以退，七日内。", tool_calls=[])
        return {"messages": [msg]}


class FakeAgentBoom:
    """模拟模型/网络挂掉。"""

    async def ainvoke(self, payload, config=None):
        raise RuntimeError("LLM down")


# ---------- 1. 多轮 history ----------

def test_history_is_passed_to_agent(monkeypatch):
    fake = FakeAgentOK()
    monkeypatch.setattr(engine, "agent", fake)

    resp = client.post("/chat", json={
        "question": "它多少钱",
        "history": [
            {"role": "user", "content": "推荐个游戏本"},
            {"role": "assistant", "content": "推荐联想拯救者 Y9000P"},
        ],
    })

    assert resp.status_code == 200
    # 假 agent 收到的 messages = 2 条历史 + 1 条当前问题
    msgs = fake.seen_payloads[0]["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert msgs[-1]["content"] == "它多少钱"


def test_history_is_optional(monkeypatch):
    """不带 history 的老用法也应该照常工作（向后兼容）。"""
    fake = FakeAgentOK()
    monkeypatch.setattr(engine, "agent", fake)

    resp = client.post("/chat", json={"question": "退换货政策"})
    assert resp.status_code == 200
    assert len(fake.seen_payloads[0]["messages"]) == 1


def test_build_messages_filters_bad_history():
    msgs = build_messages("Q", [
        {"role": "system", "content": "非法角色应被丢弃"},
        {"role": "user", "content": "   "},          # 空内容应被丢弃
        {"role": "assistant", "content": "上轮回答"},
        {"role": "user", "content": "上轮问题"},
    ])
    assert [m["role"] for m in msgs] == ["assistant", "user", "user"]
    assert msgs[-1]["content"] == "Q"


def test_build_messages_truncates_history():
    history = [{"role": "user", "content": f"消息{i}"} for i in range(30)]
    msgs = build_messages("Q", history)
    # 历史最多保留 MAX_HISTORY_MESSAGES 条，再加当前问题
    assert len(msgs) == MAX_HISTORY_MESSAGES + 1
    assert msgs[0]["content"] == f"消息{30 - MAX_HISTORY_MESSAGES}"  # 保留的是最近几条


# ---------- 2. 异常降级 ----------

def test_agent_failure_returns_fallback_not_500(monkeypatch):
    monkeypatch.setattr(engine, "agent", FakeAgentBoom())

    resp = client.post("/chat", json={"question": "退换货政策"})

    assert resp.status_code == 200          # 关键：不是 500
    body = resp.json()
    assert body["answer"] == FALLBACK_ANSWER
    assert body["error"] is True


def test_recursion_limit_is_applied(monkeypatch):
    fake = FakeAgentOK()
    monkeypatch.setattr(engine, "agent", fake)

    client.post("/chat", json={"question": "hi"})
    assert fake.seen_configs[0]["recursion_limit"] == MAX_AGENT_STEPS


def test_empty_question_rejected():
    resp = client.post("/chat", json={"question": ""})
    assert resp.status_code == 422           # pydantic 校验挡住空问题


# ---------- 3. 工具容错 ----------

def test_vector_store_failure_returns_message(monkeypatch):
    """向量库抛异常时，工具应返回错误话术（给模型），而不是把异常抛出去。"""
    def boom(*a, **kw):
        raise RuntimeError("chroma down")
    monkeypatch.setattr(tools_mod.db, "similarity_search", boom)

    result = search_store_policy.invoke({"content": "运费谁承担"})

    assert result == TOOL_ERROR_MESSAGE


def test_vector_store_success(monkeypatch):
    fake_docs = [SimpleNamespace(page_content="第十八条 运费由消费者承担")]
    monkeypatch.setattr(tools_mod.db, "similarity_search", lambda *a, **kw: fake_docs)

    result = search_store_policy.invoke({"content": "运费谁承担"})

    assert "第十八条" in result


def test_product_search_failure_returns_message(monkeypatch):
    from rag.tools import search_products

    class BoomSession:
        def __init__(self, *a, **kw):
            raise RuntimeError("sqlite locked")

    monkeypatch.setattr(tools_mod, "Session", BoomSession)

    result = search_products.invoke({"keyword": "手机"})

    assert result == TOOL_ERROR_MESSAGE
