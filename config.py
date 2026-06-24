"""
配置管理模块
支持首次运行弹窗配置，配置保存到 config.json
"""
import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog


CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "vault_path": "E:\\obs",
    "inbox_folder": "00-Inbox",
    "api_key": "",
    "model": "deepseek-v4-flash",
    "base_url": "https://api.deepseek.com/v1",
    "hotkey": "ctrl+alt+a",
    "max_existing_notes_for_context": 50,
    "language": "zh"
}


def load_config():
    """加载配置，如果不存在返回默认配置"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
            # 补齐缺失的默认配置
            for key, value in DEFAULT_CONFIG.items():
                if key not in config:
                    config[key] = value
            return config
        except Exception as e:
            print(f"加载配置失败: {e}，使用默认配置")
            return DEFAULT_CONFIG.copy()
    return DEFAULT_CONFIG.copy()


def save_config(config):
    """保存配置到文件"""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def ensure_vault_path(path):
    """确保知识库路径存在"""
    if not os.path.exists(path):
        return False, f"路径不存在: {path}"
    if not os.path.isdir(path):
        return False, f"不是目录: {path}"
    return True, "ok"


def show_config_dialog(config=None, title="配置 AI 助手"):
    """
    显示配置对话框
    返回新的配置字典，如果用户取消则返回 None
    """
    if config is None:
        config = DEFAULT_CONFIG.copy()

    result = {"config": None}

    root = tk.Tk()
    root.title(title)
    root.geometry("520x420")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    # 居中显示
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (520 // 2)
    y = (root.winfo_screenheight() // 2) - (420 // 2)
    root.geometry(f"+{x}+{y}")

    frame = ttk.Frame(root, padding="20")
    frame.pack(fill=tk.BOTH, expand=True)

    # 知识库路径
    ttk.Label(frame, text="知识库路径:").grid(row=0, column=0, sticky=tk.W, pady=5)
    vault_var = tk.StringVar(value=config.get("vault_path", ""))
    vault_entry = ttk.Entry(frame, textvariable=vault_var, width=40)
    vault_entry.grid(row=0, column=1, pady=5, padx=5)

    def browse_vault():
        path = filedialog.askdirectory(title="选择 Obsidian 知识库")
        if path:
            vault_var.set(path)

    ttk.Button(frame, text="浏览...", command=browse_vault).grid(row=0, column=2, pady=5)

    # Inbox 文件夹
    ttk.Label(frame, text="Inbox 文件夹名:").grid(row=1, column=0, sticky=tk.W, pady=5)
    inbox_var = tk.StringVar(value=config.get("inbox_folder", "00-Inbox"))
    ttk.Entry(frame, textvariable=inbox_var, width=40).grid(row=1, column=1, pady=5, padx=5)
    ttk.Label(frame, text="(相对知识库路径)").grid(row=1, column=2, sticky=tk.W, pady=5)

    # API Key
    ttk.Label(frame, text="DeepSeek API Key:").grid(row=2, column=0, sticky=tk.W, pady=5)
    key_var = tk.StringVar(value=config.get("api_key", ""))
    key_entry = ttk.Entry(frame, textvariable=key_var, width=40, show="*")
    key_entry.grid(row=2, column=1, pady=5, padx=5)

    # 模型
    ttk.Label(frame, text="模型名:").grid(row=3, column=0, sticky=tk.W, pady=5)
    model_var = tk.StringVar(value=config.get("model", "deepseek-v4-flash"))
    ttk.Entry(frame, textvariable=model_var, width=40).grid(row=3, column=1, pady=5, padx=5)

    # Base URL
    ttk.Label(frame, text="API Base URL:").grid(row=4, column=0, sticky=tk.W, pady=5)
    base_url_var = tk.StringVar(value=config.get("base_url", "https://api.deepseek.com/v1"))
    ttk.Entry(frame, textvariable=base_url_var, width=40).grid(row=4, column=1, pady=5, padx=5)

    # 快捷键
    ttk.Label(frame, text="唤起快捷键:").grid(row=5, column=0, sticky=tk.W, pady=5)
    hotkey_var = tk.StringVar(value=config.get("hotkey", "ctrl+alt+a"))
    ttk.Entry(frame, textvariable=hotkey_var, width=40).grid(row=5, column=1, pady=5, padx=5)

    # 说明文字
    info_text = """
提示：
1. 知识库路径选择你的 Obsidian Vault 根目录
2. API Key 仅保存在本地 config.json，不会上传
3. 快捷键格式示例: ctrl+alt+a, ctrl+shift+space
    """
    ttk.Label(frame, text=info_text, justify=tk.LEFT, foreground="gray").grid(
        row=6, column=0, columnspan=3, sticky=tk.W, pady=15
    )

    def on_ok():
        new_config = {
            "vault_path": vault_var.get().strip(),
            "inbox_folder": inbox_var.get().strip() or "00-Inbox",
            "api_key": key_var.get().strip(),
            "model": model_var.get().strip() or "deepseek-v4-flash",
            "base_url": base_url_var.get().strip() or "https://api.deepseek.com/v1",
            "hotkey": hotkey_var.get().strip() or "ctrl+alt+a",
            "max_existing_notes_for_context": config.get("max_existing_notes_for_context", 50),
            "language": config.get("language", "zh")
        }

        # 验证路径
        ok, msg = ensure_vault_path(new_config["vault_path"])
        if not ok:
            messagebox.showerror("路径错误", msg)
            return

        # 验证 API Key
        if not new_config["api_key"]:
            messagebox.showerror("API Key 错误", "请输入 DeepSeek API Key")
            return

        result["config"] = new_config
        root.destroy()

    def on_cancel():
        root.destroy()

    btn_frame = ttk.Frame(frame)
    btn_frame.grid(row=7, column=0, columnspan=3, pady=10)
    ttk.Button(btn_frame, text="保存", command=on_ok, width=12).pack(side=tk.LEFT, padx=10)
    ttk.Button(btn_frame, text="取消", command=on_cancel, width=12).pack(side=tk.LEFT, padx=10)

    root.protocol("WM_DELETE_WINDOW", on_cancel)
    root.mainloop()

    return result["config"]


def init_config():
    """
    初始化配置
    如果配置文件存在且有效则直接加载
    否则弹窗让用户配置
    """
    config = load_config()

    # 检查关键配置是否缺失
    need_config = (
        not config.get("api_key")
        or not config.get("vault_path")
        or not ensure_vault_path(config.get("vault_path", ""))[0]
    )

    if need_config:
        config = show_config_dialog(config)
        if config is None:
            raise RuntimeError("用户取消了配置，程序无法启动")
        save_config(config)

    return config


if __name__ == "__main__":
    cfg = init_config()
    print(cfg)
