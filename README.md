# AI 知识库助手

一个 Windows 桌面小工具，用于和 DeepSeek AI 对话，聊完后自动把对话内容整理成多个 Obsidian 笔记，并建立双向链接。

## 功能

- 按 `Ctrl+Alt+A` 唤起聊天窗口
- 和 DeepSeek 自然对话
- 点击「结束并整理」后：
  - 自动分析对话中的多个主题
  - 为每个主题生成独立的 Markdown 笔记
  - 自动与知识库中已有笔记建立 `[[ ]]` 双向链接
  - 相似主题自动追加到已有笔记
- 所有配置（路径、API Key、模型、快捷键）均可自定义

## 安装

### 1. 安装 Python

确保已安装 Python 3.10 或更高版本。

如果没有，去官网下载安装：https://www.python.org/downloads/

安装时勾选 **"Add Python to PATH"**。

### 2. 安装依赖

打开命令提示符（CMD）或 PowerShell，进入项目目录：

```bash
cd E:\obs-ai-assistant
```

然后安装依赖：

```bash
pip install -r requirements.txt
```

## 首次运行

在项目目录运行：

```bash
python main.py
```

第一次运行会弹出一个配置窗口，需要填写：

- **知识库路径**：你的 Obsidian Vault 根目录，例如 `E:\obs`
- **Inbox 文件夹名**：默认 `00-Inbox`
- **DeepSeek API Key**：你的 API Key
- **模型名**：默认 `deepseek-v4-flash`
- **API Base URL**：默认 `https://api.deepseek.com/v1`
- **唤起快捷键**：默认 `ctrl+alt+a`

配置会保存在同目录下的 `config.json` 中，以后启动不再弹窗。

## 使用方法

1. 运行 `python main.py`
2. 程序会最小化到系统托盘
3. 按快捷键唤起聊天窗口
4. 和 AI 对话
5. 聊完后点击「结束并整理」
6. 生成的笔记会出现在你配置的 Inbox 文件夹中

## 系统托盘菜单

右键点击托盘图标可以：

- **打开对话**：唤起聊天窗口
- **设置**：修改配置
- **退出**：关闭助手

## 生成的笔记格式

示例：

```markdown
---
title: 鼎校教练系统优化思路
tags: AI助手 鼎校 教练系统
source: AI助手对话
created: 2026-06-24 15:30
related: [[dingxiao]] [[autoding]]
---

# 鼎校教练系统优化思路

（AI 扩写后的正文）
```

## 后续扩展

代码结构已预留手机远程访问接口：

- `assistant.py` 中的 `process_conversation()` 是独立函数，可被网络请求调用
- `config.json` 未来可扩展 `remote_mode`、`server_url`、`device_token` 字段
- 可在阿里云服务器部署轻量 WebSocket 中转服务，手机通过网页与本地助手通信

## 常见问题

### 快捷键没反应

1. 检查是否有其他软件占用了该快捷键
2. 在设置中换一个快捷键，例如 `ctrl+alt+z`
3. 某些键盘需要管理员权限才能监听全局快捷键

### API 调用失败

1. 检查 API Key 是否正确
2. 检查网络是否能访问 `https://api.deepseek.com`
3. 检查 DeepSeek 账户余额是否充足

### 生成的笔记没有关联

1. 确保知识库路径正确
2. 已有笔记需要有标题或 frontmatter，否则 AI 难以判断关联
