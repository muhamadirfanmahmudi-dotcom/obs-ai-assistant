"""
提示词加载模块
所有 AI 提示词放在当前目录的 .txt 文件中
"""
import os

_PROMPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def load(name):
    """
    加载指定名称的提示词文件
    例如 load("analyze_topics") 会加载 analyze_topics.txt
    """
    path = os.path.join(_PROMPTS_DIR, f"{name}.txt")
    if not os.path.exists(path):
        raise FileNotFoundError(f"提示词文件不存在: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()
