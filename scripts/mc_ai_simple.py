#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minecraft AI 助手 - 轻量版
=========================
基于规则的经典 MC 助手，无需 AI API

功能:
- 地点记录与传送
- 时间控制（白天/夜晚）
- 物品清理
- 云端备份（可选）
- 权限管理（OP/普通玩家）

使用方式:
1. 复制 config/config.example.py 为 config/config.py
2. 修改配置
3. 运行：python scripts/mc_ai_simple.py
"""

import time
import os
import re
import json
import sys
import io
import subprocess
import threading

try:
    from mcrcon import MCRcon
except ImportError:
    print("❌ 缺少依赖，请执行：pip install mcrcon")
    sys.exit(1)

# --- 强制实时刷新日志 ---
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

# --- 导入配置 ---
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from config.config import (
        RCON_IP, RCON_PORT, RCON_PASS,
        BASE_PATH,
        OPS_PATH, LOG_PATH,
        WAYPOINTS_PATH, BACKUP_SCRIPT_PATH
    )
except ImportError:
    print("❌ 配置文件不存在！请复制 config/config.example.py 为 config/config.py 并填写配置")
    sys.exit(1)

# 全局变量
is_backing_up = False


# ================= 🛠️ 核心工具 =================
def execute_rcon(cmd):
    """执行 RCON 指令"""
    try:
        with MCRcon(RCON_IP, RCON_PASS, port=RCON_PORT) as mcr:
            res = mcr.command(cmd.lstrip('/'))
            return res if res else "✅"
    except Exception as e:
        print(f"RCON Error: {e}")
        return None


def send_chat(text):
    """发送聊天消息"""
    safe_txt = text.replace('"', '\\"').replace('\n', ' ')
    execute_rcon(f'tellraw @a {{"text":"[助手] {safe_txt}", "color":"gold"}}')


def is_op(player_name):
    """检查玩家是否为 OP"""
    if not os.path.exists(OPS_PATH):
        return False
    try:
        with open(OPS_PATH, 'r', encoding='utf-8') as f:
            return any(e['name'].lower() == player_name.lower() for e in json.load(f))
    except Exception:
        return False


def load_waypoints():
    """加载地点数据"""
    if not os.path.exists(WAYPOINTS_PATH):
        return {}
    try:
        with open(WAYPOINTS_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_waypoint(name, coords, dimension, creator):
    """保存地点"""
    data = load_waypoints()
    data[name] = {
        "coords": coords,
        "dim": dimension,
        "creator": creator
    }
    with open(WAYPOINTS_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def get_player_coords(player):
    """获取玩家坐标"""
    res = execute_rcon(f"data get entity {player} Pos")
    if not res:
        return None
    match = re.search(r"\[(.*?)\]", res)
    if match:
        try:
            content = match.group(1).replace("d", "").replace("f", "")
            return [float(x.strip()) for x in content.split(",")]
        except Exception:
            pass
    return None


def get_player_dimension(player):
    """获取玩家所在维度"""
    res = execute_rcon(f"data get entity {player} Dimension")
    if not res:
        return "minecraft:overworld"
    match = re.search(r'"(minecraft:\w+)"', res)
    if match:
        return match.group(1)
    return "minecraft:overworld"


# ================= 📦 备份逻辑 =================
def run_backup_task():
    """执行备份任务"""
    global is_backing_up
    try:
        if not os.path.exists(BACKUP_SCRIPT_PATH):
            send_chat(f"❌ 找不到备份脚本：{BACKUP_SCRIPT_PATH}")
            return

        send_chat("⏳ 云端备份开始...")
        result = subprocess.run(["bash", BACKUP_SCRIPT_PATH], capture_output=True, text=True)

        if result.returncode == 0:
            send_chat("✅ 备份成功！已上传至云端。")
        else:
            send_chat("❌ 备份失败，请查看后台。")
            print(f"Backup Error:\n{result.stderr}")
    except Exception as e:
        send_chat(f"❌ 异常：{e}")
    finally:
        is_backing_up = False


# ================= 🎮 功能逻辑 =================
def process_command(player, msg):
    """处理玩家指令"""
    global is_backing_up
    cmd = msg.replace("#", "").strip()
    cmd_lower = cmd.lower()
    print(f"✨ 指令 [{player}]: {cmd}")

    # --- 1. 备份 (仅 OP) ---
    if cmd_lower in ["备份", "backup", "save"]:
        if not is_op(player):
            send_chat(f"🚫 {player}，只有管理员才能执行备份。")
            return

        if is_backing_up:
            send_chat("⚠️ 备份正在进行中...")
        else:
            is_backing_up = True
            threading.Thread(target=run_backup_task).start()

    # --- 2. 记录地点 (所有人) ---
    elif cmd_lower.startswith("记录 ") or cmd_lower.startswith("savepoint "):
        try:
            name = cmd.split(" ", 1)[1].strip()
            if not name:
                return
            coords = get_player_coords(player)
            dim = get_player_dimension(player)
            if coords and dim:
                save_waypoint(name, coords, dim, player)
                dim_name = "主世界"
                if "nether" in dim:
                    dim_name = "地狱"
                elif "end" in dim:
                    dim_name = "末地"
                send_chat(f"📍 {player} 记录了 [{name}] ({dim_name})")
            else:
                send_chat("❌ 定位失败")
        except Exception as e:
            send_chat(f"❌ 错误：{e}")

    # --- 3. 传送 (所有人) ---
    elif cmd_lower.startswith("去 ") or cmd_lower.startswith("goto "):
        try:
            name = cmd.split(" ", 1)[1].strip()
            waypoints = load_waypoints()
            if name in waypoints:
                point = waypoints[name]
                x, y, z = point['coords']
                dim = point.get('dim', 'minecraft:overworld')
                execute_rcon(f"execute in {dim} run tp {player} {x} {y} {z}")
                send_chat(f"🚀 {player} 去往 [{name}]...")
            else:
                send_chat(f"❌ 没找到地点：{name}")
        except Exception:
            send_chat("❌ 格式错误")

    # --- 4. 列表 (所有人) ---
    elif cmd_lower in ["地点", "list"]:
        waypoints = load_waypoints()
        if not waypoints:
            send_chat("📂 暂无地点。输入 '记录 <名字>' 添加。")
        else:
            all_keys = list(waypoints.keys())
            total = len(all_keys)
            batch_size = 8  # 每条消息显示 8 个，防止太长被截断

            send_chat(f"📂 当前共有 {total} 个地点:")

            # 分批循环发送
            for i in range(0, total, batch_size):
                batch = all_keys[i: i + batch_size]
                send_chat(f"📄 ({i + 1}-{min(i + batch_size, total)}): {', '.join(batch)}")

    # --- 5. 删除 (OP 或 创建者) ---
    elif cmd_lower.startswith("删除 "):
        name = cmd.split(" ", 1)[1].strip()
        waypoints = load_waypoints()
        if name in waypoints:
            creator = waypoints[name].get('creator', '')
            if is_op(player) or creator.lower() == player.lower():
                del waypoints[name]
                with open(WAYPOINTS_PATH, 'w', encoding='utf-8') as f:
                    json.dump(waypoints, f, ensure_ascii=False, indent=4)
                send_chat(f"🗑️ 已删除：{name}")
            else:
                send_chat(f"🚫 你不能删除别人 ({creator}) 创建的地点。")
        else:
            send_chat(f"❌ 找不到：{name}")

    # --- 管理指令 (仅 OP) ---
    elif cmd_lower in ["白天", "day"]:
        if is_op(player):
            execute_rcon("time set day")
            send_chat("☀️  管理员将时间设为白天")
        else:
            send_chat("🚫 需要 OP 权限。")

    elif cmd_lower in ["晚上", "night"]:
        if is_op(player):
            execute_rcon("time set night")
            send_chat("🌙 管理员将时间设为夜晚")
        else:
            send_chat("🚫 需要 OP 权限。")

    elif cmd_lower in ["扫地", "clean"]:
        if is_op(player):
            execute_rcon("kill @e[type=item]")
            send_chat("🧹 垃圾已清理")
        else:
            send_chat("🚫 需要 OP 权限。")

    elif cmd_lower in ["帮助", "help"]:
        send_chat("指令：记录/去/删除 <名>, 地点，备份 (OP), 白天/晚上/扫地 (OP)")


# ================= 🚀 主循环 =================
def main():
    """主函数"""
    print("🤖 MC 助手 (轻量版) 已启动...")

    if not os.path.exists(LOG_PATH):
        print(f"❌ 找不到日志：{LOG_PATH}")
        return

    with open(LOG_PATH, "r", encoding='utf-8', errors='ignore') as f:
        f.seek(0, os.SEEK_END)
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.1)
                continue

            if "<" in line and ">" in line:
                try:
                    parts = line.split(">", 1)
                    if len(parts) < 2:
                        continue

                    player_name = parts[0].split("<")[-1].strip()
                    msg_part = parts[1].strip()

                    if player_name == "Server" or "[助手]" in msg_part:
                        continue

                    # 触发关键词
                    is_cmd = msg_part in ["白天", "晚上", "扫地", "状态", "地点", "列表", "帮助", "备份", "backup"] or \
                             msg_part.startswith("记录 ") or msg_part.startswith("savepoint ") or \
                             msg_part.startswith("去 ") or msg_part.startswith("goto ") or \
                             msg_part.startswith("删除 ")

                    if is_cmd:
                        process_command(player_name, msg_part)
                except Exception:
                    pass


if __name__ == "__main__":
    main()
