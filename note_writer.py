"""
笔记读写和关联模块
负责:
1. 扫描知识库中已有的 md 笔记
2. 生成新的 md 笔记到 Inbox
3. 将内容追加到已有笔记
4. 维护 Obsidian 风格的 frontmatter 和双向链接
"""
import os
import re
from datetime import datetime


def extract_frontmatter(content):
    """提取 frontmatter 和正文"""
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                fm_text = parts[1].strip()
                fm = {}
                for line in fm_text.split("\n"):
                    line = line.strip()
                    if not line or ":" not in line:
                        continue
                    key, value = line.split(":", 1)
                    fm[key.strip()] = value.strip()
                return fm, parts[2].strip()
            except Exception:
                pass
    return {}, content.strip()


def parse_tags_from_frontmatter(fm):
    """从 frontmatter 中解析 tags"""
    tags_str = fm.get("tags", "")
    if not tags_str:
        return []
    tags = [t.strip() for t in tags_str.split() if t.strip()]
    return tags


def scan_notes(vault_path, exclude_dirs=None):
    """
    扫描知识库中所有 md 文件
    返回列表，每个元素包含: path, relative_path, title, frontmatter, content_preview, tags
    """
    if exclude_dirs is None:
        exclude_dirs = {".git", ".obsidian", "node_modules"}

    notes = []
    for root, dirs, files in os.walk(vault_path):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]

        for file in files:
            if not file.endswith(".md"):
                continue
            file_path = os.path.join(root, file)
            rel_path = os.path.relpath(file_path, vault_path)

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                continue

            fm, body = extract_frontmatter(content)
            title = os.path.splitext(file)[0]
            lines = body.split("\n")
            for line in lines[:5]:
                if line.startswith("# "):
                    title = line[2:].strip()
                    break

            tags = parse_tags_from_frontmatter(fm)
            body_tags = re.findall(r'#([\w\u4e00-\u9fff-]+)', body)
            tags = list(set(tags + body_tags))

            notes.append({
                "path": file_path,
                "relative_path": rel_path,
                "title": title,
                "frontmatter": fm,
                "content_preview": body[:800],
                "tags": tags,
                "content": content
            })

    return notes


def build_notes_context(notes, max_notes=50):
    """
    为 AI 构建已有笔记的上下文信息
    返回字符串
    """
    if not notes:
        return "当前知识库中没有已有笔记。"

    notes = notes[:max_notes]

    context_lines = ["以下是你知识库中已有的部分笔记，请在新笔记中自动建立关联："]
    context_lines.append("")

    for idx, note in enumerate(notes, 1):
        context_lines.append(f"{idx}. 文件名: {note['title']}")
        context_lines.append(f"   路径: {note['relative_path']}")
        if note['tags']:
            context_lines.append(f"   标签: {', '.join(note['tags'])}")
        preview = note['content_preview'].replace("\n", " ")[:200]
        context_lines.append(f"   摘要: {preview}")
        context_lines.append("")

    return "\n".join(context_lines)


def generate_filename(title):
    """根据标题生成安全的文件名"""
    filename = re.sub(r'[\\/:*?"<>|]', "", title)
    filename = filename.strip()
    if not filename:
        filename = "未命名笔记"
    return filename + ".md"


def build_frontmatter(title, tags, related_notes=None, source="AI助手对话"):
    """构建 frontmatter 字符串"""
    base_tags = ["AI助手"]
    all_tags = base_tags + [t for t in tags if t and t not in base_tags]
    all_tags = list(dict.fromkeys(all_tags))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = ["---"]
    lines.append(f"title: {title}")
    lines.append(f"tags: {' '.join(all_tags)}")
    lines.append(f"source: {source}")
    lines.append(f"created: {now}")
    if related_notes:
        related_clean = [r for r in related_notes if r]
        if related_clean:
            lines.append("related:")
            for r in related_clean:
                lines.append(f"  - \"[[{r}]]\"")
    lines.append("---")
    lines.append("")

    return "\n".join(lines)


def build_related_section(related_notes):
    """构建正文中的相关笔记部分"""
    if not related_notes:
        return ""

    related_clean = [r for r in related_notes if r]
    if not related_clean:
        return ""

    lines = ["## 相关笔记", ""]
    for r in related_clean:
        lines.append(f"- [[{r}]]")
    lines.append("")

    return "\n".join(lines)


def write_new_note(vault_path, inbox_folder, title, body, tags=None, related_notes=None):
    """
    在 Inbox 中写入新笔记
    返回写入的文件路径
    """
    if tags is None:
        tags = []
    if related_notes is None:
        related_notes = []

    inbox_path = os.path.join(vault_path, inbox_folder)
    os.makedirs(inbox_path, exist_ok=True)

    filename = generate_filename(title)
    file_path = os.path.join(inbox_path, filename)

    counter = 1
    base_name = os.path.splitext(filename)[0]
    while os.path.exists(file_path):
        filename = f"{base_name}_{counter}.md"
        file_path = os.path.join(inbox_path, filename)
        counter += 1

    frontmatter = build_frontmatter(title, tags, related_notes)
    related_section = build_related_section(related_notes)
    content = frontmatter + f"# {title}\n\n{body}\n\n{related_section}"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return file_path


def append_to_existing_note(note_path, title, body, source="AI助手对话"):
    """
    将内容追加到已有笔记末尾
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    append_section = f"\n\n## 来自 AI 助手对话的补充（{now}）\n\n"
    append_section += f"**主题**: {title}\n\n"
    append_section += body
    append_section += "\n"

    with open(note_path, "a", encoding="utf-8") as f:
        f.write(append_section)

    return note_path


def sanitize_links(links):
    """清理链接列表，确保 Obsidian 链接有效"""
    result = []
    for link in links:
        if not link:
            continue
        link = re.sub(r'\.md$', '', link, flags=re.IGNORECASE)
        link = link.strip()
        if link:
            result.append(link)
    return list(dict.fromkeys(result))


def find_note_by_title_or_filename(notes, target):
    """
    根据标题或文件名查找已有笔记
    返回 note 字典或 None
    """
    if not target:
        return None

    target_clean = re.sub(r'\.md$', '', target, flags=re.IGNORECASE).strip().lower()

    for note in notes:
        title_lower = note["title"].lower()
        filename_lower = os.path.splitext(os.path.basename(note["path"]))[0].lower()
        if title_lower == target_clean or filename_lower == target_clean:
            return note

    # 模糊匹配
    for note in notes:
        title_lower = note["title"].lower()
        filename_lower = os.path.splitext(os.path.basename(note["path"]))[0].lower()
        if target_clean in title_lower or target_clean in filename_lower:
            return note

    return None
