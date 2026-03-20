# -*- coding: utf-8 -*-
"""
Minecraft AI 助手 - 配置文件
===========================
复制此文件为 config.py 并填写你的配置

⚠️ 注意：config.py 包含敏感信息，不应提交到 GitHub！
"""

# ================= RCON 配置 =================
# Minecraft 服务器的 RCON 连接信息
RCON_IP = "127.0.0.1"      # 服务器地址
RCON_PORT = 25575           # RCON 端口（默认 25575）
RCON_PASS = "your_rcon_password"  # ⚠️ 修改为你的 RCON 密码

# ================= AI 配置 =================
# DeepSeek API 配置（仅 RAG 版需要）
DEEPSEEK_API_KEY = "sk-your-api-key-here"  # ⚠️ 修改为你的 API Key

# ================= 路径配置 =================
# 基础路径（根据你的服务器位置修改）
# Windows 示例：BASE_PATH = r"D:\minecraft_server"
# Linux 示例：BASE_PATH = "/home/ubuntu/mc"
BASE_PATH = "/path/to/your/minecraft/server"

# 日志文件路径
LOG_PATH = BASE_PATH + "/logs/latest.log"

# OP 列表路径
OPS_PATH = BASE_PATH + "/ops.json"

# 记忆文件路径（仅 RAG 版）
MEMORY_PATH = BASE_PATH + "/ai_memory.json"

# 地点数据路径（仅轻量版）
WAYPOINTS_PATH = BASE_PATH + "/waypoints.json"

# 备份脚本路径（仅轻量版，可选）
BACKUP_SCRIPT_PATH = BASE_PATH + "/backup.sh"

# ================= RAG 知识库配置（仅 RAG 版） =================
# BGE 嵌入模型路径
MODEL_PATH = BASE_PATH + "/rag/bge-small"

# FAISS 向量数据库路径
DB_PATH = BASE_PATH + "/rag/faiss_index"
