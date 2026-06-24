"""
对话管理器
负责维护对话历史、调用 AI、整理生成笔记
不依赖任何 UI 框架，可被桌面版、Web 版、未来的网络版复用
"""
from assistant import create_client, chat_completion, process_conversation
from prompts import load


class ConversationManager:
    def __init__(self, config):
        """
        初始化对话管理器
        config: 配置字典，需要包含 api_key, base_url, model, vault_path, inbox_folder 等
        """
        self.config = config
        self.client = create_client(config)
        self.messages = []
        self.system_prompt = load("chat_system")

    def chat(self, user_message):
        """
        发送一条用户消息，返回 AI 回复
        返回: (success: bool, response: str)
        """
        self.messages.append({"role": "user", "content": user_message})

        api_messages = [
            {"role": "system", "content": self.system_prompt},
            *self.messages
        ]

        response = chat_completion(
            self.client,
            self.config["model"],
            api_messages,
            temperature=0.7
        )

        if response.startswith("API 调用失败"):
            # 移除失败的用户消息，保持对话状态干净
            self.messages.pop()
            return False, response

        self.messages.append({"role": "assistant", "content": response})
        return True, response

    def finish(self):
        """
        结束当前对话，整理生成笔记
        返回: 操作结果列表
        """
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

    def clear(self):
        """清空对话历史"""
        self.messages = []

    def get_messages(self):
        """获取当前对话历史的副本"""
        return self.messages.copy()
