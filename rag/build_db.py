"""向量库建库脚本。

工程上的两点改进：
1. 不再用 `db._collection.count()` 这种私有属性——私有属性换版本就挂
2. 抓网页失败不让服务启动崩溃：断网/对方站点改版时只打警告，
   已存在的向量库照常可用
"""
import logging

from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.loader import db

logger = logging.getLogger(__name__)

URLS = [
    "https://www.gov.cn/zhengce/zhengceku/2020-11/03/content_5557118.htm",
    "https://school.jinritemai.com/doudian/web/articlev0/101835",
    "https://scjgj.quanzhou.gov.cn/xxgk/ztzl/xfts/xfjs/202501/t20250127_3136187.htm",
]


def has_documents() -> bool:
    """用公开 API 判断向量库是否已有数据。"""
    try:
        return bool(db.get(limit=1).get("ids"))
    except Exception:
        # 库读不出来（文件损坏/权限问题）就当作空，让下面的流程去重建
        logger.exception("读取向量库失败")
        return False


def build_database() -> bool:
    """建库。返回是否就绪（已存在 or 新建成功）。"""
    if has_documents():
        print("向量库已有数据，跳过加载。")
        return True

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", ".", "!", "?", ";", ",", " ", ""],
    )

    print("1. 开始载入网页...")
    try:
        docs = WebBaseLoader(URLS).load()
    except Exception:
        logger.exception("抓取政策语料失败")
        print("2. 抓取失败：服务继续启动，但政策问答会缺语料。")
        print("   网络恢复后重启服务，或把语料下载到本地再建库。")
        return False

    print("2. 开始切分...")
    chunks = text_splitter.split_documents(docs)

    print("3. 存入向量库...")
    db.add_documents(chunks)
    print(f"完成！成功存入 {len(chunks)} 个碎片。")
    return True