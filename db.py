import os
from pathlib import Path

import pymysql


def load_env():
    """读取项目目录下的 .env 文件（每行一条 KEY=VALUE），放进环境变量。"""
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()


def get_conn():
    password = os.environ.get("DB_PASSWORD")
    if password is None:
        raise RuntimeError(
            "未找到数据库密码：请在项目目录新建 .env 文件，"
            "写一行 DB_PASSWORD=你的密码（格式参考 .env.example）"
        )
    conn = pymysql.connect(
        host="localhost",
        user="root",
        password=password,
        database="kb_qa",
        charset="utf8mb4",
    )
    return conn
