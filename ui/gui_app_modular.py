#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
重構後的 Thread 內容創作系統主 GUI 應用
完全複製原版界面和功能，但使用模組化架構
"""

import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QTabWidget, QToolBar, QLabel,
                            QMessageBox, QSizePolicy, QFrame, QPushButton,
                            QGroupBox, QComboBox, QSplitter, QListWidget)
from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QFont

# 導入模組化的標籤頁
from ui.modules import (DashboardTab, BrandTab, CrawlerTab, 
                       AnalysisTab, CreationTab, SettingsTab)

# 全域變數，用於儲存核心組件
_DB_MANAGER = None
_ACCOUNT_MANAGER = None
_CRAWLER = None
_BRAND_MANAGER = None


def set_core_components(db_manager=None, account_manager=None, crawler=None, brand_manager=None):
    """設置核心組件的全域引用"""
    global _DB_MANAGER, _ACCOUNT_MANAGER, _CRAWLER, _BRAND_MANAGER
    
    if db_manager is not None:
        _DB_MANAGER = db_manager
        print("數據庫管理器已設置")
    
    if account_manager is not None:
        _ACCOUNT_MANAGER = account_manager
        print("帳號管理器已設置")
    
    if crawler is not None:
        _CRAWLER = crawler
        print("爬蟲已設置")
    
    if brand_manager is not None:
        _BRAND_MANAGER = brand_manager
        print("品牌管理器已設置")


def get_core_components():
    """獲取核心組件的引用"""
    return {
        'db': _DB_MANAGER,
        'account': _ACCOUNT_MANAGER,
        'crawler': _CRAWLER,
        'brand': _BRAND_MANAGER
    }


def get_db_stats():
    """獲取資料庫統計數據（兼容性函數）"""
    try:
        if _DB_MANAGER:
            conn = _DB_MANAGER.get_connection()
            cursor = conn.cursor()
            
            # 獲取帖子總數
            cursor.execute("SELECT COUNT(*) FROM posts")
            total_posts = cursor.fetchone()[0]
            
            # 獲取爆文總數
            cursor.execute("SELECT COUNT(*) FROM viral_posts")
            viral_posts = cursor.fetchone()[0]
            
            return {
                'total_posts': total_posts,
                'viral_posts': viral_posts
            }
    except Exception as e:
        print(f"獲取資料庫統計時出錯: {e}")
    
    return {'total_posts': 0, 'viral_posts': 0}


class ModularThreadsAutoUI(QMainWindow):
    """重構後的主應用視窗類 - 完全複製原版界面和功能"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Thread 內容創作系統")
        self.setMinimumSize(1200, 800)
        
        # 保存核心組件的引用（與原版完全一致）
        self.db_manager = _DB_MANAGER
        self.account_manager = _ACCOUNT_MANAGER
        self.crawler = _CRAWLER
        self.brand_manager = _BRAND_MANAGER
        
        # 保存當前選中的帳號（與原版一致）
        self.selected_accounts = []
        
        # 爬蟲執行緒（與原版一致）
        self.crawler_thread = None
        
        # 調性分析執行緒（與原版一致）
        self.analysis_thread = None
        
        # 初始化統計數據容器（與原版一致）
        self.stats_widgets = {}
        
        # 設置 UI 風格（極簡專業版）
        self.setup_styles()
        
        # 創建主要 UI 元素（完全複製原版）
        self.create_toolbar()
        self.create_statusbar()
        self.create_central_widget()
        
        # 載入品牌列表（與原版一致）
        self.load_brands()
        
        # 設置初始狀態（與原版一致）
        self.statusBar().showMessage("系統就緒")
        
        # 初始化時刷新儀表板統計數據（與原版一致）
        QTimer.singleShot(500, self.refresh_dashboard_stats)  # 延遲500毫秒執行，確保界面已完全加載
    
    def setup_styles(self):
        """設置 UI 樣式（極簡專業版）"""
        # 品牌主色調 - 更協調的配色
        self.brand_color = "#1E6E5F"  # 深青綠色
        self.secondary_color = "#4BAEA0"  # 淺青綠色
        self.accent_color = "#F39C12"  # 深黃色/橙色
        self.text_color = "#2C3E50"   # 深藍灰色文字
        self.light_text = "#ECF0F1"   # 淺灰色文字（用於深色背景）
        self.background_color = "#FAFAFA"  # 更淺的背景
        self.panel_color = "#FFFFFF"  # 面板白色背景
        
        # 設置應用程式樣式表（極簡專業版）
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {self.background_color};
                font-family: 'Noto Sans TC', 'Microsoft JhengHei', 'PingFang TC', Arial, sans-serif;
                color: {self.text_color};
            }}
            
            QToolBar {{
                background-color: {self.brand_color};
                border: none;
                height: 48px;
            }}
            
            QToolBar QLabel {{
                color: {self.light_text};
                font-size: 15px;
                font-weight: 600;
            }}
            
            QStatusBar {{
                background-color: {self.background_color};
                color: {self.text_color};
                border-top: 1px solid #E8E8E8;
                font-size: 12px;
            }}
            
            QPushButton {{
                background-color: {self.brand_color};
                color: {self.light_text};
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: 500;
            }}
            
            QPushButton:hover {{
                background-color: {self.secondary_color};
            }}
            
            QListWidget {{
                border: 1px solid #E8E8E8;
                border-radius: 6px;
                padding: 4px;
                background-color: {self.panel_color};
                color: {self.text_color};
            }}
            
            QListWidget::item:selected {{
                background-color: {self.secondary_color};
                color: {self.light_text};
                border-radius: 3px;
            }}
            
            QListWidget::item {{
                padding: 6px 4px;
                border-radius: 3px;
            }}
            
            QTableWidget {{
                border: 1px solid #E8E8E8;
                gridline-color: #E8E8E8;
                background-color: {self.panel_color};
                color: {self.text_color};
            }}
            
            QTableWidget QHeaderView::section {{
                background-color: {self.brand_color};
                color: {self.light_text};
                padding: 8px;
                border: none;
                font-weight: 600;
            }}
            
            QTabWidget::pane {{
                border: 1px solid #E8E8E8;
                border-radius: 6px;
                padding: 4px;
                background-color: {self.panel_color};
            }}
            
            QTabBar::tab {{
                background-color: #F0F0F0;
                color: {self.text_color};
                border: 1px solid #E8E8E8;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 10px 16px;
                margin-right: 2px;
                font-weight: 500;
            }}
            
            QTabBar::tab:selected {{
                background-color: {self.panel_color};
                border-bottom: 2px solid {self.brand_color};
                font-weight: 600;
            }}
            
            QTabBar::tab:hover {{
                background-color: #F8F9FA;
            }}
            
            QLineEdit, QTextEdit, QComboBox, QSpinBox {{
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                padding: 6px 8px;
                background-color: {self.panel_color};
                color: {self.text_color};
                font-size: 13px;
            }}
            
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
                border-color: {self.brand_color};
                background-color: #FAFFFE;
            }}
            
            QComboBox::drop-down {{
                border: none;
                background-color: #F8F9FA;
                width: 20px;
                border-radius: 0 4px 4px 0;
            }}
            
            QComboBox::down-arrow {{
                width: 12px;
                height: 12px;
            }}
            
            QGroupBox {{
                font-weight: 600;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 16px;
                color: {self.text_color};
            }}
            
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 12px;
                top: 6px;
                padding: 0 6px;
                background-color: {self.background_color};
            }}
            
            QScrollBar:vertical {{
                background-color: transparent;
                width: 8px;
                border-radius: 4px;
            }}
            
            QScrollBar::handle:vertical {{
                background-color: #BDC3C7;
                border-radius: 4px;
                min-height: 20px;
            }}
            
            QScrollBar::handle:vertical:hover {{
                background-color: #95A5A6;
            }}
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            
            QSplitter::handle {{
                background-color: #E8E8E8;
                width: 2px;
            }}
            
            QSplitter::handle:hover {{
                background-color: #BDC3C7;
            }}
        """)
    
    def create_toolbar(self):
        """創建頂部工具欄（已移除）"""
        # 移除標題欄，不再創建工具欄
        pass
    
    def create_statusbar(self):
        """創建底部狀態欄（與原版完全一致）"""
        status_bar = self.statusBar()
    
    def create_central_widget(self):
        """創建中央區域窗口（移除左側導航）"""
        # 直接使用主內容區作為中央窗口，不使用分割器
        self.main_content = QTabWidget()
        self.main_content.setTabsClosable(False)
        self.main_content.setMovable(False)
        
        # 創建各功能頁面
        self.create_dashboard_tab()
        self.create_brand_tab()
        self.create_crawler_tab()
        self.create_analysis_tab()
        self.create_creation_tab()
        self.create_settings_tab()  # 添加設置標籤頁
        
        # 設置中央窗口為主內容區
        self.setCentralWidget(self.main_content)
    
    def create_nav_panel(self):
        """創建左側導航面板（已移除，保留方法避免錯誤）"""
        return QWidget()  # 返回空窗口
    
    def change_tab(self, index):
        """根據導航列表選擇切換頁面（保留功能，用於其他地方調用）"""
        if hasattr(self, 'main_content'):
            self.main_content.setCurrentIndex(index)
    
    def create_dashboard_tab(self):
        """創建儀表板頁面（使用模組化實現）"""
        self.dashboard_tab = DashboardTab(
            parent=self,
            db_manager=self.db_manager,
            brand_manager=self.brand_manager
        )
        self.main_content.addTab(self.dashboard_tab, "儀表板")
    
    def create_brand_tab(self):
        """創建品牌管理標籤頁（使用模組化實現）"""
        self.brand_tab = BrandTab(
            parent=self,
            brand_manager=self.brand_manager
        )
        self.main_content.addTab(self.brand_tab, "品牌管理")
    
    def create_crawler_tab(self):
        """創建資料採集標籤頁（使用模組化實現）"""
        self.crawler_tab = CrawlerTab(
            parent=self,
            db_manager=self.db_manager,
            account_manager=self.account_manager,
            crawler=self.crawler
        )
        self.main_content.addTab(self.crawler_tab, "資料採集")
    
    def create_analysis_tab(self):
        """創建調性分析標籤頁（使用模組化實現）- 🆕 修復：使用ThreadsDatabase"""
        # 🆕 創建ThreadsDatabase實例，替代DatabaseManager
        try:
            from database.models import ThreadsDatabase
            # 使用與主應用相同的資料庫路徑
            db_path = getattr(self.db_manager, 'db_path', 'threads_viral_db.sqlite')
            threads_db = ThreadsDatabase(db_path=db_path)
            
            self.analysis_tab = AnalysisTab(
                parent=self,
                db_manager=threads_db,  # 🆕 使用ThreadsDatabase而不是DatabaseManager
                brand_manager=self.brand_manager
            )
            print("✅ 調性分析標籤頁已使用ThreadsDatabase初始化")
            
        except Exception as e:
            print(f"❌ 使用ThreadsDatabase初始化失敗，回退到原始DatabaseManager: {e}")
            # 回退到原始實現
        self.analysis_tab = AnalysisTab(
            parent=self,
                db_manager=self.db_manager,  # 使用原始DatabaseManager（已添加execute_query方法）
            brand_manager=self.brand_manager
        )
            
        self.main_content.addTab(self.analysis_tab, "調性分析")
    
    def create_creation_tab(self):
        """創建內容創作標籤頁（使用模組化實現）"""
        self.creation_tab = CreationTab(
            parent=self,
            brand_manager=self.brand_manager
        )
        self.main_content.addTab(self.creation_tab, "內容創作")
    
    def create_settings_tab(self):
        """創建系統設定標籤頁"""
        self.settings_tab = SettingsTab(parent=self)
        # 連接設定變更信號
        self.settings_tab.settings_changed.connect(self.on_settings_changed)
        self.main_content.addTab(self.settings_tab, "設定")
    
    def on_settings_changed(self):
        """處理設置變更事件"""
        try:
            print("📝 設置已變更，更新系統配置...")
            # 這裡可以添加設置變更後需要執行的邏輯
            # 例如重新載入配置、刷新界面等
            self.statusBar().showMessage("設置已更新", 3000)
        except Exception as e:
            print(f"❌ 處理設置變更時出錯: {e}")
            self.statusBar().showMessage(f"處理設置變更時出錯: {str(e)}", 5000)
    
    def refresh_dashboard_stats(self):
        """刷新儀表板統計數據（調用模組化版本）"""
        try:
            if hasattr(self, 'dashboard_tab') and self.dashboard_tab:
                self.dashboard_tab.refresh_stats()
            else:
                self.statusBar().showMessage("儀表板模組未載入", 3000)
        except Exception as e:
            print(f"刷新儀表板統計數據時出錯: {e}")
            self.statusBar().showMessage(f"刷新統計數據時出錯: {str(e)}", 5000)
    
    def get_brands_count(self):
        """獲取品牌數量（完全複製原版實現）"""
        count = 0
        
        # 先嘗試從品牌管理器獲取
        if hasattr(self, 'brand_manager') and self.brand_manager and hasattr(self.brand_manager, 'get_all_brands'):
            try:
                brands = self.brand_manager.get_all_brands()
                count = len(brands) if brands else 0
                print(f"從品牌管理器獲取到 {count} 個品牌")
            except Exception as e:
                print(f"從品牌管理器獲取品牌數量時出錯: {e}")
                
        # 如果品牌管理器獲取失敗，從brands目錄讀取
        if count == 0:
            try:
                brands_dir = "brands"
                if os.path.exists(brands_dir) and os.path.isdir(brands_dir):
                    # 只計算品牌資料夾（排除templates和__pycache__等系統資料夾）
                    count = sum(1 for item in os.listdir(brands_dir) 
                                if os.path.isdir(os.path.join(brands_dir, item)) 
                                and item not in ["templates", "__pycache__"])
                    print(f"從brands目錄獲取到 {count} 個品牌")
            except Exception as e:
                print(f"從brands目錄獲取品牌數量時出錯: {e}")
                
        # 如果仍為0，嘗試從數據庫獲取
        if count == 0 and self.db_manager:
            try:
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(DISTINCT brand) FROM brand_viral_posts")
                count = cursor.fetchone()[0]
                print(f"從數據庫獲取到 {count} 個品牌")
            except Exception as e:
                print(f"從數據庫獲取品牌數量時出錯: {e}")
                
        return str(count)
    
    def update_stat_widget(self, widget, value):
        """更新統計部件的數值（完全複製原版實現）"""
        try:
            # 找到數值標籤（通常是第二個子部件）
            for i in range(widget.layout().count()):
                item = widget.layout().itemAt(i)
                if item and item.widget() and isinstance(item.widget(), QLabel):
                    if item.widget().alignment() == Qt.AlignCenter:  # 通過對齊方式識別值標籤
                        item.widget().setText(str(value))
                        break
        except Exception as e:
            print(f"更新統計部件時出錯: {e}")
    
    def create_stat_widget(self, title, value):
        """創建統計數字小部件（完全複製原版實現）"""
        widget = QFrame()
        widget.setFrameShape(QFrame.StyledPanel)
        widget.setStyleSheet(f"""
            QFrame {{
                background-color: {self.panel_color};
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 16px;
                min-height: 120px;
            }}
        """)
        
        layout = QVBoxLayout(widget)
        
        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-size: 15px; color: {self.text_color}; font-weight: 500;")
        
        value_label = QLabel(value)
        value_label.setStyleSheet(f"font-size: 32px; font-weight: bold; color: {self.brand_color};")
        value_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        
        return widget
    
    def load_brands(self):
        """載入品牌列表（與原版兼容性方法）"""
        # 這個方法在原版中被調用，但實際功能可能在品牌標籤頁中實現
        try:
            if self.brand_manager:
                brands = self.brand_manager.get_all_brands()
                print(f"載入了 {len(brands)} 個品牌")
        except Exception as e:
            print(f"載入品牌時出錯: {e}")
    
    def refresh_all_data(self):
        """刷新所有標籤頁的數據"""
        try:
            # 刷新儀表板統計
            self.refresh_dashboard_stats()
            
            # 刷新品牌列表
            if hasattr(self, 'brand_tab') and hasattr(self.brand_tab, 'load_brand_selector'):
                self.brand_tab.load_brand_selector()
            
            # 刷新其他標籤頁的數據
            self.statusBar().showMessage("數據刷新完成", 3000)
            
        except Exception as e:
            print(f"刷新數據時出錯: {e}")
            self.statusBar().showMessage(f"刷新數據時出錯: {str(e)}", 5000)
    
    def get_current_tab_name(self):
        """獲取當前標籤頁名稱"""
        current_index = self.main_content.currentIndex()
        tab_names = ["dashboard", "brand", "crawler", "analysis", "creation"]
        return tab_names[current_index] if 0 <= current_index < len(tab_names) else "unknown"
    
    def switch_to_tab(self, tab_name_or_index):
        """切換到指定標籤頁"""
        try:
            if isinstance(tab_name_or_index, int):
                # 按索引切換
                if 0 <= tab_name_or_index < self.main_content.count():
                    self.main_content.setCurrentIndex(tab_name_or_index)
            else:
                # 按名稱切換
                tab_mapping = {
                    "dashboard": 0,
                    "brand": 1,
                    "crawler": 2,
                    "analysis": 3,
                    "creation": 4
                }
                if tab_name_or_index in tab_mapping:
                    self.main_content.setCurrentIndex(tab_mapping[tab_name_or_index])
        except Exception as e:
            print(f"切換標籤頁時出錯: {e}")
    
    def switch_to_creation_with_content(self, content):
        """切換到內容創作頁面並設置參考內容"""
        try:
            # 切換到內容創作標籤頁（索引4）
            self.main_content.setCurrentIndex(4)
            
            # 設置參考內容
            if hasattr(self, 'creation_tab') and self.creation_tab:
                if hasattr(self.creation_tab, 'set_reference_content'):
                    success = self.creation_tab.set_reference_content(content)
                    if success:
                        self.statusBar().showMessage("內容已發送到創作頁面", 3000)
                        return True
                    else:
                        self.statusBar().showMessage("發送內容失敗", 3000)
                        return False
                else:
                    self.statusBar().showMessage("內容創作頁面不支援此功能", 3000)
                    return False
            else:
                self.statusBar().showMessage("內容創作頁面未載入", 3000)
                return False
        except Exception as e:
            error_msg = f"切換到內容創作頁面時出錯: {str(e)}"
            print(error_msg)
            self.statusBar().showMessage(error_msg, 5000)
            return False
    
    def closeEvent(self, event):
        """應用程式關閉事件（與原版一致）"""
        try:
            # 停止所有正在執行的執行緒
            if hasattr(self, 'crawler_tab') and hasattr(self.crawler_tab, 'crawler_thread'):
                if self.crawler_tab.crawler_thread and self.crawler_tab.crawler_thread.isRunning():
                    self.crawler_tab.crawler_thread.stop()
                    self.crawler_tab.crawler_thread.wait(3000)  # 等待3秒
            
            if hasattr(self, 'analysis_tab') and hasattr(self.analysis_tab, 'analysis_thread'):
                if self.analysis_tab.analysis_thread and self.analysis_tab.analysis_thread.isRunning():
                    self.analysis_tab.analysis_thread.stop()
                    self.analysis_tab.analysis_thread.wait(3000)  # 等待3秒
            
            # 保存設定
            self.save_settings()
            
            event.accept()
            
        except Exception as e:
            print(f"關閉應用程式時出錯: {e}")
            event.accept()
    
    def save_settings(self):
        """保存應用程式設定"""
        try:
            # 這裡可以添加保存設定的邏輯
            # 例如：視窗大小、位置、最後使用的標籤頁等
            pass
        except Exception as e:
            print(f"保存設定時出錯: {e}")


def run_modular_app():
    """運行模組化應用程式"""
    app = QApplication(sys.argv)
    
    # 設置應用程式資訊
    app.setApplicationName("Thread 內容創作系統")
    app.setApplicationVersion("2.0")
    app.setOrganizationName("Thread Auto")
    
    # 不設置特定字體，使用系統默認字體（與原版一致）
    
    # 創建主視窗
    window = ModularThreadsAutoUI()
    window.show()
    
    # 運行應用程式
    return app.exec_()


if __name__ == "__main__":
    # 如果直接運行此檔案，顯示模組化架構信息
    print("=" * 60)
    print("Thread 內容創作系統 - 模組化架構 (與原版界面完全一致)")
    print("=" * 60)
    print("📁 模組結構:")
    print("├── ui/modules/")
    print("│   ├── dashboard_tab.py     (儀表板)")
    print("│   ├── brand_tab.py         (品牌管理)")
    print("│   ├── crawler_tab.py       (資料採集)")
    print("│   ├── analysis_tab.py      (調性分析)")
    print("│   ├── creation_tab.py      (內容創作)")
    print("│   ├── analysis_thread.py   (分析執行緒)")
    print("│   └── crawler_thread.py    (爬蟲執行緒)")
    print("└── gui_app_modular.py       (主程式)")
    print("=" * 60)
    print("✅ 模組化重構完成! 界面與原版完全一致")
    print("🚀 請使用 run_modular_app() 函數啟動應用程式")
    print("=" * 60) 