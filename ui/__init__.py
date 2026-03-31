"""Thread內容創作系統 - UI層"""

# 匯出GUI相關類/函數 (使用模組化UI)
from ui.gui_app_modular import run_modular_app as run_gui_app, ModularThreadsAutoUI as ThreadsAutoUI

# 新版UI類/函數 (已棄用)
# 保留導入但標記為棄用，方便未來參考
import warnings

def _deprecated_import_warning(name):
    warnings.warn(
        f"{name} 已棄用，請使用 ui.gui_app_modular 中的相應功能", 
        DeprecationWarning, 
        stacklevel=2
    )

class ThreadsAutoMainWindow:
    """已棄用：新版UI主窗口（不再使用）"""
    def __init__(self, *args, **kwargs):
        _deprecated_import_warning("ThreadsAutoMainWindow")
        raise NotImplementedError("ThreadsAutoMainWindow 已棄用，請使用 ModularThreadsAutoUI")

# 匯出CLI相關類/函數
from ui.cli_app import run_cli
