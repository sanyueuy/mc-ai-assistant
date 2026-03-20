#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minecraft AI 助手 - RAG 增强版
============================
基于 DeepSeek AI + RAG 知识库的 Minecraft 服务器 AI 管家

功能:
- 自然语言交互，理解玩家指令
- RAG 知识库支持（可查询 Wiki、合成表等）
- 自动执行 RCON 指令
- 长期记忆功能
- 世界状态感知

使用方式:
1. 复制 config/config.example.py 为 config/config.py
2. 修改配置（API Key、RCON 密码等）
3. 准备 RAG 知识库（可选）
4. 运行：python scripts/mc_ai_rag.py
"""

import time
import os
import re
import json
import sys
import io
import traceback

try:
    import httpx
except ImportError:
    print("❌ 缺少依赖，请执行：pip install httpx")
    sys.exit(1)

try:
    from mcrcon import MCRcon
except ImportError:
    print("❌ 缺少依赖，请执行：pip install mcrcon")
    sys.exit(1)

try:
    from openai import OpenAI
except ImportError:
    print("❌ 缺少依赖，请执行：pip install openai")
    sys.exit(1)

# --- RAG 依赖（可选） ---
try:
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    print("⚠️  RAG 功能未启用，如需使用请执行：pip install langchain-huggingface langchain-community faiss-cpu sentence-transformers")

# --- 强制实时刷新日志 ---
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

# --- 导入配置 ---
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from config.config import (
        RCON_IP, RCON_PORT, RCON_PASS,
        DEEPSEEK_API_KEY,
        BASE_PATH,
        MODEL_PATH, DB_PATH,
        MEMORY_PATH, OPS_PATH, LOG_PATH
    )
except ImportError:
    print("❌ 配置文件不存在！请复制 config/config.example.py 为 config/config.py 并填写配置")
    sys.exit(1)

# 初始化 DeepSeek 客户端
client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")

# ================= 📚 RAG 知识库加载 =================
vector_db = None

if RAG_AVAILABLE:
    print("🚀 [System] 正在加载百科知识库 (BGE-Small)...")
    os.environ['TRANSFORMERS_OFFLINE'] = '1'

    try:
        embeddings = HuggingFaceEmbeddings(
            model_name=MODEL_PATH,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        vector_db = FAISS.load_local(DB_PATH, embeddings, allow_dangerous_deserialization=True)
        print("✅ [System] 知识库加载完毕！AI 已连接至 Minecraft 百科全书。")
    except Exception as e:
        print(f"⚠️  [System] 知识库加载失败：{e}")
else:
    print("⚠️  [System] RAG 模块未安装，将使用纯 AI 模式")


def get_rag_context(query, k=3):
    """从 RAG 知识库检索相关信息"""
    if not vector_db:
        return "（知识库未连接）"
    try:
        docs = vector_db.similarity_search(query, k=k)
        context_list = []
        for d in docs:
            src = d.metadata.get('source', 'unknown')
            content = d.page_content.replace('\n', ' ')[:300]
            context_list.append(f"[{src}] {content}")
        return "\n".join(context_list)
    except Exception:
        return "（检索出错）"


# ================= 🛠️ 工具函数 =================
def execute_rcon(cmd):
    """执行 RCON 指令"""
    try:
        with MCRcon(RCON_IP, RCON_PASS, port=RCON_PORT) as mcr:
            res = mcr.command(cmd.lstrip('/'))
            return res if res else "Success"
    except Exception as e:
        return f"Error: {e}"


def clean_mc_nbt(text):
    """清理 Minecraft NBT 数据格式"""
    if not text:
        return ""
    return re.sub(r'(\d+\.?\d*)[dfDF]', r'\1', str(text))


def clean_json_response(raw_text):
    """清洗 DeepSeek 返回的 Markdown 格式 JSON"""
    raw_text = raw_text.strip()
    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```json\s*", "", raw_text)
        raw_text = re.sub(r"\s*```$", "", raw_text)
    return raw_text


def get_player_full_status():
    """获取所有玩家的高级状态"""
    list_res = execute_rcon("list")
    players = []
    if ":" in list_res:
        players = [p.strip() for p in list_res.split(":")[-1].split(",")]

    if not players or players == ['']:
        return "当前无玩家在线。"

    daytime = execute_rcon("time query daytime")
    time_val = re.search(r'\d+', daytime).group() if re.search(r'\d+', daytime) else "0"
    is_night = int(time_val) > 13000
    world_status = f"时间:{time_val} ({'夜晚' if is_night else '白天'})"

    status_report = [f"【世界环境】{world_status}"]

    for p in players:
        hp = clean_mc_nbt(execute_rcon(f"data get entity {p} Health"))
        pos_raw = execute_rcon(f"data get entity {p} Pos")
        item_raw = execute_rcon(f"data get entity {p} SelectedItem.id")

        pos = "未知"
        if "[" in pos_raw:
            try:
                coords = [float(x) for x in pos_raw.strip("[]").split(",")]
                pos = f"{int(coords[0])}, {int(coords[1])}, {int(coords[2])}"
            except Exception:
                pass

        item = item_raw.split(":")[-1].replace('"', '') if "minecraft:" in item_raw else "空手"
        status_report.append(f"👤 玩家 [{p}] | HP:{hp} | 坐标:({pos}) | 手持:{item}")

    return "\n".join(status_report)


def is_op(player_name):
    """检查玩家是否为 OP"""
    if not os.path.exists(OPS_PATH):
        return False
    try:
        with open(OPS_PATH, 'r', encoding='utf-8') as f:
            return any(e['name'].lower() == player_name.lower() for e in json.load(f))
    except Exception:
        return False


# ================= 🧠 AI 核心循环 =================
def agent_loop(user_msg, player_name):
    """AI 决策主循环"""
    # 1. 准备数据
    status = get_player_full_status()
    print(f"🔍 [RAG] 正在为 '{user_msg}' 翻阅百科全书...")
    rag_context = get_rag_context(user_msg)

    shared_mem = {}
    if os.path.exists(MEMORY_PATH):
        try:
            with open(MEMORY_PATH, 'r', encoding='utf-8') as f:
                shared_mem = json.load(f)
        except Exception:
            pass

    print(f"\n✨ [Event] 收到指令：{player_name} >>> {user_msg}")

    # 2. 构造 PROMPT
    system_prompt = f"""
【角色设定】
你是 "Minecraft 世界意志"，一个全知全能、神秘但乐于助人的 AI 实体。你管理着这个服务器。

【核心能力 - RAG 百科】
以下是查阅到的相关知识，请基于此回答玩家（尤其是关于 Farmer's Delight 或合成表的问题）：
{rag_context}

【当前世界状态】
{status}

【长期记忆库】
{json.dumps(shared_mem, ensure_ascii=False)}

【指令要求】
你必须严格输出 JSON 格式，不要输出任何额外的闲聊文本。JSON 结构如下：
{{
    "thought": "你的思考过程。先判断是否需要用到百科知识，再决定如何行动。",
    "speak": "你想对全服玩家说的话（中文）。如果不需要说话，留空。",
    "commands": ["/weather clear", "/give ..."], // 需要执行的 RCON 指令列表，可为空
    "update_memory": {{"player_preference": "likes farming"}}, // 需要记住的关键信息，可为空
    "finish": true // 如果任务已完成，设为 true；如果需要多轮操作，设为 false
}}
"""

    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_msg}]

    # 3. 交互循环（最多 3 轮防止死循环）
    for turn in range(3):
        print(f"📡 [Network] 请求 DeepSeek API (第 {turn + 1} 轮)...")
        try:
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                response_format={'type': 'json_object'},
                temperature=0.3  # 降低随机性，提高指令准确率
            )

            # 清洗并解析 JSON
            raw_content = clean_json_response(response.choices[0].message.content)
            res = json.loads(raw_content)

            # --- 提取字段 ---
            thought = res.get("thought", "...")
            speak_text = res.get("speak", "")
            cmds = res.get("commands", [])

            print(f"🤔 [AI Thought] {thought}")

            # --- 执行说话 ---
            if speak_text:
                safe_txt = speak_text.replace('"', '\\"').replace('\n', ' ')
                print(f"💬 [Say] {safe_txt}")
                execute_rcon(f'tellraw @a {{"text":"[World] {safe_txt}", "color":"aqua"}}')

            # --- 执行指令 ---
            cmd_results = []
            if cmds:
                for c in cmds:
                    c = clean_mc_nbt(c)
                    print(f"🖥️ [CMD] {c}")
                    result = execute_rcon(c)
                    cmd_results.append(f"Cmd: {c} -> Result: {result}")

            # --- 更新记忆 ---
            if res.get("update_memory"):
                shared_mem.update(res["update_memory"])
                with open(MEMORY_PATH, 'w', encoding='utf-8') as f:
                    json.dump(shared_mem, f, ensure_ascii=False, indent=4)
                print(f"💾 [Memory] 已更新 {len(res['update_memory'])} 条记忆")

            # --- 结束判断 ---
            if res.get("finish") is True or (not cmds and speak_text):
                print("✅ [Done] 任务完成。")
                break

            # 如果没结束，把执行结果喂回给 AI
            if cmd_results:
                messages.append({"role": "assistant", "content": raw_content})
                messages.append({"role": "user", "content": f"指令执行结果：\n{'; '.join(cmd_results)}\n请继续。"})

        except Exception as e:
            print(f"❌ [Error] 发生异常：{e}")
            traceback.print_exc()
            break


def main():
    """主函数"""
    print("🌌 AI 世界意志 (Pro RAG 版) 正在监听...")

    # 首次启动自检
    if not os.path.exists(LOG_PATH):
        print(f"❌ 未找到日志文件：{LOG_PATH}，请确认 Minecraft 服务器已开启。")
        return

    with open(LOG_PATH, "r", encoding='utf-8', errors='ignore') as f:
        f.seek(0, os.path.seek_end)
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.3)
                continue

            # 监听格式：<玩家名> # 消息
            if " <" in line and "> #" in line:
                try:
                    parts = line.split("> #")
                    msg = parts[1].strip()
                    player_part = parts[0].split("<")[-1]
                    player_name = player_part.strip()

                    if is_op(player_name):
                        agent_loop(msg, player_name)
                    else:
                        print(f"🔒 忽略非 OP 玩家 {player_name} 的召唤")
                except Exception as e:
                    print(f"⚠️  解析日志行出错：{line} -> {e}")


if __name__ == "__main__":
    main()
