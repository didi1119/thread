# 初始化UI模組包
# 這個文件使modules目錄成為一個Python包 

# 導入所有標籤頁模組
from .dashboard_tab import DashboardTab
from .brand_tab import BrandTab
from .crawler_tab import CrawlerTab
from .analysis_tab import AnalysisTab
from .creation_tab import CreationTab
from .settings_tab import SettingsTab

# 導入執行緒模組
from .analysis_thread import AnalysisThread
from .crawler_thread import CrawlerThread

__all__ = [
    'DashboardTab',
    'BrandTab', 
    'CrawlerTab',
    'AnalysisTab',
    'CreationTab',
    'SettingsTab',
    'AnalysisThread',
    'CrawlerThread'
] 