# -*- coding: utf-8 -*-
"""数据库连接配置 —— 改这一处密码即可"""
import os

# MySQL 连接配置
# 把下面的密码改成你自己的 MySQL root 密码
DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.environ.get("MYSQL_PORT", 3306)),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "YOUR_MYSQL_PASSWORD"),  # ← 改这里/或设环境变量
    "database": "tsar_monitor",
    "charset": "utf8mb4",
}

# 原始数据目录
DATA_DIR = r"C:\Users\ASUS\Desktop\大三小学期\7.8\D3数据建模作业资料"

# Flask 配置
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True
