import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

import database as db
import models  # noqa: F401  (import 后才会注册到 SQLModel.metadata)
from rag.build_db import build_database
from routers import chat, products, reviews

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 建表（幂等）
    SQLModel.metadata.create_all(db.engine)

    # 建向量库：失败只警告，不影响服务启动
    # 注意：这里是同步阻塞调用，放在启动阶段可接受；如果语料很大应改成后台任务
    try:
        build_database()
    except Exception:
        logging.getLogger(__name__).exception("向量库初始化异常，服务继续启动")

    yield


app = FastAPI(title="SmartShop-AI", lifespan=lifespan)

app.include_router(products.router)
app.include_router(reviews.router)
app.include_router(chat.router)


@app.get("/")
def read_root():
    return {"messages": "欢迎来到电商导购系统"}