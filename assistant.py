"""
AI 助手核心模块
负责调用 DeepSeek API：
1. 分析对话主题
2. 扩写每个主题的笔记正文
3. 判断与已有笔记的关联和合并策略

提示词统一从 prompts/ 目录加载
"""
import json
import re
from openai import OpenAI

from prompts import load


def format_messages_for_prompt(messages):
    """把对话历史格式化成文本"""
    lines = []
    for msg in messages:
        role = "用户" if msg["role"] == "user" else "AI 助手"
        lines.append(f"{role}: {msg['content']}")
    return "\n\n".join(lines)


def create_client(config):
    """创建 OpenAI 兼容客户端"""
    return OpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"]
    )


def chat_completion(client, model, messages, temperature=0.7, json_mode=False):
    """调用 DeepSeek API"""
    try:
        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = client.chat.completions.create(**kwargs)
        return response.choices[0].message.content
    except Exception as e:
        return f"API 调用失败: {str(e)}"


def analyze_topics(client, config, messages, existing_notes_context):
    """
    分析对话主题
    返回 topics 列表
    """
    conversation_text = format_messages_for_prompt(messages)
    system_prompt = load("analyze_topics")

    user_prompt = f"""以下是我和 AI 助手的完整对话：

---
{conversation_text}
---

{existing_notes_context}

请分析这段对话，提取主题，并决定每个主题应该新建笔记还是追加到已有笔记。只返回 JSON。"""

    api_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    content = chat_completion(client, config["model"], api_messages, temperature=0.3, json_mode=True)

    if content.startswith("API 调用失败"):
        return {"error": content}

    try:
        data = json.loads(content)
        if "topics" not in data:
            return {"error": f"返回 JSON 缺少 topics 字段: {content}"}
        return data
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败: {str(e)}\n原始内容: {content}"}


def expand_topic(client, config, topic, messages):
    """
    将单个主题扩写成完整的 Markdown 笔记正文
    """
    conversation_text = format_messages_for_prompt(messages)
    system_prompt = load("expand_topic")

    user_prompt = f"""主题标题: {topic['title']}

主题摘要: {topic['summary']}

原始对话:
---
{conversation_text}
---

请根据以上信息，撰写这篇笔记的正文部分（不含 frontmatter 和一级标题）。"""

    api_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    content = chat_completion(client, config["model"], api_messages, temperature=0.7)

    if content.startswith("API 调用失败"):
        return f"生成失败: {content}"

    return content


def process_conversation(config, messages, vault_path, inbox_folder):
    """
    处理完整对话：分析主题 → 扩写 → 写入文件
    返回操作结果列表
    """
    from note_writer import scan_notes, build_notes_context, write_new_note, append_to_existing_note, sanitize_links, find_note_by_title_or_filename

    # 1. 扫描已有笔记
    existing_notes = scan_notes(vault_path)
    notes_context = build_notes_context(existing_notes, config.get("max_existing_notes_for_context", 50))

    # 2. 创建 API 客户端
    client = create_client(config)

    # 3. 分析主题
    analysis = analyze_topics(client, config, messages, notes_context)
    if "error" in analysis:
        return [analysis]

    topics = analysis.get("topics", [])
    if not topics:
        return [{"error": "未从对话中提取到任何主题"}]

    results = []

    # 4. 逐个处理主题
    for topic in topics:
        title = topic.get("title", "未命名主题")
        action = topic.get("action", "create")
        target_note = topic.get("target_note")
        related_notes = sanitize_links(topic.get("related_notes", []))
        tags = topic.get("tags", [])

        # 扩写正文
        body = expand_topic(client, config, topic, messages)

        if body.startswith("生成失败"):
            results.append({
                "title": title,
                "status": "failed",
                "error": body
            })
            continue

        if action == "append" and target_note:
            # 查找目标笔记
            target = find_note_by_title_or_filename(existing_notes, target_note)
            if target:
                append_to_existing_note(target["path"], title, body)
                results.append({
                    "title": title,
                    "status": "appended",
                    "path": target["path"],
                    "tags": tags,
                    "related_notes": related_notes
                })
            else:
                # 找不到目标笔记，改为新建
                file_path = write_new_note(vault_path, inbox_folder, title, body, tags, related_notes)
                results.append({
                    "title": title,
                    "status": "created",
                    "path": file_path,
                    "tags": tags,
                    "related_notes": related_notes,
                    "note": "目标笔记未找到，已改为新建"
                })
        else:
            file_path = write_new_note(vault_path, inbox_folder, title, body, tags, related_notes)
            results.append({
                "title": title,
                "status": "created",
                "path": file_path,
                "tags": tags,
                "related_notes": related_notes
            })

    return results
