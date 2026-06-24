"""
AI 知识库助手 - 主程序入口
"""
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox

# 将当前目录加入路径，方便导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pystray
from PIL import Image, ImageDraw

from config import init_config, load_config, save_config, show_config_dialog
from ui import ChatWindow
from hotkey import HotkeyManager
from assistant import create_client, chat_completion, process_conversation


class AIAssistantApp:
    def __init__(self):
        self.config = None
        self.client = None
        self.hotkey_manager = HotkeyManager()
        self.chat_window = None
        self.tray_icon = None
        self.messages = []  # 当前对话历史
        self.running = True

    def run(self):
        """应用主入口"""
        # 初始化配置
        try:
            self.config = init_config()
        except RuntimeError as e:
            print(str(e))
            sys.exit(0)

        # 创建 DeepSeek 客户端
        self.client = create_client(self.config)

        # 测试 API 连通性（可选）
        # self.test_api()

        # 注册快捷键
        ok, msg = self.hotkey_manager.register(
            self.config.get("hotkey", "ctrl+alt+a"),
            self.show_chat_window
        )
        if not ok:
            print(msg)
            # 不退出，让用户可以从托盘打开

        # 启动托盘图标
        self.setup_tray()

        # 保持主线程运行
        print("AI 助手已启动，按快捷键或点击托盘图标打开对话窗口")
        self.tray_icon.run()

    def test_api(self):
        """简单测试 API 是否可用"""
        try:
            response = chat_completion(
                self.client,
                self.config["model"],
                [{"role": "user", "content": "你好"}],
                temperature=0.7
            )
            print(f"API 测试响应: {response[:100]}...")
        except Exception as e:
            print(f"API 测试失败: {e}")

    def show_chat_window(self):
        """显示或唤起聊天窗口"""
        if self.chat_window is None or self.chat_window.window is None or not self.chat_window.window.winfo_exists():
            self.messages = []  # 新窗口，重置对话
            self.chat_window = ChatWindow(
                self.config,
                on_send_message=self.handle_user_message,
                on_finish_conversation=self.handle_finish_conversation,
                on_close=self.on_chat_window_close
            )
            # 在独立线程运行 UI，避免阻塞托盘
            ui_thread = threading.Thread(target=self.chat_window.run, daemon=True)
            ui_thread.start()
        else:
            # 窗口已存在，提升到最前
            self.chat_window.window.after(0, self.chat_window.show)

    def handle_user_message(self, content):
        """处理用户发送的消息"""
        self.messages.append({"role": "user", "content": content})

        # 调用 DeepSeek
        response = chat_completion(
            self.client,
            self.config["model"],
            [{"role": "system", "content": "你是一位个人知识库助手，帮助用户梳理想法、记录灵感。回答简洁、有条理。"}] + self.messages,
            temperature=0.7
        )

        if response.startswith("API 调用失败"):
            return response

        self.messages.append({"role": "assistant", "content": response})
        return response

    def handle_finish_conversation(self):
        """处理结束并整理"""
        if not self.messages:
            return []

        results = process_conversation(
            self.config,
            self.messages,
            self.config["vault_path"],
            self.config["inbox_folder"]
        )

        # 清空当前对话
        self.messages = []

        return results

    def on_chat_window_close(self):
        """聊天窗口关闭回调"""
        self.chat_window = None
        self.messages = []

    def open_settings(self):
        """打开配置对话框"""
        new_config = show_config_dialog(self.config, title="修改配置")
        if new_config is not None:
            self.config = new_config
            save_config(self.config)

            # 重新注册快捷键
            self.hotkey_manager.unregister()
            ok, msg = self.hotkey_manager.register(
                self.config.get("hotkey", "ctrl+alt+a"),
                self.show_chat_window
            )
            print(msg)

            # 重新创建客户端
            self.client = create_client(self.config)

    def exit_app(self):
        """退出应用"""
        self.running = False
        self.hotkey_manager.unregister()
        if self.tray_icon:
            self.tray_icon.stop()
        sys.exit(0)

    def setup_tray(self):
        """设置系统托盘图标"""
        image = self.create_tray_image()

        menu = pystray.Menu(
            pystray.MenuItem("打开对话", lambda: self.show_chat_window()),
            pystray.MenuItem("设置", lambda: self.open_settings()),
            pystray.MenuItem("退出", lambda: self.exit_app())
        )

        self.tray_icon = pystray.Icon("ai_assistant", image, "AI 知识库助手", menu)

    def create_tray_image(self):
        """创建托盘图标"""
        width = 64
        height = 64
        image = Image.new("RGB", (width, height), "#7c3aed")
        dc = ImageDraw.Draw(image)
        # 画一个简单圆形
        dc.ellipse([8, 8, width - 8, height - 8], fill="#ffffff")
        dc.ellipse([22, 22, width - 22, height - 22], fill="#7c3aed")
        return image


if __name__ == "__main__":
    app = AIAssistantApp()
    app.run()
