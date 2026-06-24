"""
桌面聊天窗口 UI
基于 tkinter
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading


class ChatWindow:
    def __init__(self, config, on_send_message, on_finish_conversation, on_close=None, root=None):
        self.config = config
        self.on_send_message = on_send_message
        self.on_finish_conversation = on_finish_conversation
        self.on_close = on_close
        self.root = root  # 如果提供，使用 Toplevel；否则独立 Tk

        self.window = None
        self.history_text = None
        self.input_box = None
        self.send_btn = None
        self.finish_btn = None
        self.status_label = None
        self.is_processing = False

    def build(self):
        """构建窗口"""
        if self.root is not None:
            self.window = tk.Toplevel(self.root)
        else:
            self.window = tk.Tk()
        self.window.title("AI 知识库助手")
        self.window.geometry("600x700")
        self.window.minsize(500, 500)

        # 居中
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.window.winfo_screenheight() // 2) - (700 // 2)
        self.window.geometry(f"+{x}+{y}")

        self.window.protocol("WM_DELETE_WINDOW", self.close)

        # 主框架
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部说明
        header = ttk.Label(
            main_frame,
            text="和 AI 助手对话，聊完后点「结束并整理」生成 Obsidian 笔记",
            foreground="gray"
        )
        header.pack(fill=tk.X, pady=(0, 10))

        # 对话历史区域
        self.history_text = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Microsoft YaHei", 10),
            spacing1=3,
            spacing2=3
        )
        self.history_text.pack(fill=tk.BOTH, expand=True)

        # 状态栏
        self.status_label = ttk.Label(main_frame, text="就绪", foreground="gray")
        self.status_label.pack(fill=tk.X, pady=(5, 0))

        # 输入区域
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=(10, 0))

        self.input_box = tk.Text(
            input_frame,
            height=4,
            wrap=tk.WORD,
            font=("Microsoft YaHei", 10)
        )
        self.input_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.input_box.bind("<Return>", self.on_enter_key)
        self.input_box.bind("<Shift-Return>", self.on_shift_enter)

        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y)

        self.send_btn = ttk.Button(btn_frame, text="发送\n(Enter)", command=self.send_message, width=10)
        self.send_btn.pack(fill=tk.X, pady=(0, 5))

        self.finish_btn = ttk.Button(btn_frame, text="结束并整理", command=self.finish_conversation, width=10)
        self.finish_btn.pack(fill=tk.X)

        # 底部提示
        hint = ttk.Label(main_frame, text="提示: Enter 发送，Shift+Enter 换行", foreground="gray", font=("", 8))
        hint.pack(fill=tk.X, pady=(5, 0))

        # 聚焦输入框
        self.input_box.focus_set()

    def on_enter_key(self, event):
        """按 Enter 发送"""
        if not event.state & 0x1:  # 没有按 Shift
            self.send_message()
            return "break"
        return None

    def on_shift_enter(self, event):
        """Shift+Enter 换行，不做处理"""
        return None

    def append_message(self, role, content):
        """在对话历史中追加消息"""
        self.history_text.config(state=tk.NORMAL)

        if role == "user":
            self.history_text.insert(tk.END, "\n👤 你:\n", "user")
        else:
            self.history_text.insert(tk.END, "\n🤖 AI:\n", "ai")

        self.history_text.insert(tk.END, f"{content}\n", "content")

        self.history_text.tag_config("user", foreground="#2563eb", font=("Microsoft YaHei", 10, "bold"))
        self.history_text.tag_config("ai", foreground="#7c3aed", font=("Microsoft YaHei", 10, "bold"))
        self.history_text.tag_config("content", foreground="#1f2937")

        self.history_text.config(state=tk.DISABLED)
        self.history_text.see(tk.END)

    def set_processing(self, processing):
        """设置处理状态"""
        self.is_processing = processing
        if processing:
            self.send_btn.config(state=tk.DISABLED)
            self.finish_btn.config(state=tk.DISABLED)
            self.status_label.config(text="AI 思考中...", foreground="#7c3aed")
        else:
            self.send_btn.config(state=tk.NORMAL)
            self.finish_btn.config(state=tk.NORMAL)
            self.status_label.config(text="就绪", foreground="gray")

    def set_status(self, text, color="gray"):
        self.status_label.config(text=text, foreground=color)

    def send_message(self):
        """发送消息"""
        if self.is_processing:
            return

        content = self.input_box.get("1.0", tk.END).strip()
        if not content:
            return

        self.input_box.delete("1.0", tk.END)
        self.append_message("user", content)
        self.set_processing(True)

        def call_ai():
            try:
                response = self.on_send_message(content)
                self.window.after(0, lambda: self.append_message("ai", response))
            except Exception as e:
                self.window.after(0, lambda: self.append_message("ai", f"出错了: {str(e)}"))
            finally:
                self.window.after(0, lambda: self.set_processing(False))

        threading.Thread(target=call_ai, daemon=True).start()

    def finish_conversation(self):
        """结束对话并整理"""
        if self.is_processing:
            return

        if messagebox.askyesno("确认整理", "是否要结束对话并生成 Obsidian 笔记？"):
            self.set_processing(True)
            self.set_status("正在分析对话并生成笔记...", "#7c3aed")

            def call_finish():
                try:
                    results = self.on_finish_conversation()
                    self.window.after(0, lambda: self.show_results(results))
                except Exception as e:
                    self.window.after(0, lambda: messagebox.showerror("整理失败", f"生成笔记时出错: {str(e)}"))
                finally:
                    self.window.after(0, lambda: self.set_processing(False))

            threading.Thread(target=call_finish, daemon=True).start()

    def show_results(self, results):
        """显示整理结果"""
        if not results:
            messagebox.showinfo("整理完成", "没有生成任何笔记")
            return

        errors = [r for r in results if "error" in r]
        if errors and len(errors) == len(results):
            error_msg = "\n".join([r["error"] for r in errors])
            messagebox.showerror("整理失败", error_msg)
            return

        lines = []
        success_count = 0
        for r in results:
            if "error" in r:
                lines.append(f"❌ {r.get('title', '未命名')}: {r['error']}")
            else:
                success_count += 1
                status_text = "新建" if r["status"] == "created" else "追加"
                path = r.get("path", "")
                lines.append(f"✅ {status_text}: {r['title']}")
                lines.append(f"   文件: {path}")
                if r.get("tags"):
                    lines.append(f"   标签: {', '.join(r['tags'])}")
                if r.get("related_notes"):
                    lines.append(f"   关联: {', '.join(r['related_notes'])}")
                if r.get("note"):
                    lines.append(f"   说明: {r['note']}")
                lines.append("")

        summary = f"成功处理 {success_count}/{len(results)} 个主题\n\n"
        messagebox.showinfo("整理完成", summary + "\n".join(lines))

        # 清空历史
        self.history_text.config(state=tk.NORMAL)
        self.history_text.delete("1.0", tk.END)
        self.history_text.config(state=tk.DISABLED)

    def close(self):
        """关闭窗口"""
        if self.on_close:
            self.on_close()
        self.window.destroy()
        self.window = None

    def show(self):
        """显示窗口"""
        if self.window is None or not self.window.winfo_exists():
            self.build()
        self.window.deiconify()
        self.window.lift()
        self.window.attributes("-topmost", True)
        self.window.after(100, lambda: self.window.attributes("-topmost", False))
        self.input_box.focus_set()

    def run(self):
        """启动主循环（仅在没有外部 root 时使用）"""
        if self.root is not None:
            raise RuntimeError("当提供外部 root 时，不应调用 run()，请使用 show()")
        if self.window is None or not self.window.winfo_exists():
            self.build()
        self.window.mainloop()
