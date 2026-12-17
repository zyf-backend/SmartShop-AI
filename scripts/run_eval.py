"""Agent 评测脚本。

用法（在项目根目录）：
    python scripts/run_eval.py

它会：
1. 读取 eval/cases.json（30 条用例：政策问答 / 商品工具 / 应拒答 / 多轮指代）
2. 逐条真实调用 rag.engine.run_agent，记录回答、耗时、调用过的工具
3. 按规则打分：
   - 政策 / 商品 / 多轮：期望关键词组全部命中（每组至少命中一个词）
   - 应拒答：回答里出现拒答信号词
   - 工具调用正确率：政策题应调 search_store_policy，商品题应调商品工具
4. 输出 eval/results.json（逐条明细）和 docs/eval-report.md（汇总报告）

注意：这是规则打分（关键词），不是 LLM-as-judge，也不是人工标注；
数字只说明"关键信息有没有说到"，不能等同于"回答质量"。报告里要如实写明。
"""
import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.engine import run_agent  # noqa: E402

CASES_PATH = ROOT / "eval" / "cases.json"
RESULTS_PATH = ROOT / "eval" / "results.json"
REPORT_PATH = ROOT / "docs" / "eval-report.md"

# 拒答信号词：回答里出现任意一个就算"承认自己不知道/查不到"
REFUSAL_MARKERS = [
    "查不到", "没有找到", "未找到", "暂无", "无法确认", "无法确定", "不确定",
    "不清楚", "没有相关", "未查询到", "没有资料", "没有这方面", "不掌握",
    "未提供", "没有提供", "没有关于", "没有该", "抱歉", "无法回答", "不知道",
]

PRODUCT_TOOLS = {"search_products", "check_product_stock", "get_product_reviews"}


def contains_any(text: str, words: list[str]) -> bool:
    low = text.lower()
    return any(w.lower() in low for w in words)


def score_case(case: dict, answer: str) -> dict:
    """返回 pass / 未命中的关键词组 / 是否拒答。"""
    if case.get("expect_refusal"):
        refused = contains_any(answer, REFUSAL_MARKERS)
        return {"pass": refused, "missing_groups": [] if refused else [["<拒答信号词>"]], "refused": refused}

    missing = [group for group in case.get("expect_keywords", []) if not contains_any(answer, group)]
    return {"pass": not missing, "missing_groups": missing, "refused": contains_any(answer, REFUSAL_MARKERS)}


def tool_correct(case: dict, tools: list[str]) -> bool | None:
    cat = case["category"]
    if cat == "policy":
        return "search_store_policy" in tools
    if cat in ("product", "multi_turn"):
        return any(t in PRODUCT_TOOLS for t in tools)
    return None  # refuse 不考核工具


async def run_all(cases: list[dict]) -> list[dict]:
    rows = []
    for i, case in enumerate(cases, 1):
        t0 = time.perf_counter()
        result = await run_agent(case["question"], case.get("history"), with_trace=True)
        latency_ms = (time.perf_counter() - t0) * 1000

        answer = result.get("answer", "")
        scored = score_case(case, answer)
        tools = result.get("tools", [])

        row = {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "answer": answer,
            "pass": scored["pass"],
            "missing_groups": scored["missing_groups"],
            "refused": scored["refused"],
            "tools": tools,
            "tool_correct": tool_correct(case, tools),
            "latency_ms": round(latency_ms),
            "error": bool(result.get("error")),
        }
        rows.append(row)
        mark = "PASS" if row["pass"] else "FAIL"
        print(f"[{i:02d}/{len(cases)}] {mark} {case['id']} ({row['latency_ms']}ms) tools={tools}")
    return rows


def summarize(rows: list[dict]) -> dict:
    cats: dict[str, list[dict]] = {}
    for r in rows:
        cats.setdefault(r["category"], []).append(r)

    def ratio(items: list[dict]) -> str:
        ok = sum(1 for x in items if x["pass"])
        return f"{ok}/{len(items)}"

    latencies = [r["latency_ms"] for r in rows]
    lat_sorted = sorted(latencies)
    p95 = lat_sorted[min(len(lat_sorted) - 1, int(len(lat_sorted) * 0.95))]

    tool_rows = [r for r in rows if r["tool_correct"] is not None]
    tool_ok = sum(1 for r in tool_rows if r["tool_correct"])

    return {
        "total": len(rows),
        "passed": sum(1 for r in rows if r["pass"]),
        "by_category": {k: ratio(v) for k, v in cats.items()},
        "errors": sum(1 for r in rows if r["error"]),
        "tool_accuracy": f"{tool_ok}/{len(tool_rows)}",
        "avg_latency_ms": round(statistics.mean(latencies)),
        "p95_latency_ms": p95,
    }


def write_report(summary: dict, rows: list[dict]) -> None:
    lines = [
        "# Agent 评测报告",
        "",
        "> 自动生成：`python scripts/run_eval.py`",
        "> 模型：`deepseek-flash`；工具：4 个 `@tool`；知识库：3 个政策网页（Chroma，27 chunks）",
        "",
        "## 汇总",
        "",
        "| 指标 | 结果 |",
        "|---|---|",
        f"| 用例总数 | {summary['total']} |",
        f"| 关键词命中（通过） | **{summary['passed']}/{summary['total']}** |",
    ]
    labels = {"policy": "政策问答（RAG）", "product": "商品/工具调用", "refuse": "应拒答", "multi_turn": "多轮指代"}
    for k, v in summary["by_category"].items():
        lines.append(f"| {labels.get(k, k)} | {v} |")
    lines += [
        f"| 工具调用正确率 | {summary['tool_accuracy']} |",
        f"| 异常兜底次数 | {summary['errors']} |",
        f"| 平均耗时 | {summary['avg_latency_ms']} ms |",
        f"| P95 耗时 | {summary['p95_latency_ms']} ms |",
        "",
        "## 逐条结果",
        "",
        "| ID | 类别 | 问题 | 结果 | 未命中的关键词组 | 调用工具 | 耗时 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        q = r["question"].replace("|", "\\|")
        miss = "" if r["pass"] else "; ".join("/".join(g) for g in r["missing_groups"])
        tools = ", ".join(r["tools"]) or "—"
        lines.append(f"| {r['id']} | {r['category']} | {q} | {'✅' if r['pass'] else '❌'} | {miss} | {tools} | {r['latency_ms']} ms |")

    lines += [
        "",
        "## 口径说明（面试被问时要主动说清）",
        "",
        "- 打分是**规则打分**：检查回答里是否出现预设关键词/拒答词，不是 LLM-as-judge，也不是人工标注。",
        "- 关键词命中 ≠ 回答完全正确；它只能说明「关键信息说到了」，且对同义改写的容忍度有限。",
        "- 应拒答题的判定词是「查不到/抱歉/无法确认…」等信号词；模型如果先检索再拒答也算通过。",
        "- 用例是按现有知识库（3 个政策网页 + 20 个商品）设计的，不代表线上任意问题的分布。",
        "- 该脚本只测对话，不测 /products、/reviews 的 CRUD。",
        "",
    ]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(CASES_PATH))
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--from-results", action="store_true",
                        help="不重新调用模型，直接用 eval/results.json 重新生成报告")
    args = parser.parse_args()

    if args.from_results:
        payload = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        write_report(payload["summary"], payload["rows"])
        print(f"已用已有结果重新生成 {REPORT_PATH}")
        return 0

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    print(f"加载 {len(cases)} 条用例，开始真实调用 agent（预计 2–4 分钟）...")
    rows = await run_all(cases)
    summary = summarize(rows)

    print("\n=== 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if not args.no_write:
        RESULTS_PATH.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        write_report(summary, rows)
        print(f"\n已写入 {RESULTS_PATH}")
        print(f"已写入 {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
