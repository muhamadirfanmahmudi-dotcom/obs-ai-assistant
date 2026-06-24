"""
全局快捷键模块
基于 keyboard 库
"""
import keyboard
import threading


class HotkeyManager:
    def __init__(self):
        self.hotkey = None
        self.callback = None
        self._registered = False
        self._handler_ref = None

    def register(self, hotkey_str, callback):
        """
        注册全局快捷键
        hotkey_str 示例: "ctrl+alt+a", "ctrl+shift+space"
        """
        self.unregister()

        self.hotkey = hotkey_str.lower().strip()
        self.callback = callback

        try:
            self._handler_ref = keyboard.add_hotkey(self.hotkey, self._on_hotkey)
            self._registered = True
            print(f"快捷键已注册: {self.hotkey}")
            return True, f"快捷键已注册: {self.hotkey}"
        except Exception as e:
            self._registered = False
            return False, f"注册快捷键失败: {str(e)}"

    def unregister(self):
        """注销快捷键"""
        if self._registered and self._handler_ref is not None:
            try:
                keyboard.remove_hotkey(self._handler_ref)
            except Exception:
                pass
        self._registered = False
        self._handler_ref = None

    def _on_hotkey(self):
        """快捷键触发回调"""
        if self.callback:
            try:
                self.callback()
            except Exception as e:
                print(f"快捷键回调出错: {e}")

    def is_registered(self):
        return self._registered


# 保持程序运行的占位线程（keyboard 库需要主线程保持运行）
def start_keyboard_loop():
    """在后台线程中保持 keyboard 监听循环"""
    # keyboard 库实际不需要显式循环，但此函数可用于占位
    pass
