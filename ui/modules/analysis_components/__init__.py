# analysis_components 模組初始化

"""
分析組件模組
包含分析標籤頁相關的子組件
"""

# 導入組件
try:
    from .continuous_view_dialog import ContinuousPostViewDialog
    print("✅ ContinuousPostViewDialog 導入成功")
except ImportError as e:
    print(f"❌ ContinuousPostViewDialog 導入失敗: {e}")
    ContinuousPostViewDialog = None

try:
    from .creation_mode_panel import CreationModePanel, AIGenerationThread
    print("✅ CreationModePanel 導入成功")
except ImportError as e:
    print(f"❌ CreationModePanel 導入失敗: {e}")
    CreationModePanel = None
    AIGenerationThread = None

try:
    from .execution_monitor_dialog import ExecutionMonitorDialog
    print("✅ ExecutionMonitorDialog 導入成功")
except ImportError as e:
    print(f"❌ ExecutionMonitorDialog 導入失敗: {e}")
    ExecutionMonitorDialog = None

# 可用組件列表
available_components = []

if ContinuousPostViewDialog:
    available_components.append('ContinuousPostViewDialog')
    
if CreationModePanel:
    available_components.append('CreationModePanel')
    
if AIGenerationThread:
    available_components.append('AIGenerationThread')

if ExecutionMonitorDialog:
    available_components.append('ExecutionMonitorDialog')

print(f"📦 analysis_components 模組載入完成，可用組件: {', '.join(available_components)}")

# 對外暴露的組件
__all__ = [
    'ContinuousPostViewDialog',
    'CreationModePanel', 
    'AIGenerationThread',
    'ExecutionMonitorDialog',
    'available_components'
]

# 未來可以添加更多組件：
# from .image_preview_manager import ImagePreviewManager  
# from .filter_search_manager import FilterSearchManager
# from .posts_table_manager import PostsTableManager
# 
# __all__ = [
#     'ContinuousPostViewDialog',
#     'ImagePreviewManager', 
#     'FilterSearchManager',
#     'PostsTableManager'
# ] 