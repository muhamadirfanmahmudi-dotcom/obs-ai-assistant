"""
AI 知识库助手 - Web 版本
通过浏览器访问本地服务进行对话和整理
"""
import os
import sys
import webbrowser
import threading
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, jsonify, redirect, url_for

from config import init_config, load_config, save_config, show_config_dialog
from assistant import create_client, chat_completion, process_conversation
from note_writer import write_new_note

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('app.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="web_ui/templates", static_folder="web_ui/static")

# 全局状态
client = None
config = None
messages = []


def init_app():
    """初始化应用"""
    global client, config
    config = init_config()
    client = create_client(config)
    logger.info(f"应用初始化完成，知识库路径: {config.get('vault_path')}, Inbox: {config.get('inbox_folder')}")


def get_status():
    """获取当前状态"""
    return {
        "configured": config is not None and bool(config.get("api_key")),
        "vault_path": config.get("vault_path", "") if config else "",
        "inbox_folder": config.get("inbox_folder", "") if config else "",
        "model": config.get("model", "") if config else "",
        "message_count": len(messages)
    }


@app.route("/")
def index():
    """聊天页面"""
    if config is None or not config.get("api_key"):
        return redirect(url_for("config_page"))
    return render_template("index.html")


@app.route("/config")
def config_page():
    """配置页面"""
    return render_template("config.html")


@app.route("/api/status")
def api_status():
    return jsonify(get_status())


@app.route("/api/config", methods=["GET"])
def api_get_config():
    """获取配置（隐藏 API Key）"""
    if config is None:
        return jsonify({})
    safe_config = {k: v for k, v in config.items() if k != "api_key"}
    return jsonify(safe_config)


@app.route("/api/config", methods=["POST"])
def api_save_config():
    """保存配置"""
    global config, client
    data = request.json

    new_config = {
        "vault_path": data.get("vault_path", "E:\\obs").strip(),
        "inbox_folder": data.get("inbox_folder", "00-Inbox").strip() or "00-Inbox",
        "api_key": data.get("api_key", "").strip(),
        "model": data.get("model", "deepseek-v4-flash").strip() or "deepseek-v4-flash",
        "base_url": data.get("base_url", "https://api.deepseek.com/v1").strip() or "https://api.deepseek.com/v1",
        "hotkey": data.get("hotkey", "ctrl+alt+a").strip() or "ctrl+alt+a",
        "max_existing_notes_for_context": data.get("max_existing_notes_for_context", 50),
        "language": data.get("language", "zh")
    }

    # 验证路径
    if not os.path.exists(new_config["vault_path"]):
        return jsonify({"success": False, "error": f"知识库路径不存在: {new_config['vault_path']}"})

    if not new_config["api_key"]:
        return jsonify({"success": False, "error": "API Key 不能为空"})

    config = new_config
    save_config(config)
    client = create_client(config)

    return jsonify({"success": True})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """发送消息给 AI"""
    global messages
    data = request.json
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"success": False, "error": "消息不能为空"})

    messages.append({"role": "user", "content": user_message})

    response = chat_completion(
        client,
        config["model"],
        [{"role": "system", "content": "你是一位个人知识库助手，帮助用户梳理想法、记录灵感。回答简洁、有条理。"}] + messages,
        temperature=0.7
    )

    if response.startswith("API 调用失败"):
        messages.pop()  # 移除失败的用户消息
        return jsonify({"success": False, "error": response})

    messages.append({"role": "assistant", "content": response})

    return jsonify({
        "success": True,
        "message": response,
        "message_count": len(messages)
    })


@app.route("/api/finish", methods=["POST"])
def api_finish():
    """结束对话并整理笔记"""
    global messages
    if not messages:
        return jsonify({"success": False, "error": "还没有对话内容"})

    logger.info(f"开始整理对话，当前消息数: {len(messages)}")
    logger.info(f"目标路径: {config['vault_path']}/{config['inbox_folder']}")

    results = process_conversation(
        config,
        messages,
        config["vault_path"],
        config["inbox_folder"]
    )

    # 记录结果
    for r in results:
        if "error" in r:
            logger.error(f"整理失败: {r}")
        else:
            logger.info(f"整理成功: {r.get('title')} -> {r.get('path')}")

    # 清空对话
    messages = []

    return jsonify({
        "success": True,
        "results": results
    })


@app.route("/api/test-write", methods=["POST"])
def api_test_write():
    """测试写入功能，直接写一个测试文件到 Inbox"""
    try:
        file_path = write_new_note(
            config["vault_path"],
            config["inbox_folder"],
            "写入测试",
            "这是一个测试文件，用于确认 AI 助手可以正确写入你的知识库。\n\n如果你能看到这个文件，说明写入功能正常。",
            tags=["测试"],
            related_notes=[]
        )
        logger.info(f"测试写入成功: {file_path}")
        return jsonify({
            "success": True,
            "path": file_path,
            "message": "测试文件已写入，请检查你的 Inbox 文件夹"
        })
    except Exception as e:
        logger.error(f"测试写入失败: {str(e)}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/clear", methods=["POST"])
def api_clear():
    """清空对话"""
    global messages
    messages = []
    return jsonify({"success": True})


@app.route("/api/history", methods=["GET"])
def api_history():
    """获取当前对话历史"""
    return jsonify({
        "success": True,
        "messages": messages
    })


def open_browser_delayed():
    """延迟打开浏览器"""
    import time
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    try:
        init_app()
    except RuntimeError as e:
        print(f"初始化失败: {e}")
        sys.exit(1)

    logger.info("=" * 50)
    logger.info("AI 知识库助手 Web 版已启动")
    logger.info("浏览器即将自动打开: http://127.0.0.1:5000")
    logger.info("=" * 50)

    # 自动打开浏览器
    threading.Thread(target=open_browser_delayed, daemon=True).start()

    # 启动 Flask
    app.run(host="127.0.0.1", port=5000, debug=False)
