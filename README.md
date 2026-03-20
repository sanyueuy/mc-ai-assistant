# Minecraft AI 助手

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

一个功能强大的 Minecraft 服务器 AI 助手，支持两种模式：**RAG 增强版**和**轻量版**。

## ✨ 功能特性

### 🧠 RAG 增强版 (`scripts/mc_ai_rag.py`)

基于 DeepSeek AI + RAG 知识库的智能助手：

- 🤖 **自然语言交互** - 理解玩家的自然语言指令
- 📚 **RAG 知识库** - 可查询 Minecraft Wiki、合成表等信息
- 🧠 **长期记忆** - 记住玩家偏好和历史交互
- 🌍 **世界状态感知** - 实时获取玩家位置、状态、时间等
- ⚡ **自动执行** - 自动执行 RCON 指令完成任务

### 📦 轻量版 (`scripts/mc_ai_simple.py`)

基于规则的经典助手，无需 AI API：

- 📍 **地点记录** - 记录和传送自定义地点
- 🕐 **时间控制** - 设置白天/夜晚
- 🧹 **物品清理** - 清理掉落物品
- ☁️ **云端备份** - 支持服务器备份（需配置）
- 🔐 **权限管理** - OP/普通玩家权限分离

## 🚀 快速开始

### 1. 安装依赖

```bash
# 核心依赖（两个版本都需要）
pip install -r requirements.txt

# RAG 功能依赖（仅 RAG 版需要）
pip install langchain-huggingface langchain-community faiss-cpu sentence-transformers
```

### 2. 配置

```bash
# 复制配置模板
cp config/config.example.py config/config.py

# 编辑 config/config.py，填写：
# - RCON 密码
# - DeepSeek API Key（仅 RAG 版）
# - 服务器路径
```

### 3. 准备 RAG 知识库（仅 RAG 版可选）

```bash
# 下载 BGE 嵌入模型
# 准备 Minecraft Wiki 数据并构建 FAISS 索引
```

### 4. 运行

```bash
# 运行 RAG 增强版
python scripts/mc_ai_rag.py

# 运行轻量版
python scripts/mc_ai_simple.py
```

## 📖 使用说明

### RAG 增强版

玩家在游戏中输入：
```
# 帮我建造一个小麦农场
# 农民乐事的堆肥桶怎么合成？
# 现在是什么时间？
```

AI 会：
1. 理解玩家意图
2. 查询 RAG 知识库（如果需要）
3. 执行 RCON 指令
4. 与世界状态交互

### 轻量版

| 指令 | 功能 | 权限 |
|------|------|------|
| `# 记录 <名字>` | 记录当前位置 | 所有人 |
| `# 去 <名字>` | 传送到指定地点 | 所有人 |
| `# 地点` | 查看地点列表 | 所有人 |
| `# 删除 <名字>` | 删除地点 | 创建者/OP |
| `# 白天` | 设为白天 | OP |
| `# 晚上` | 设为夜晚 | OP |
| `# 扫地` | 清理掉落物 | OP |
| `# 备份` | 执行云端备份 | OP |

## 📁 项目结构

```
mc-ai-assistant/
├── config/
│   ├── __init__.py
│   └── config.example.py    # 配置模板
├── scripts/
│   ├── __init__.py
│   ├── mc_ai_rag.py         # RAG 增强版
│   └── mc_ai_simple.py      # 轻量版
├── requirements.txt
└── README.md
```

## ⚙️ 配置说明

### 必需配置

| 配置项 | 说明 |
|--------|------|
| `RCON_IP` | Minecraft 服务器地址 |
| `RCON_PORT` | RCON 端口（默认 25575） |
| `RCON_PASS` | RCON 密码 |
| `BASE_PATH` | 服务器根目录 |

### RAG 版额外配置

| 配置项 | 说明 |
|--------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 |
| `MODEL_PATH` | BGE 嵌入模型路径 |
| `DB_PATH` | FAISS 索引路径 |

## 🔒 安全提示

- ⚠️ **不要将 `config/config.py` 提交到 Git**（已添加到 `.gitignore`）
- ⚠️ RCON 密码和 API Key 请妥善保管
- ⚠️ 建议设置 OP 权限验证

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
