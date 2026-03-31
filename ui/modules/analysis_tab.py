#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
調性分析標籤頁 - Thread 內容創作系統
提供爆文篩選、調性分析、內容預覽等功能
支援快速內容創作
"""

import os
import sys
import yaml
import json
import datetime
import logging
from typing import List, Dict, Optional, Any
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

# 🆕 NEW: 設定日誌
logger = logging.getLogger("analysis_tab")

# 常數配置
DEFAULT_ANALYSIS_LIMIT = 1000
DEFAULT_BATCH_SIZE = 100
DEFAULT_MIN_LIKES = 1000
IMAGE_CACHE_DIR = "temp_images"

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit,
                            QLineEdit, QLabel, QGroupBox, QSpinBox, QCheckBox,
                            QMessageBox, QProgressBar, QComboBox, QTabWidget,
                            QFormLayout, QSplitter, QDialog, QDialogButtonBox,
                            QScrollArea, QShortcut, QApplication, QDesktopWidget)
from PyQt5.QtCore import Qt, QTimer, QUrl, QSize
from PyQt5.QtGui import QFont, QKeySequence, QPixmap, QColor
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest
import os
import yaml
import json
import datetime
import hashlib
import traceback
import uuid

# 延遲導入的模組（避免循環導入）
def get_analysis_thread():
    from ui.modules.analysis_thread import AnalysisThread
    return AnalysisThread

def get_brand_prompt():
    from ai.prompt_manager import get_brand_relevance_batch_prompt
    from ai.ai_client_manager import ai_manager
    return get_brand_relevance_batch_prompt, ai_manager

def get_config_manager():
    from core.config import ConfigManager
    return ConfigManager

# 導入拆分的組件
from .analysis_components.continuous_view_dialog import ContinuousPostViewDialog
from .analysis_components.creation_mode_panel import CreationModePanel




class AnalysisTab(QWidget):
    """調性分析標籤頁"""
    
    def __init__(self, parent=None, db_manager=None, brand_manager=None):
        super().__init__(parent)
        self.parent = parent
        self.db_manager = db_manager
        self.brand_manager = brand_manager
        
        # 設置鍵盤焦點，讓標籤頁能接收鍵盤事件
        self.setFocusPolicy(Qt.StrongFocus)
        
        # 🆕 NEW: 核心屬性初始化 - 修復缺失屬性問題
        self.selected_brand = None  # 當前選中的品牌ID
        self.current_post_id = None  # 當前預覽的帖子ID（用於MediaManager）
        
        # 分析執行緒
        self.analysis_thread = None
        
        # 🆕 NEW: MediaManager初始化
        self.media_manager = None
        try:
            if self.db_manager:
                from core.media_manager import MediaManager
                self.media_manager = MediaManager(db_manager=self.db_manager)
                print("✅ AnalysisTab MediaManager初始化成功")
        except Exception as e:
            print(f"❌ AnalysisTab MediaManager初始化失敗: {e}")
        
        # UI元件引用
        self.brand_selector = None
        self.posts_table = None
        self.filter_selector = None
        self.min_likes_field = None
        self.limit_field = None
        self.exclude_filtered_checkbox = None
        self.progress_bar = None
        self.status_label = None
        self.detail_text = None
        self.start_analysis_btn = None
        self.stop_analysis_btn = None
        
        # 🆕 NEW: 搜尋和排序組件
        self.search_field = None
        self.sort_selector = None
        self.sort_label = None
        
        # 🆕 NEW: 預覽區域組件
        self.content_preview = None
        self.analysis_result = None
        self.media_group = None
        self.media_container_layout = None
        
        # 🆕 NEW: 創建圖片緩存目錄
        self.image_cache_dir = self.create_image_cache_dir()
        
        # 統一的字體設定
        self.standard_font = QFont()
        self.standard_font.setPointSize(12)  # 設定標準字體大小
        
        # 標準按鈕樣式（用於一般操作按鈕）
        self.standard_button_style = """
            QPushButton {
                padding: 6px 12px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: #f8f9fa;
                color: #333;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
            QPushButton:pressed {
                background-color: #dee2e6;
            }
        """
        
        # 開始分析按鈕的橙色樣式
        self.start_analysis_button_style = """
            QPushButton {
                background-color: #F39C12;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #E67E22;
            }
            QPushButton:pressed {
                background-color: #D35400;
            }
            QPushButton:disabled {
                background-color: #95A5A6;
                color: #7F8C8D;
            }
        """
        
        # 停止分析按鈕的桃紅色樣式
        self.stop_analysis_button_style = """
            QPushButton {
                background-color: #E91E63;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #C2185B;
            }
            QPushButton:pressed {
                background-color: #AD1457;
            }
            QPushButton:disabled {
                background-color: #95A5A6;
                color: #7F8C8D;
            }
        """
        
        self.setup_ui()
        self.load_initial_data()
        
        # 綁定事件
        if self.db_manager:
            self.load_brands_for_analysis()
        
        # 初始化當前篩選狀態
        self.current_topic_filter = None  # 記錄當前的主題篩選
        
        # 二創模式相關
        self.creation_mode_active = False
        self.creation_panel = None
        
        # 執行監控組件初始化
        self.progress_bar = QProgressBar()
        self.status_label = QLabel("待機中...")
        self.detail_text = QTextEdit()
        self.token_total_label = QLabel("0")
        self.token_posts_label = QLabel("0")
        self.token_average_label = QLabel("0")
        self.token_cost_label = QLabel("$0.0000")
        self.token_cost_twd_label = QLabel("NT$0.00")
        self.token_note_label = QLabel("尚未開始分析")
        
        # 隱藏這些組件，只在對話框中顯示
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)
        self.detail_text.setVisible(False)
    
    def setup_ui(self):
        """設置UI界面 - Apple風格極簡設計"""
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 直接使用調性分析主頁面，不再使用標籤頁
        analysis_main_tab = self.create_analysis_main_tab()
        layout.addWidget(analysis_main_tab)
    
    def create_analysis_main_tab(self):
        """創建調性分析主頁面（合併分析設定和爆文檢視）"""
        main_widget = QWidget()
        main_widget.setStyleSheet("""
            QWidget {
                background-color: #fafafa;
            }
        """)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setSpacing(16)
        main_layout.setContentsMargins(24, 24, 24, 12)  # 減少底部邊距
        
        # 先創建爆文列表和預覽區域（確保main_splitter先被創建）
        content_card = self.create_content_card()
        
        # 然後創建頂部控制區域（此時main_splitter已存在，二創模式按鈕可以安全使用）
        control_card = self.create_control_card()
        main_layout.addWidget(control_card)
        
        # 添加主要內容區域（給予更多空間）
        main_layout.addWidget(content_card, 1)  # 設置拉伸因子為1，佔用剩餘空間
        
        return main_widget
    
    def create_control_card(self):
        """創建頂部控制卡片 - Apple極簡無邊框設計"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: white;
                border: none;
            }
        """)
        # 移除固定高度，改為動態調整
        card.setMinimumHeight(100)  # 設置最小高度而非固定高度
        
        layout = QVBoxLayout(card)
        layout.setSpacing(16)  # 增加間距
        layout.setContentsMargins(24, 20, 24, 20)  # 增加上下內邊距
        
        # 主操作區域（一行搞定）
        main_row = QHBoxLayout()
        main_row.setSpacing(16)
        
        # 品牌選擇（緊湊設計）
        brand_section = self.create_compact_brand_section()
        main_row.addWidget(brand_section)
        
        # 顯示內容篩選
        filter_section = self.create_compact_filter_section()
        main_row.addWidget(filter_section)
        
        # 關鍵字搜尋條
        search_section = self.create_search_section()
        main_row.addWidget(search_section)
        
        # 彈性空間
        main_row.addStretch()
        
        # 進階設定按鈕 - 移到最左邊
        advanced_btn = self.create_advanced_settings_button()
        main_row.addWidget(advanced_btn)
        
        # 📊 執行監控按鈕（新增）
        execution_monitor_btn = self.create_execution_monitor_button()
        main_row.addWidget(execution_monitor_btn)
        
        # 🚀 啟動二創模式按鈕（新增）
        creation_mode_btn = self.create_creation_mode_button()
        main_row.addWidget(creation_mode_btn)
        
        # 主操作按鈕（突出設計）- 保持原始大小
        action_section = self.create_primary_action_button()
        main_row.addWidget(action_section)
        
        layout.addLayout(main_row)
        
        # 進階設定區域（可收合）
        self.advanced_section = self.create_advanced_section()
        layout.addWidget(self.advanced_section)
        
        return card

    def create_compact_brand_section(self):
        """創建緊湊的品牌選擇區域"""
        section = QWidget()
        layout = QHBoxLayout(section)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 簡潔標籤 - 與creation_tab.py保持一致
        label = QLabel("品牌")
        label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 500;
                margin: 0;
                min-width: 30px;
            }
        """)
        layout.addWidget(label)
        
        # 品牌選擇器 - 與creation_tab.py完全一致的樣式
        self.brand_selector = QComboBox()
        self.brand_selector.addItem("選擇品牌...")
        self.brand_selector.setStyleSheet("""
            QComboBox {
                padding: 6px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                min-width: 200px;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
            }
        """)
        self.load_brands_for_analysis()
        self.brand_selector.currentIndexChanged.connect(self.on_brand_changed_for_analysis)
        layout.addWidget(self.brand_selector)
        
        return section

    def create_compact_filter_section(self):
        """創建緊湊的篩選區域"""
        section = QWidget()
        layout = QHBoxLayout(section)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 簡潔標籤
        label = QLabel("顯示")
        label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 500;
                margin: 0;
                min-width: 30px;
            }
        """)
        layout.addWidget(label)
        
        # 篩選選擇器 - 與品牌選單保持一致的樣式
        self.filter_selector = QComboBox()
        self.filter_selector.addItem("未分析爆文")
        self.filter_selector.addItem("所有爆文")
        self.filter_selector.addItem("已分析爆文")
        self.filter_selector.addItem("高相關性 (≥70分)")
        self.filter_selector.addItem("低相關性 (<70分)")
        self.filter_selector.addItem("創作文")
        self.filter_selector.addItem("我的最愛")  # 🆕 NEW: 添加我的最愛選項
        self.filter_selector.setCurrentIndex(1)  # 設置預設值為"所有爆文"
        self.filter_selector.setStyleSheet("""
            QComboBox {
                padding: 6px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                min-width: 140px;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
            }
        """)
        self.filter_selector.currentIndexChanged.connect(self.filter_posts)
        self.filter_selector.currentIndexChanged.connect(self.on_filter_changed)  # 監聽篩選變化
        layout.addWidget(self.filter_selector)
        
        return section
        
    def on_filter_changed(self, index):
        """篩選選項變更時的處理 - 動態替換排序選擇器內容"""
        if not hasattr(self, 'sort_selector'):
            return
            
        # 保存當前選擇（如果有的話）
        current_sort_data = self.sort_selector.currentData() if self.sort_selector.count() > 0 else None
        
        # 清空現有選項
        self.sort_selector.clear()
        
        if index == 5:  # 創作文
            # 修改標籤為"狀態"
            if hasattr(self, 'sort_label'):
                self.sort_label.setText("狀態:")
                
            # 替換為狀態選項
            self.sort_selector.addItem("全部狀態", "all")
            self.sort_selector.addItem("可發布", "ready")
            self.sort_selector.addItem("待審核", "review")
            self.sort_selector.addItem("草稿", "draft")
            self.sort_selector.addItem("我的最愛", "favorite")
            self.sort_selector.setCurrentIndex(0)  # 預設選擇"全部狀態"
            
            # 🆕 NEW: 顯示刪除創作文按鈕
            if hasattr(self, 'delete_polished_btn'):
                self.delete_polished_btn.setVisible(True)
        else:
            # 恢復標籤為"排序"
            if hasattr(self, 'sort_label'):
                self.sort_label.setText("排序:")
                
            # 恢復為原本的排序選項
            self.sort_selector.addItem("讚數 (高到低)", "like_count_desc")
            self.sort_selector.addItem("讚數 (低到高)", "like_count_asc")
            self.sort_selector.addItem("評分 (高到低)", "score_desc")
            self.sort_selector.addItem("評分 (低到高)", "score_asc")
            self.sort_selector.addItem("發布時間 (新到舊)", "time_desc")
            self.sort_selector.addItem("發布時間 (舊到新)", "time_asc")
            self.sort_selector.addItem("用戶名 (A-Z)", "user_asc")
            self.sort_selector.addItem("用戶名 (Z-A)", "user_desc")
            self.sort_selector.addItem("有主題優先", "topics_first")
            self.sort_selector.addItem("無主題優先", "no_topics_first")
            
            # 嘗試恢復之前的選擇
            if current_sort_data:
                for i in range(self.sort_selector.count()):
                    if self.sort_selector.itemData(i) == current_sort_data:
                        self.sort_selector.setCurrentIndex(i)
                        break
            
            # 🆕 NEW: 隱藏刪除創作文按鈕
            if hasattr(self, 'delete_polished_btn'):
                self.delete_polished_btn.setVisible(False)

    def create_search_section(self):
        """創建搜尋區域（Apple風格）"""
        section = QWidget()
        layout = QHBoxLayout(section)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 搜尋標籤
        search_label = QLabel("🔍")
        search_label.setStyleSheet("""
            QLabel {
                color: #9aa0a6;
                font-size: 16px;
                margin: 0;
            }
        """)
        layout.addWidget(search_label)
        
        # 搜尋輸入框
        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("搜尋爆文內容...")
        self.search_field.setStyleSheet("""
            QLineEdit {
                padding: 6px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 13px;
                background-color: #f8f9fa;
                min-width: 200px;
            }
            QLineEdit:hover {
                background-color: white;
                border-color: #1E6E5F;
            }
            QLineEdit:focus {
                background-color: white;
                border-color: #1E6E5F;
                outline: none;
            }
        """)
        # 連接搜尋事件
        self.search_field.textChanged.connect(self.on_search_text_changed)
        self.search_field.returnPressed.connect(self.perform_search)
        layout.addWidget(self.search_field)
        
        return section

    def create_advanced_settings_button(self):
        """創建進階設定按鈕 - Apple風格輔助按鈕，較小尺寸"""
        self.advanced_btn = QPushButton("進階")
        self.advanced_btn.setToolTip("顯示/隱藏進階設定")
        self.advanced_btn.setCheckable(True)
        self.advanced_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #e8eaed;
                border-radius: 4px;
                padding: 6px 12px;
                font-size: 12px;
                color: #5f6368;
                font-weight: 400;
                min-width: 50px;
                min-height: 32px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #1E6E5F;
            }
            QPushButton:checked {
                background-color: #1E6E5F;
                border-color: #1E6E5F;
                color: white;
            }
            QPushButton:checked:hover {
                background-color: #4BAEA0;
                border-color: #4BAEA0;
            }
        """)
        self.advanced_btn.clicked.connect(self.toggle_advanced_settings)
        return self.advanced_btn

    def create_creation_mode_button(self):
        """創建二創模式按鈕 - Apple風格次要按鈕"""
        self.creation_mode_btn = QPushButton("🚀 二創模式")
        self.creation_mode_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #5f6368;
                border: 1px solid #e8eaed;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 500;
                min-width: 100px;
                min-height: 40px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #e8eaed;
            }
            QPushButton:checked {
                background-color: #1E6E5F;
                border-color: #1E6E5F;
                color: white;
            }
            QPushButton:checked:hover {
                background-color: #4BAEA0;
                border-color: #4BAEA0;
            }
        """)
        self.creation_mode_btn.setCheckable(True)
        self.creation_mode_btn.clicked.connect(self.toggle_creation_mode)
        return self.creation_mode_btn

    def create_execution_monitor_button(self):
        """創建執行監控按鈕 - Apple風格輔助按鈕，低調設計"""
        self.execution_monitor_btn = QPushButton("執行監控")
        self.execution_monitor_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #5f6368;
                border: 1px solid #e8eaed;
                border-radius: 4px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 400;
                min-width: 70px;
                min-height: 32px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #3c4043;
            }
            QPushButton:pressed {
                background-color: #e8eaed;
            }
        """)
        self.execution_monitor_btn.clicked.connect(self.show_execution_monitor)
        return self.execution_monitor_btn

    def toggle_creation_mode(self, active=None):
        """切換二創模式"""
        if active is None:
            active = self.creation_mode_btn.isChecked()
        
        self.creation_mode_active = active
        
        if active:
            self.activate_creation_mode()
        else:
            self.deactivate_creation_mode()
            
    def activate_creation_mode(self):
        """啟動二創模式 - 動態滑出右側面板"""
        try:
            # 檢查並確保必要組件已初始化
            if not hasattr(self, 'main_splitter') or self.main_splitter is None:
                # 如果main_splitter還沒創建，說明UI還沒完全初始化
                # 我們需要等待一下或重新檢查
                from PyQt5.QtCore import QTimer
                
                def retry_activation():
                    if hasattr(self, 'main_splitter') and self.main_splitter is not None:
                        self.activate_creation_mode()
                    else:
                        QMessageBox.warning(self, "錯誤", "界面尚未完全載入，請稍後再試或重新載入頁面")
                
                # 延遲200ms後重試
                QTimer.singleShot(200, retry_activation)
                return
                
            # 更新按鈕狀態
            if hasattr(self, 'creation_mode_btn') and self.creation_mode_btn:
                self.creation_mode_btn.setText("🔽 關閉模式")
                self.creation_mode_btn.setChecked(True)
            
            # 隱藏"發送到內容創作"按鈕
            if hasattr(self, 'send_to_creation_btn') and self.send_to_creation_btn:
                self.send_to_creation_btn.setVisible(False)
            
            # 如果二創面板不存在，創建它
            if not self.creation_panel:
                try:
                    self.creation_panel = CreationModePanel(
                        parent=self,
                        db_manager=self.db_manager,
                        brand_manager=self.brand_manager
                    )
                    
                    # 連接信號
                    self.creation_panel.save_draft.connect(self.on_draft_saved)
                    self.creation_panel.save_to_database.connect(self.on_content_saved_to_db)
                    self.creation_panel.content_generated.connect(self.on_content_generated)
                    
                except Exception as e:
                    QMessageBox.warning(self, "錯誤", f"創建二創面板失敗: {str(e)}")
                    if hasattr(self, 'creation_mode_btn') and self.creation_mode_btn:
                        self.creation_mode_btn.setText("🚀 二創模式")
                        self.creation_mode_btn.setChecked(False)
                    # 恢復"發送到內容創作"按鈕顯示
                    if hasattr(self, 'send_to_creation_btn') and self.send_to_creation_btn:
                        self.send_to_creation_btn.setVisible(True)
                    return
            
            # 檢查分割器是否正常
            if self.main_splitter.count() < 2:
                QMessageBox.warning(self, "錯誤", "主分割器組件不完整，請重新載入頁面")
                if hasattr(self, 'creation_mode_btn') and self.creation_mode_btn:
                    self.creation_mode_btn.setText("🚀 二創模式")
                    self.creation_mode_btn.setChecked(False)
                return
                
            # 添加到分割器
            self.main_splitter.addWidget(self.creation_panel)
            
            # 調整分割器比例：左側30%，中間40%，右側30%
            total_width = self.main_splitter.width()
            if total_width > 0:
                self.main_splitter.setSizes([
                    int(total_width * 0.3),  # 爆文列表
                    int(total_width * 0.4),  # 內容預覽
                    int(total_width * 0.3)   # 二創面板
                ])
            else:
                # 如果寬度為0，使用預設比例
                self.main_splitter.setSizes([300, 400, 300])
            
            # 確保二創面板可見
            self.creation_panel.show()
            
            # 如果有選中的爆文，載入到二創面板
            if hasattr(self, 'posts_table') and self.posts_table:
                current_row = self.posts_table.currentRow()
                if current_row >= 0:
                    self.load_current_post_to_creation_panel(current_row)
            
            # 更新狀態
            self.creation_mode_active = True
            
            # 記錄日誌
            if hasattr(self, 'add_analysis_log'):
                self.add_analysis_log("✨ 二創模式已啟動")
            
        except Exception as e:
            error_msg = f"啟動二創模式時出錯: {str(e)}"
            QMessageBox.warning(self, "錯誤", error_msg)
            
            # 重置按鈕狀態
            if hasattr(self, 'creation_mode_btn') and self.creation_mode_btn:
                self.creation_mode_btn.setText("🚀 二創模式")
                self.creation_mode_btn.setChecked(False)
                
            self.creation_mode_active = False
            
            # 輸出詳細錯誤到控制台
            import traceback
            print(f"二創模式啟動錯誤詳情: {traceback.format_exc()}")
            
    def deactivate_creation_mode(self):
        """關閉二創模式"""
        try:
            # 更新按鈕狀態
            if hasattr(self, 'creation_mode_btn') and self.creation_mode_btn:
                self.creation_mode_btn.setText("🚀 二創模式")
                self.creation_mode_btn.setChecked(False)
            
            # 移除二創面板
            if self.creation_panel:
                self.creation_panel.setParent(None)
                # 不要刪除面板，保留草稿等狀態
                
            # 恢復雙欄布局 - 6:4比例
            if hasattr(self, 'main_splitter') and self.main_splitter and self.main_splitter.count() >= 2:
                total_width = self.main_splitter.width()
                if total_width > 0:
                    self.main_splitter.setSizes([
                        int(total_width * 0.6),  # 爆文列表 60%
                        int(total_width * 0.4)   # 內容預覽 40%
                    ])
                else:
                    # 使用預設比例 - 6:4
                    self.main_splitter.setSizes([600, 400])
                    
            # 更新狀態
            self.creation_mode_active = False
                
            # 記錄日誌
            if hasattr(self, 'add_analysis_log'):
                self.add_analysis_log("🔽 二創模式已關閉")
            
        except Exception as e:
            error_msg = f"關閉二創模式時出錯: {str(e)}"
            QMessageBox.warning(self, "錯誤", error_msg)
            
            # 輸出詳細錯誤到控制台
            import traceback
            print(f"二創模式關閉錯誤詳情: {traceback.format_exc()}")
    
    def load_current_post_to_creation_panel(self, row):
        """載入當前選中的爆文到二創面板"""
        try:
            if not self.creation_panel or row < 0 or row >= self.posts_table.rowCount():
                return
                
            # 獲取選中的爆文數據
            username = self.posts_table.item(row, 0).text()
            content_preview = self.posts_table.item(row, 1).text()
            like_count = self.posts_table.item(row, 2).text()
            
            # 從資料庫獲取完整數據
            brand_text = self.brand_selector.currentText()
            if brand_text == "選擇品牌...":
                return
                
            brand_id = self.get_brand_id_from_display_text(brand_text)
            
            # 檢查當前過濾選項，判斷是否是創作文
            filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
            
            if filter_index == 5:  # 創作文
                # 對於創作文，直接使用預覽內容，不查詢 posts 表
                post_data = {
                    'username': username,
                    'like_count': '0',  # 創作文沒有讚數
                    'text': content_preview,
                    'reply_count': 0,
                    'created_at': ''
                }
            else:
                # 對於一般爆文，構建爆文數據
                post_data = {
                    'username': username,
                    'like_count': like_count.replace(',', ''),
                    'text': content_preview  # 先用預覽內容
                }
                
                # 嘗試從資料庫獲取完整內容（僅限一般爆文）
                if self.db_manager:
                    try:
                        # 確保 like_count 是數字
                        try:
                            like_count_int = int(post_data['like_count'])
                        except ValueError:
                            # 如果無法轉換為整數，跳過資料庫查詢
                            print(f"讚數不是數字，跳過資料庫查詢: {post_data['like_count']}")
                            self.creation_panel.load_post_content(post_data)
                            return
                        
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        cursor.execute("""
                            SELECT text, reply_count, created_at 
                            FROM posts 
                            WHERE username = ? AND like_count = ?
                            ORDER BY created_at DESC
                            LIMIT 1
                        """, (username, like_count_int))
                        
                        result = cursor.fetchone()
                        if result:
                            post_data['text'] = result[0] or content_preview
                            post_data['reply_count'] = result[1]
                            post_data['created_at'] = result[2]
                            
                    except Exception as e:
                        print(f"獲取完整爆文內容時出錯: {e}")
            
            # 載入到二創面板
            self.creation_panel.load_post_content(post_data)
            
        except Exception as e:
            print(f"載入爆文到二創面板時出錯: {e}")
    
    def on_draft_saved(self, content, metadata):
        """草稿儲存事件處理"""
        self.add_analysis_log(f"💾 草稿已儲存：{content[:30]}...")
        
    def on_content_saved_to_db(self, content, metadata):
        """內容存入資料庫事件處理 - 實際儲存到 polished_posts 表"""
        try:
            if not self.db_manager:
                QMessageBox.warning(self, "錯誤", "資料庫管理器未初始化")
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 生成唯一ID
            polished_id = str(uuid.uuid4())
            
            # 獲取原始爆文資訊
            original_post = metadata.get('original_post', {})
            original_text = original_post.get('text', '')
            brand_text = self.brand_selector.currentText()
            brand_id = self.get_brand_id_from_display_text(brand_text) if brand_text != "選擇品牌..." else None
            
            # 將標記狀態轉換為資料庫狀態
            mark_status = metadata.get('mark_status', 'draft')
            db_status = {
                'publishable': 'ready',
                'review': 'review',
                'draft': 'draft',
                'favorite': 'favorite'
            }.get(mark_status, 'draft')
            
            created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 插入到 polished_posts 表 - 移除metadata欄位依賴
            cursor.execute("""
                INSERT INTO polished_posts 
                (id, post_id, original_text, polished_text, brand, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                polished_id,
                None,  # post_id為空，因為這是二創內容
                original_text,  # original_text存放原始爆文
                content,  # polished_text存放二創後的內容
                brand_id,
                created_at,
                db_status
            ))
            
            # 提交事務
            conn.commit()
            
            # 記錄日誌
            self.add_analysis_log(f"🗄️ 內容已存入資料庫 (polished_posts)：{content[:30]}...")
            
            # 顯示成功訊息
            status_text = {
                'ready': '可發文',
                'review': '待審核',
                'draft': '草稿',
                'favorite': '我的最愛'
            }.get(db_status, '草稿')
            
            QMessageBox.information(self, "成功", f"內容已成功存入資料庫\n狀態：{status_text}")
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_msg = f"存入資料庫失敗: {str(e)}"
            print(error_msg)
            self.add_analysis_log(f"❌ 資料庫儲存失敗：{str(e)}")
            QMessageBox.warning(self, "錯誤", error_msg)
    
    def on_content_generated(self, content):
        """AI內容生成完成事件處理"""
        self.add_analysis_log(f"🤖 AI生成完成：{content[:30]}...")

    def create_primary_action_button(self):
        """創建主操作按鈕 - Apple風格主要按鈕"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 開始分析按鈕（主要操作）- 統一樣式
        self.start_analysis_btn = QPushButton("🚀 開始分析")
        self.start_analysis_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
                min-width: 100px;
                min-height: 40px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
            QPushButton:disabled {
                background-color: #F1F3F4;
                color: #9AA0A6;
                border: 1px solid #e8eaed;
            }
        """)
        self.start_analysis_btn.clicked.connect(self.start_analysis)
        layout.addWidget(self.start_analysis_btn)
        
        # 停止分析按鈕（初始隱藏）- 統一樣式
        self.stop_analysis_btn = QPushButton("⏹ 停止")
        self.stop_analysis_btn.setStyleSheet("""
            QPushButton {
                background-color: #ea4335;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
                min-width: 100px;
                min-height: 40px;
            }
            QPushButton:hover {
                background-color: #f28b82;
            }
            QPushButton:pressed {
                background-color: #d33b2c;
            }
        """)
        self.stop_analysis_btn.clicked.connect(self.stop_analysis)
        self.stop_analysis_btn.setEnabled(False)
        self.stop_analysis_btn.setVisible(False)
        layout.addWidget(self.stop_analysis_btn)
        
        return section

    def create_advanced_section(self):
        """創建進階設定區域 - 水平排列，與品牌選單格式一致，增加高度"""
        section = QWidget()
        section.setVisible(False)  # 預設隱藏
        section.setStyleSheet("""
            QWidget {
                background-color: white;
                border: none;
                margin: 0;
                padding: 0;
            }
        """)
        section.setMinimumHeight(50)  # 設置足夠的最小高度
        
        layout = QHBoxLayout(section)
        layout.setSpacing(20)  # 增加間距
        layout.setContentsMargins(0, 16, 0, 16)  # 增加上下內邊距
        
        # 最低讚數選擇器
        likes_section = self.create_advanced_selector("最低讚數", "min_likes")
        layout.addWidget(likes_section)
        
        # API批次大小選擇器
        batch_section = self.create_advanced_selector("API批次大小", "batch_size")
        layout.addWidget(batch_section)
        

        
        # 排除選項選擇器
        exclude_section = self.create_advanced_selector("排除選項", "exclude")
        layout.addWidget(exclude_section)
        
        layout.addStretch()
        
        return section

    def create_advanced_selector(self, label_text, field_type):
        """創建進階設定選擇器 - 與品牌選單格式一致，增加高度"""
        section = QWidget()
        layout = QVBoxLayout(section)  # 改為垂直布局，仿照品牌選擇的樣式
        layout.setSpacing(6)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 標籤 - 與品牌選單樣式一致
        label = QLabel(label_text)
        label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 500;
                margin: 0 0 4px 0;
            }
        """)
        layout.addWidget(label)
        
        # 根據類型創建不同的輸入元件
        if field_type == "min_likes":
            # 最低讚數 - 使用ComboBox樣式的SpinBox
            self.min_likes_field = QSpinBox()
            self.min_likes_field.setRange(0, 100000)
            self.min_likes_field.setValue(1000)
            self.min_likes_field.setSuffix(" 讚")
            field = self.min_likes_field
            
        elif field_type == "batch_size":
            # API批次大小 - 使用ComboBox樣式的SpinBox
            self.batch_size_field = QSpinBox()
            self.batch_size_field.setRange(10, 50)
            self.batch_size_field.setValue(50)
            self.batch_size_field.setSuffix(" 篇")
            field = self.batch_size_field
            
        elif field_type == "exclude":
            # 排除選項 - 使用ComboBox
            self.exclude_selector = QComboBox()
            self.exclude_selector.addItem("排除已分析", True)
            self.exclude_selector.addItem("包含已分析", False)
            field = self.exclude_selector
            # 保持原checkbox以向後相容
            self.exclude_filtered_checkbox = QCheckBox()
            self.exclude_filtered_checkbox.setChecked(True)
            self.exclude_filtered_checkbox.setVisible(False)
            
            # 連接ComboBox變化到checkbox
            def on_exclude_changed(index):
                checked = self.exclude_selector.currentData()
                self.exclude_filtered_checkbox.setChecked(checked)
            self.exclude_selector.currentIndexChanged.connect(on_exclude_changed)
        
        # 統一樣式 - 與品牌選單完全一致，增加高度
        unified_style = """
            QComboBox, QSpinBox {
                padding: 8px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                min-width: 120px;
                min-height: 20px;
            }
            QComboBox:focus, QSpinBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QComboBox:hover, QSpinBox:hover {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
            }
        """
        field.setStyleSheet(unified_style)
        layout.addWidget(field)
        
        return section

    def create_preview_section(self):
        """創建預覽區域 - Apple極簡設計"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(16)  # 減少間距
        layout.setContentsMargins(24, 24, 20, 16)  # 調整內邊距
        
        # 標題區域 - 簡化設計
        header_layout = QHBoxLayout()
        
        preview_label = QLabel("內容預覽")
        preview_label.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0;
            }
        """)
        header_layout.addWidget(preview_label)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # 創建滾動區域 - 移除邊框，簡化設計
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)
        self.preview_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.preview_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background-color: #BDC3C7;
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #95A5A6;
            }
            QScrollBar:horizontal {
                background-color: transparent;
                height: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:horizontal {
                background-color: #BDC3C7;
                border-radius: 3px;
                min-width: 20px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #95A5A6;
            }
            QScrollBar::add-line, QScrollBar::sub-line {
                width: 0px;
                height: 0px;
            }
        """)
        
        # 預覽容器 - 改善內邊距
        self.preview_container = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_container)
        self.preview_layout.setSpacing(20)  # 增加間距，符合Apple設計
        self.preview_layout.setContentsMargins(0, 4, 12, 20)  # 調整內邊距
        
        # 初始化預覽區域內容
        self.setup_preview_area()
        
        self.preview_scroll.setWidget(self.preview_container)
        layout.addWidget(self.preview_scroll)
        
        # 底部操作區域 - 新設計的發送到創作按鈕
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(12)
        bottom_layout.setContentsMargins(0, 12, 0, 0)
        
        # 發送到創作按鈕 - 重新設計
        self.send_to_creation_btn = QPushButton("📝 發送到內容創作")
        self.send_to_creation_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 20px;
                font-size: 13px;
                font-weight: 600;
                min-width: 140px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
            QPushButton:disabled {
                background-color: #f1f3f4;
                color: #9aa0a6;
            }
        """)
        self.send_to_creation_btn.clicked.connect(self.send_current_to_creation)
        self.send_to_creation_btn.setEnabled(False)
        
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.send_to_creation_btn)
        
        layout.addLayout(bottom_layout)
        
        return section

    def create_status_card(self):
        """創建底部狀態卡片 - 優化設計"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 16px;
                border: none;
            }
        """)
        card.setFixedHeight(70)  # 增加高度
        
        layout = QHBoxLayout(card)
        layout.setSpacing(24)  # 增加間距
        layout.setContentsMargins(32, 20, 32, 20)  # 增加內邊距
        
        # 已載入狀態
        status_section = QHBoxLayout()
        status_section.setSpacing(12)
        
        self.status_icon = QLabel("📊")
        self.status_icon.setStyleSheet("font-size: 24px;")  # 增大圖標
        status_section.addWidget(self.status_icon)
        
        self.posts_status_label = QLabel("已載入 0 篇爆文")
        self.posts_status_label.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 15px;
                font-weight: 600;
                margin: 0;
            }
        """)
        status_section.addWidget(self.posts_status_label)
        
        layout.addLayout(status_section)
        
        layout.addStretch()
        
        # 檢視詳情提示
        tip_label = QLabel("💡 選擇爆文查看完整內容，使用排序功能重新排列顯示順序")
        tip_label.setStyleSheet("""
            QLabel {
                color: #9aa0a6;
                font-size: 13px;
                font-style: italic;
                margin: 0;
            }
        """)
        layout.addWidget(tip_label)
        
        return card

    def setup_preview_area(self):
        """設置預覽區域的初始內容 - Apple風格精緻設計"""
        # 清空現有內容
        for i in reversed(range(self.preview_layout.count())):
            item = self.preview_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        # 1. 完整內容區域 - 動態高度調整
        self.content_group = QWidget()
        content_layout = QVBoxLayout(self.content_group)
        content_layout.setSpacing(12)  # 標籤和內容之間的間距
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 🆕 NEW: 內容標題行（包含標籤和愛心按鈕）
        content_header = QWidget()
        content_header_layout = QHBoxLayout(content_header)
        content_header_layout.setContentsMargins(0, 0, 0, 0)
        content_header_layout.setSpacing(8)
        
        content_label = QLabel("完整內容")
        content_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 600;
                margin: 0 0 4px 0;
            }
        """)
        content_header_layout.addWidget(content_label)
        content_header_layout.addStretch()
        
        # 🆕 NEW: 愛心收藏按鈕
        self.favorite_btn = QPushButton("♡")
        self.favorite_btn.setToolTip("點擊收藏/取消收藏")
        self.favorite_btn.setFixedSize(32, 32)  # 🔧 修復: 增加寬度避免被裁切
        self.favorite_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #5f6368;
                font-size: 18px;
                border-radius: 16px;
                text-align: center;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                color: #ea4335;
            }
            QPushButton:pressed {
                background-color: #e8eaed;
            }
        """)
        self.favorite_btn.clicked.connect(self.toggle_favorite)
        self.favorite_btn.setVisible(False)  # 初始隱藏
        
        content_header_layout.addWidget(self.favorite_btn)
        content_layout.addWidget(content_header)
        
        self.content_preview = QTextEdit()
        self.content_preview.setReadOnly(True)
        # 移除固定高度，讓內容區域可以動態擴展
        self.content_preview.setMinimumHeight(180)
        self.content_preview.setPlainText("選擇爆文以查看完整內容...")
        self.content_preview.setStyleSheet("""
            QTextEdit {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                padding: 20px;
                font-size: 14px;
                line-height: 1.6;
                background-color: #fafafa;
                color: #3c4043;
            }
            QTextEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background-color: #BDC3C7;
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #95A5A6;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        content_layout.addWidget(self.content_preview)
        self.preview_layout.addWidget(self.content_group, 2)  # 給內容區域更多空間權重
        
        # 2. 圖片預覽區域（動態顯示，自適應高度）
        self.media_group = QWidget()
        media_layout = QVBoxLayout(self.media_group)
        media_layout.setSpacing(12)
        media_layout.setContentsMargins(0, 0, 0, 0)
        
        media_label = QLabel("媒體預覽")
        media_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 600;
                margin: 0 0 4px 0;
            }
        """)
        media_layout.addWidget(media_label)
        
        # 修改滾動區域設置 - 支援水平滾動，自適應高度
        self.media_scroll = QScrollArea()
        self.media_scroll.setWidgetResizable(True)
        # 移除固定最大高度，讓它自適應內容
        self.media_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.media_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # 禁用垂直滾軸
        self.media_scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                background-color: #fafafa;
            }
            QScrollBar:horizontal {
                background-color: transparent;
                height: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal {
                background-color: #BDC3C7;
                border-radius: 4px;
                min-width: 20px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #95A5A6;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
                height: 0px;
            }
        """)
        
        self.media_container = QWidget()
        self.media_container_layout = QHBoxLayout(self.media_container)
        self.media_container_layout.setSpacing(12)
        self.media_container_layout.setContentsMargins(16, 16, 16, 16)
        
        self.media_scroll.setWidget(self.media_container)
        media_layout.addWidget(self.media_scroll)
        
        # 初始隱藏圖片預覽區域
        self.media_group.setVisible(False)
        self.preview_layout.addWidget(self.media_group, 0)  # 圖片區域不佔用彈性空間
        
        # 3. AI分析結果區域 - 動態調整，可以填充剩餘空間
        self.analysis_group = QWidget()
        analysis_layout = QVBoxLayout(self.analysis_group)
        analysis_layout.setSpacing(12)
        analysis_layout.setContentsMargins(0, 0, 0, 0)
        
        analysis_label = QLabel("AI 分析結果")
        analysis_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 600;
                margin: 0 0 4px 0;
            }
        """)
        analysis_layout.addWidget(analysis_label)
        
        self.analysis_result = QLabel("尚未分析")
        self.analysis_result.setWordWrap(True)
        self.analysis_result.setTextFormat(Qt.RichText)  # 支援富文本
        self.analysis_result.setOpenExternalLinks(False)  # 不直接打開外部連結，而是自定義處理
        self.analysis_result.linkActivated.connect(self.on_analysis_link_clicked)  # 連結點擊處理
        self.analysis_result.setStyleSheet("""
            QLabel {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                padding: 20px;
                background-color: #fafafa;
                color: #5f6368;
                font-size: 13px;
                line-height: 1.5;
                min-height: 60px;
            }
        """)
        analysis_layout.addWidget(self.analysis_result)
        self.preview_layout.addWidget(self.analysis_group, 1)  # 給分析結果區域一定的彈性空間
        
        # 創建圖片緩存目錄
        self.create_image_cache_dir()
    
    def create_image_cache_dir(self):
        """創建圖片緩存目錄"""
        self.image_cache_dir = os.path.join(os.getcwd(), IMAGE_CACHE_DIR)
        os.makedirs(self.image_cache_dir, exist_ok=True)

    def on_post_selection_changed(self, selected, deselected):
        """當爆文選擇變更時調用"""
        print("🔍 [DEBUG] on_post_selection_changed 被調用")  # 🆕 NEW: 調試信息
        
        selected_indexes = self.posts_table.selectionModel().selectedRows()
        print(f"🔍 [DEBUG] 選中的行數: {len(selected_indexes)}")  # 🆕 NEW: 調試信息
        
        if selected_indexes:
            row = selected_indexes[0].row()
            print(f"🔍 [DEBUG] 選中的行索引: {row}")  # 🆕 NEW: 調試信息
            self.update_preview_area(row)
            self.send_to_creation_btn.setEnabled(True)
            self.view_detail_btn.setEnabled(True)
            
            # 🆕 NEW: 根據當前過濾選項啟用/禁用刪除創作文按鈕
            if hasattr(self, 'delete_polished_btn') and hasattr(self, 'filter_selector'):
                filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
                if filter_index == 5:  # 創作文模式
                    self.delete_polished_btn.setEnabled(True)
                else:
                    self.delete_polished_btn.setEnabled(False)
            
            # 🆕 NEW: 啟用/禁用刪除爆文按鈕（除了創作文模式）
            if hasattr(self, 'delete_post_btn') and hasattr(self, 'filter_selector'):
                filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
                if filter_index != 5:  # 非創作文模式
                    self.delete_post_btn.setEnabled(True)
                else:
                    self.delete_post_btn.setEnabled(False)
            
            # 如果二創模式啟動，同步載入到二創面板
            if self.creation_mode_active and self.creation_panel:
                self.load_current_post_to_creation_panel(row)
                
        else:
            print("🔍 [DEBUG] 沒有選中任何行，清空預覽區域")  # 🆕 NEW: 調試信息
            self.clear_preview_area()
            self.send_to_creation_btn.setEnabled(False)
            self.view_detail_btn.setEnabled(False)
            
            # 🆕 NEW: 禁用刪除創作文按鈕
            if hasattr(self, 'delete_polished_btn'):
                self.delete_polished_btn.setEnabled(False)
        
        # 強制重繪表格以確保選中狀態正確顯示
        self.posts_table.viewport().update()

    def update_preview_area(self, row):
        """更新預覽區域內容"""
        print(f"🔍 [DEBUG] update_preview_area 被調用，行索引: {row}")  # 🆕 NEW: 調試信息
        
        try:
            if row < 0 or row >= self.posts_table.rowCount():
                print(f"🔍 [DEBUG] 行索引無效: {row}, 表格總行數: {self.posts_table.rowCount()}")  # 🆕 NEW: 調試信息
                return
            
            # 獲取當前過濾選項
            filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
            print(f"🔍 [DEBUG] 當前過濾選項: {filter_index}")  # 🆕 NEW: 調試信息
            
            # 根據過濾選項獲取不同的表格數據
            if filter_index == 5:  # 創作文
                print("🔍 [DEBUG] 處理創作文")  # 🆕 NEW: 調試信息
                # 創作文只有3欄：作者、內容預覽、狀態
                username_item = self.posts_table.item(row, 0)
                content_item = self.posts_table.item(row, 1)
                status_item = self.posts_table.item(row, 2)
                
                print(f"🔍 [DEBUG] 創作文表格項: username_item={username_item}, content_item={content_item}")  # 🆕 NEW: 調試信息
                
                if username_item and content_item:
                    username = username_item.text()
                    content_preview = content_item.text()
                    print(f"🔍 [DEBUG] 創作文數據: username={username}, content_preview={content_preview[:50]}...")  # 🆕 NEW: 調試信息
                    
                    # 對於創作文，需要特殊處理，從polished_posts表載入
                    self.load_polished_post_details(username, content_preview)
                else:
                    print("🔍 [DEBUG] 創作文表格項為空，清空預覽區域")  # 🆕 NEW: 調試信息
                    self.clear_preview_area()
                
            else:
                print("🔍 [DEBUG] 處理一般爆文")  # 🆕 NEW: 調試信息
                # 一般爆文有5欄：用戶、內容預覽、讚數、評分、切合主題
                username_item = self.posts_table.item(row, 0)
                content_item = self.posts_table.item(row, 1)
                likes_item = self.posts_table.item(row, 2)
                
                print(f"🔍 [DEBUG] 一般爆文表格項: username_item={username_item}, content_item={content_item}, likes_item={likes_item}")  # 🆕 NEW: 調試信息
                
                if username_item and content_item and likes_item:
                    username = username_item.text()
                    like_count = likes_item.text().replace(',', '')  # 移除千分位符號
                    print(f"🔍 [DEBUG] 一般爆文數據: username={username}, like_count={like_count}")  # 🆕 NEW: 調試信息
                    
                    # 載入完整的爆文詳情
                    self.load_full_post_details(username, like_count)
                else:
                    print("🔍 [DEBUG] 一般爆文表格項為空，清空預覽區域")  # 🆕 NEW: 調試信息
                    self.clear_preview_area()
                    
        except Exception as e:
            print(f"🔍 [DEBUG] 更新預覽區域時出錯: {e}")  # 🆕 NEW: 調試信息
            import traceback
            traceback.print_exc()  # 🆕 NEW: 打印完整錯誤堆棧
            self.clear_preview_area()
    
    def load_polished_post_details(self, author, content_preview):
        """從polished_posts表載入創作文詳情 - 支援直接編輯"""
        try:
            if not self.db_manager:
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 根據內容預覽查詢完整的創作文信息（因為作者都是'AI創作'，所以主要靠內容匹配）
            cursor.execute("""
                SELECT id, polished_text, created_at, status
                FROM polished_posts 
                WHERE polished_text LIKE ?
                ORDER BY created_at DESC
                LIMIT 1
            """, (f"{content_preview[:50]}%",))
            
            result = cursor.fetchone()
            if result:
                post_id, full_content, created_at, status = result
                
                # 保存當前編輯的創作文ID
                self.current_polished_post_id = post_id
                
                # 1. 設置可編輯的內容編輯器
                self.content_preview.setPlainText(full_content or "")
                self.content_preview.setReadOnly(False)  # 允許編輯
                self.content_preview.setMinimumHeight(240)  # 🆕 NEW: 最小高度約12行文字（20px/行 * 12行）
                self.content_preview.setStyleSheet("""
                    QTextEdit {
                        border: 2px solid #1a73e8;
                        border-radius: 8px;
                        padding: 12px;
                        font-size: 14px;
                        line-height: 1.5;
                        background-color: #fafafa;
                        min-height: 240px;
                    }
                    QTextEdit:focus {
                        border-color: #1557b0;
                        background-color: white;
                    }
                """)
                
                # 2. 隱藏圖片區域（創作文沒有圖片）
                self.media_group.setVisible(False)
                
                # 3. 替換分析結果區域為編輯控制區域
                self.setup_polished_post_edit_controls(status, created_at, None)
                
            else:
                self.content_preview.setPlainText("無法載入創作文內容")
                self.content_preview.setReadOnly(True)
                self.media_group.setVisible(False)
                self.analysis_result.setText("無法載入創作文信息")
                
        except Exception as e:
            print(f"載入創作文詳情時出錯: {e}")
            self.content_preview.setPlainText(f"載入內容時出錯: {str(e)}")
            self.content_preview.setReadOnly(True)
            self.media_group.setVisible(False)
            self.analysis_result.setText("載入失敗")

    def setup_polished_post_edit_controls(self, current_status, created_at, generation_count):
        """設置創作文編輯控制區域"""
        # 清空並重構分析結果區域為編輯控制區域
        self.analysis_result.clear()
        
        # 創建編輯控制widget來替換分析結果
        if not hasattr(self, 'edit_controls_widget'):
            self.edit_controls_widget = QWidget()
            # 將編輯控制widget插入到分析結果的位置
            layout = self.analysis_result.parent().layout()
            if layout:
                # 找到analysis_result的位置並插入編輯控制widget
                for i in range(layout.count()):
                    if layout.itemAt(i).widget() == self.analysis_result:
                        layout.insertWidget(i + 1, self.edit_controls_widget)
                        break
        
        # 隱藏原始分析結果
        self.analysis_result.setVisible(False)
        self.edit_controls_widget.setVisible(True)
        
        # 設置編輯控制區域的內容
        controls_layout = QVBoxLayout(self.edit_controls_widget)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(12)
        
        # 清除現有內容
        for i in reversed(range(controls_layout.count())):
            item = controls_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        # 標題
        title = QLabel("📝 創作文編輯")
        title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 600;
                color: #1a73e8;
                margin-bottom: 8px;
            }
        """)
        controls_layout.addWidget(title)
        
        # 資訊顯示
        info_layout = QVBoxLayout()
        info_layout.setSpacing(6)
        
        # 創建時間
        if created_at:
            time_label = QLabel(f"⏰ 創建時間: {created_at}")
            time_label.setStyleSheet("color: #5f6368; font-size: 13px;")
            info_layout.addWidget(time_label)
        
        # 生成次數
        if generation_count:
            count_label = QLabel(f"🔄 生成次數: {generation_count}")
            count_label.setStyleSheet("color: #5f6368; font-size: 13px;")
            info_layout.addWidget(count_label)
        
        controls_layout.addLayout(info_layout)
        
        # 狀態選擇器
        status_layout = QHBoxLayout()
        status_layout.setSpacing(8)
        
        status_label = QLabel("狀態:")
        status_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; min-width: 50px;")
        status_layout.addWidget(status_label)
        
        self.status_selector = QComboBox()
        self.status_selector.addItem("可發布", "ready")
        self.status_selector.addItem("待審核", "review")
        self.status_selector.addItem("草稿", "draft")
        self.status_selector.addItem("我的最愛", "favorite")
        self.status_selector.setStyleSheet("""
            QComboBox {
                padding: 6px 12px;
                border: 1px solid #dadce0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                min-width: 100px;
            }
            QComboBox:focus {
                border-color: #1a73e8;
            }
        """)
        
        # 設置當前狀態
        status_map = {"ready": 0, "review": 1, "draft": 2, "favorite": 3}
        current_index = status_map.get(current_status, 2)  # 預設為草稿
        self.status_selector.setCurrentIndex(current_index)
        
        status_layout.addWidget(self.status_selector)
        status_layout.addStretch()
        
        controls_layout.addLayout(status_layout)
        
        # 操作按鈕
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(12)
        
        # 儲存按鈕
        save_btn = QPushButton("💾 儲存修改")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a73e8;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
            QPushButton:pressed {
                background-color: #0f4c8c;
            }
        """)
        save_btn.clicked.connect(self.save_polished_post_changes)
        buttons_layout.addWidget(save_btn)
        
        # 取消按鈕
        cancel_btn = QPushButton("❌ 取消編輯")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #5f6368;
                border: 1px solid #dadce0;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #bdc1c6;
            }
        """)
        cancel_btn.clicked.connect(self.cancel_polished_post_edit)
        buttons_layout.addWidget(cancel_btn)
        
        buttons_layout.addStretch()
        controls_layout.addLayout(buttons_layout)
        
        # 提示文字
        tip_label = QLabel("💡 提示：直接在上方內容區域編輯文章，修改狀態後點擊儲存。")
        tip_label.setStyleSheet("""
            QLabel {
                color: #8e8e93;
                font-size: 12px;
                font-style: italic;
                padding: 8px;
                background-color: #f2f2f7;
                border-radius: 4px;
                margin-top: 8px;
            }
        """)
        tip_label.setWordWrap(True)
        controls_layout.addWidget(tip_label)

    def save_polished_post_changes(self):
        """儲存創作文的修改"""
        try:
            if not hasattr(self, 'current_polished_post_id'):
                QMessageBox.warning(self, "錯誤", "無法確定要儲存的文章ID")
                return
            
            # 獲取修改後的內容和狀態
            new_content = self.content_preview.toPlainText().strip()
            new_status = self.status_selector.currentData()
            
            if not new_content:
                QMessageBox.warning(self, "錯誤", "內容不能為空")
                return
            
            # 更新資料庫
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 更新記錄
            cursor.execute("""
                UPDATE polished_posts 
                SET polished_text = ?, status = ?
                WHERE id = ?
            """, (new_content, new_status, self.current_polished_post_id))
            
            conn.commit()
            
            # 顯示成功訊息（使用簡單的狀態提示而非彈窗）
            self.add_analysis_log(f"✅ 創作文已儲存 - 狀態: {self.status_selector.currentText()}")
            
            # 刷新爆文列表以反映更改
            self.refresh_posts_list()
            
            print(f"創作文已成功儲存 - ID: {self.current_polished_post_id}, 狀態: {new_status}")
            
        except Exception as e:
            print(f"儲存創作文時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"儲存失敗: {str(e)}")

    def cancel_polished_post_edit(self):
        """取消創作文編輯"""
        try:
            # 恢復為只讀模式
            self.content_preview.setReadOnly(True)
            self.content_preview.setStyleSheet("""
                QTextEdit {
                    border: 1px solid #e8eaed;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 14px;
                    line-height: 1.5;
                    background-color: white;
                }
            """)
            
            # 隱藏編輯控制區域，顯示分析結果區域
            if hasattr(self, 'edit_controls_widget'):
                self.edit_controls_widget.setVisible(False)
            self.analysis_result.setVisible(True)
            self.analysis_result.setText("已取消編輯模式")
            
            print("已取消創作文編輯模式")
            
        except Exception as e:
            print(f"取消編輯時出錯: {e}")

    def load_full_post_details(self, username, like_count):
        """從資料庫載入完整的貼文詳情 - 🆕 重寫版本，修復數據載入問題"""
        print(f"🔍 [DEBUG] 重寫版 load_full_post_details: username={username}, like_count={like_count}")
        
        try:
            # 1. 基本檢查
            if not self.db_manager:
                print("🔍 [DEBUG] 資料庫管理器未初始化")
                self.content_preview.setPlainText("資料庫連接錯誤")
                return
            
            # 2. 獲取品牌ID
            brand_id = None
            if hasattr(self, 'brand_selector') and self.brand_selector:
                brand_text = self.brand_selector.currentText()
                if brand_text != "選擇品牌...":
                    brand_id = self.get_brand_id_from_display_text(brand_text)
                    self.selected_brand = brand_id
            
            if not brand_id:
                print("🔍 [DEBUG] 品牌ID為空")
                self.content_preview.setPlainText("請先選擇品牌")
                return
            
            # 3. 轉換like_count為整數
            try:
                like_count_int = int(like_count.replace(',', ''))
            except (ValueError, AttributeError):
                print(f"🔍 [DEBUG] like_count格式錯誤: {like_count}")
                self.content_preview.setPlainText("讚數格式錯誤")
                return
            
            print(f"🔍 [DEBUG] 查詢參數: brand_id={brand_id}, username={username}, like_count={like_count_int}")
            
            # 4. 查詢完整貼文內容
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 首先查詢基本貼文信息
            cursor.execute("""
                SELECT id, text, created_at, reply_count, media_urls, hashtags
                FROM posts 
                WHERE username = ? AND like_count = ?
                ORDER BY created_at DESC
                LIMIT 1
            """, (username, like_count_int))
            
            post_result = cursor.fetchone()
            if not post_result:
                print(f"🔍 [DEBUG] 未找到匹配的貼文")
                self.content_preview.setPlainText("未找到匹配的貼文")
                self.media_group.setVisible(False)
                self.analysis_result.setText("未找到貼文數據")
                return
            
            post_id, full_text, created_at, reply_count, media_urls, hashtags = post_result
            print(f"🔍 [DEBUG] 找到貼文: post_id={post_id}, text_length={len(full_text) if full_text else 0}")
            
            # 5. 查詢分析結果
            cursor.execute("""
                SELECT relevance_score, short_reason, topics_hit
                FROM brand_viral_posts
                WHERE post_id = ? AND brand = ?
            """, (post_id, brand_id))
            
            analysis_result = cursor.fetchone()
            if analysis_result:
                relevance_score, analysis_reason, topics_hit = analysis_result
                analysis_status = "已分析"
                print(f"🔍 [DEBUG] 找到分析結果: score={relevance_score}, reason_length={len(analysis_reason) if analysis_reason else 0}")
            else:
                relevance_score, analysis_reason, topics_hit = None, None, None
                analysis_status = "未分析"
                print(f"🔍 [DEBUG] 未找到分析結果")
            
            # 6. 更新UI - 設置內容
            if full_text and full_text.strip():
                self.content_preview.setPlainText(full_text)
                print(f"🔍 [DEBUG] 已設置完整內容: {len(full_text)} 字符")
            else:
                self.content_preview.setPlainText("此貼文沒有文字內容")
                print(f"🔍 [DEBUG] 貼文無文字內容")
            
            # 7. 更新UI - 設置分析結果
            analysis_html = ""
            
            # 相關性評分
            if relevance_score is not None:
                try:
                    score_val = float(relevance_score)
                    if score_val >= 70:
                        score_color = "#34a853"
                        score_desc = "高相關性"
                    elif score_val >= 50:
                        score_color = "#fbbc04" 
                        score_desc = "中等相關性"
                    else:
                        score_color = "#ea4335"
                        score_desc = "低相關性"
                    
                    analysis_html += f"<div style='margin-bottom: 12px;'><span style='color: {score_color}; font-weight: bold; font-size: 14px;'>🎯 評分: {relevance_score} 分 ({score_desc})</span></div>"
                except (ValueError, TypeError):
                    analysis_html += f"<div style='margin-bottom: 12px;'><span style='color: #95A5A6; font-weight: bold;'>🎯 評分: {relevance_score}</span></div>"
            
            # 5. 切合主題
            if topics_hit and topics_hit.strip() != "" and topics_hit != "[]":
                print(f"🔍 [DEBUG] 處理主題標籤: {topics_hit}")
                # 🔧 修復: 使用format_topics_for_preview方法生成可點擊的主題標籤
                formatted_topics = self.format_topics_for_preview(topics_hit)
                if formatted_topics:
                    analysis_html += f"<div style='margin-bottom: 12px;'><strong>🏷️ 切合主題:</strong><br/>{formatted_topics}</div>"
                else:
                    analysis_html += f"<div style='margin-bottom: 12px;'><strong>🏷️ 切合主題:</strong> {topics_hit}</div>"
            elif analysis_status == "已分析":
                analysis_html += "<div style='margin-bottom: 12px; color: #95A5A6; font-style: italic;'><strong>🏷️ 切合主題:</strong> 無切合主題</div>"
            
            # 分析理由
            if analysis_reason and analysis_reason.strip():
                analysis_html += f"<div><strong>💭 分析理由:</strong><br/><div style='padding: 8px; background-color: #f8f9fa; border-radius: 6px; margin-top: 6px;'>{analysis_reason}</div></div>"
            
            # 設置分析結果
            if analysis_html:
                self.analysis_result.setText(analysis_html)
                print(f"🔍 [DEBUG] 已設置分析結果")
            else:
                self.analysis_result.setText("<div style='color: #95A5A6; font-style: italic;'>尚未進行品牌調性分析</div>")
                print(f"🔍 [DEBUG] 無分析結果，顯示預設訊息")
            
            # 8. 設置當前post_id（供其他功能使用）
            self.current_post_id = post_id
            
            # 9. 更新UI - 處理圖片
            if media_urls and media_urls.strip():
                print(f"🔍 [DEBUG] 處理媒體URLs: {media_urls}")
                self.load_media_preview(media_urls)
                self.media_group.setVisible(True)
                
                # 🆕 NEW: 如果有媒體，則調整內文區域高度以完整顯示文字
                if full_text and full_text.strip():
                    self.adjust_content_height_for_media(full_text)
            else:
                print(f"🔍 [DEBUG] 無媒體內容")
                self.media_group.setVisible(False)
                # 🆕 NEW: 如果沒有媒體，維持原本的高度（不做調整）
                # 恢復原始的高度設置，確保與原版一致
                self.content_preview.setMinimumHeight(180)  # 原版設置
                self.content_preview.setMaximumHeight(16777215)  # 移除最大高度限制，恢復預設值
                
                # 設置內容
                if full_text and full_text.strip():
                    self.content_preview.setPlainText(full_text)
                else:
                    self.content_preview.setPlainText("選擇爆文以查看完整內容...")
                
                # 調整布局（沒有圖片的情況）
                self.adjust_preview_layout_for_no_media()
            
            # 🆕 NEW: 檢查並更新愛心收藏狀態
            self.check_and_update_favorite_status(post_id)
            
            print(f"🔍 [DEBUG] 內容預覽更新完成 - 重寫版")
            
        except Exception as e:
            print(f"🔍 [DEBUG] 重寫版載入出錯: {e}")
            import traceback
            traceback.print_exc()
            self.content_preview.setPlainText(f"載入內容時出錯: {str(e)}")
            self.analysis_result.setText("載入分析結果失敗")
            self.media_group.setVisible(False)

    def adjust_content_height_for_media(self, full_text):
        """調整內文區域高度以完整顯示文字（僅在有媒體時使用）"""
        try:
            # 暫時設置內容以計算高度
            self.content_preview.setPlainText(full_text)
            
            # 強制更新文檔佈局
            self.content_preview.document().adjustSize()
            
            # 計算文字內容所需的高度
            doc = self.content_preview.document()
            content_height = doc.size().height()
            
            # 添加邊距和滾動條空間
            total_height = int(content_height) + 40  # 40px for padding and margins
            
            # 設置最小和最大高度限制
            min_height = 120  # 最小高度
            max_height = 400  # 最大高度（避免過高）
            
            adjusted_height = max(min_height, min(max_height, total_height))
            
            # 設置調整後的高度
            self.content_preview.setMinimumHeight(adjusted_height)
            self.content_preview.setMaximumHeight(adjusted_height)
            
            print(f"🔍 [DEBUG] 調整內文高度: 原始={content_height}px, 調整後={adjusted_height}px")
            
        except Exception as e:
            print(f"🔍 [DEBUG] 調整內文高度時出錯: {e}")
            # 發生錯誤時使用預設高度
            self.content_preview.setMinimumHeight(120)
            self.content_preview.setMaximumHeight(300)

    def format_topics_for_preview(self, topics_hit):
        """格式化主題顯示（內容預覽用）- 生成可點選的主題標籤"""
        if not topics_hit or topics_hit.strip() == "" or topics_hit == "[]":
            return None
        
        try:
            if topics_hit.startswith('[') and topics_hit.endswith(']'):
                topics_list = json.loads(topics_hit)
                if topics_list:
                    # 創建可點選的主題標籤
                    topic_tags = []
                    for topic in topics_list:
                        # 使用 "#topic:主題名稱" 格式的URL來標識主題點擊
                        topic_url = f"#topic:{topic}"
                        topic_tag = f'<a href="{topic_url}" style="text-decoration: none;"><span style="background-color: #e3f2fd; color: #1976d2; padding: 6px 12px; border-radius: 16px; font-size: 13px; margin: 4px 2px; display: inline-block; cursor: pointer; border: 1px solid #1976d2; font-weight: 500;">{topic}</span></a>'
                        topic_tags.append(topic_tag)
                    result_html = ' '.join(topic_tags)
                    print(f"🏷️ [標籤生成] 已生成 {len(topic_tags)} 個可點擊主題標籤")  # 🔧 簡化調試信息
                    return result_html
                else:
                    return None
            else:
                # 非JSON格式，創建單個主題標籤
                topic_url = f"#topic:{topics_hit}"
                result_html = f'<a href="{topic_url}" style="text-decoration: none;"><span style="background-color: #e3f2fd; color: #1976d2; padding: 6px 12px; border-radius: 16px; font-size: 13px; margin: 4px 2px; display: inline-block; cursor: pointer; border: 1px solid #1976d2; font-weight: 500;">{topics_hit}</span></a>'
                print(f"🏷️ [標籤生成] 已生成單個可點擊主題標籤: {topics_hit}")  # 🔧 簡化調試信息
                return result_html
        except Exception as e:
            print(f"解析主題標籤時出錯: {e}")
            # 解析失敗，返回原始文字但不可點選
            return f'<span style="background-color: #f5f5f5; color: #666; padding: 6px 12px; border-radius: 16px; font-size: 13px; margin: 4px 2px; display: inline-block;">{topics_hit}</span>'

    def on_topic_clicked(self, topic):
        """當主題標籤被點選時，篩選顯示相關貼文"""
        print(f"🎯 [主題篩選] 開始篩選主題: {topic}")  # 🔧 簡化調試信息
        if hasattr(self, 'search_field') and self.search_field:
            # 在搜尋欄位中設定主題名稱
            self.search_field.setText(topic)
            # 添加可移除的篩選標籤
            self.add_topic_filter_tag(topic)
            # 觸發搜尋
            self.perform_search()
            print(f"🎯 [主題篩選] 篩選完成！")  # 🔧 簡化調試信息
            # 移除原有的彈出提示訊息
        else:
            print(f"❌ [主題篩選] search_field 不存在")  # 🔧 簡化調試信息

    def load_media_preview(self, media_urls_str):
        """載入並顯示媒體預覽 - 優先從資料庫直接查詢媒體檔案"""
        # 清空現有媒體內容
        for i in reversed(range(self.media_container_layout.count())):
            item = self.media_container_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        if not media_urls_str or media_urls_str.strip() == "":
            # 沒有媒體時，隱藏媒體區域，讓內容和分析結果獲得更多空間
            self.media_group.setVisible(False)
            # 調整內容預覽和分析結果的空間分配
            self.adjust_preview_layout_for_no_media()
            return
        
        # 獲取當前帖子ID - 優先使用已知的current_post_id
        current_post_id = getattr(self, 'current_post_id', None)
        print(f"[DEBUG] 當前帖子ID: {current_post_id}")
        
        # 如果有帖子ID，直接從資料庫查詢媒體檔案（避免URL解析問題）
        if current_post_id and hasattr(self, 'db_manager') and self.db_manager:
            try:
                print(f"[DEBUG] 直接從資料庫查詢帖子 {current_post_id} 的媒體檔案...")
                
                # 查詢資料庫中該帖子的所有媒體檔案
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT original_url, local_path, file_type, file_size, download_status
                    FROM media_files 
                    WHERE post_id = ? AND download_status = 'completed'
                    ORDER BY id
                """, (current_post_id,))
                
                media_records = cursor.fetchall()
                print(f"[DEBUG] 從資料庫找到 {len(media_records)} 個媒體記錄")
                
                if media_records:
                    # 計算總體顯示高度以動態調整容器高度
                    max_height = 0
                    
                    for i, record in enumerate(media_records):
                        original_url, local_path, file_type, file_size, download_status = record
                        print(f"[DEBUG] 媒體記錄 {i+1}: {local_path}")
                        
                        # 創建圖片預覽項（使用資料庫中的clean路徑）
                        media_item = self.create_image_preview_widget_from_db(
                            original_url, local_path, i, current_post_id)
                        self.media_container_layout.addWidget(media_item)
                        
                        # 記錄最大高度
                        if media_item.height() > max_height:
                            max_height = media_item.height()
                    
                    # 添加彈性空間
                    self.media_container_layout.addStretch()
                    
                    # 設置媒體容器的高度以適應內容
                    if max_height > 0:
                        self.media_container.setFixedHeight(max_height + 32)  # 加上邊距
                        self.media_scroll.setFixedHeight(max_height + 50)     # 加上滾軸空間
                    
                    # 有圖片時，顯示圖片區域，調整布局
                    self.media_group.setVisible(True)
                    self.adjust_preview_layout_for_media()
                    print(f"[DEBUG] 成功載入 {len(media_records)} 個本地媒體檔案，最大高度: {max_height}")
                    return
                else:
                    print(f"[DEBUG] 資料庫中沒有找到該帖子的媒體檔案")
                    
            except Exception as e:
                print(f"[DEBUG] 從資料庫查詢媒體檔案失敗: {e}")
        
        # 備用方案：使用原來的URL解析邏輯
        print(f"[DEBUG] 使用備用方案：URL解析邏輯")
        
        # 解析URL字符串，處理可能的JSON格式或純文本格式
        media_urls = []
        print(f"[DEBUG] 原始媒體URLs字符串: {media_urls_str}")
        
        try:
            if media_urls_str.strip().startswith('['):
                # JSON格式
                import json
                media_urls = json.loads(media_urls_str)
                print(f"[DEBUG] JSON解析成功，得到 {len(media_urls)} 個URL")
            else:
                # 逗號分隔格式
                media_urls = [url.strip() for url in media_urls_str.split(',') if url.strip()]
                print(f"[DEBUG] 逗號分隔解析，得到 {len(media_urls)} 個URL")
        except json.JSONDecodeError as e:
            print(f"[DEBUG] JSON解析失敗: {e}")
            # 如果JSON解析失敗，回退到逗號分隔
            media_urls = [url.strip() for url in media_urls_str.split(',') if url.strip()]
            print(f"[DEBUG] 回退到逗號分隔，得到 {len(media_urls)} 個URL")
        
        print(f"[DEBUG] 解析媒體URLs: {len(media_urls)} 個")
        for i, url in enumerate(media_urls):
            print(f"[DEBUG] URL {i}: {url[:80]}...")
        
        for i, url in enumerate(media_urls):
            if url:
                # 創建圖片預覽項
                media_item = self.create_image_preview_widget(url, i, current_post_id)
                self.media_container_layout.addWidget(media_item)
        
        # 添加彈性空間
        self.media_container_layout.addStretch()
        
        # 有圖片時，顯示圖片區域，調整布局
        self.media_group.setVisible(True)
        self.adjust_preview_layout_for_media()
    
    def create_image_preview_widget_from_db(self, original_url, local_path, index, post_id):
        """從資料庫記錄創建媒體預覽部件 - 支援圖片和影片，自適應尺寸"""
        print(f"[DEBUG] 從資料庫創建媒體預覽 - 本地路徑: {local_path}")
        
        # 🆕 NEW: 檢測文件類型
        file_type = self._detect_media_type_from_path(local_path)
        print(f"[DEBUG] 檢測到媒體類型: {file_type}")
        
        # 獲取最佳顯示寬度
        optimal_width = self.get_optimal_image_size()
        
        if file_type == 'video':
            # 🆕 NEW: 影片預覽處理
            return self._create_video_preview_widget(original_url, local_path, index, post_id, optimal_width)
        else:
            # 圖片預覽處理（原有邏輯）
            return self._create_image_preview_widget(original_url, local_path, index, post_id, optimal_width)
    
    def _detect_media_type_from_path(self, local_path):
        """從檔案路徑檢測媒體類型"""
        if not local_path:
            return 'unknown'
        
        path_lower = local_path.lower()
        
        # 檢查影片擴展名
        video_extensions = ['.mp4', '.mov', '.avi', '.webm', '.mkv', '.flv', '.wmv', '.m4v']
        for ext in video_extensions:
            if path_lower.endswith(ext):
                return 'video'
        
        # 檢查圖片擴展名
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff']
        for ext in image_extensions:
            if path_lower.endswith(ext):
                return 'image'
        
        # 檢查路徑中的目錄提示
        if '/videos/' in path_lower or '\\videos\\' in path_lower:
            return 'video'
        elif '/images/' in path_lower or '\\images\\' in path_lower:
            return 'image'
        
        return 'unknown'
    
    def _create_video_preview_widget(self, original_url, local_path, index, post_id, optimal_width):
        """創建影片預覽部件"""
        # 檢查影片檔案是否存在
        video_exists = local_path and os.path.exists(local_path)
        
        # 計算顯示高度（16:9比例）
        display_height = int(optimal_width * 9 / 16)
        
        # 創建媒體項目部件
        media_item = QWidget()
        media_item.setFixedSize(optimal_width + 20, display_height + 80)  # 加上邊距和按鈕空間
        media_item.setStyleSheet("""
            QWidget {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                background-color: white;
                margin: 0;
            }
        """)
        
        media_layout = QVBoxLayout(media_item)
        media_layout.setContentsMargins(10, 10, 10, 10)
        media_layout.setSpacing(8)
        
        # 影片預覽區域
        video_preview = QLabel()
        video_preview.setAlignment(Qt.AlignCenter)
        video_preview.setFixedSize(optimal_width, display_height)
        video_preview.setStyleSheet("""
            QLabel {
                border: 1px solid #f1f3f4;
                border-radius: 8px;
                background-color: #1a1a1a;
                color: white;
            }
        """)
        
        if video_exists:
            # 顯示影片預覽內容
            file_size = os.path.getsize(local_path)
            file_size_mb = file_size / (1024 * 1024)
            
            preview_text = f"🎬\n影片檔案\n{file_size_mb:.1f} MB\n\n點擊播放"
            video_preview.setText(preview_text)
            video_preview.setStyleSheet("""
                QLabel {
                    border: 1px solid #f1f3f4;
                    border-radius: 8px;
                    background-color: #1a1a1a;
                    color: #ffffff;
                    font-size: 12px;
                    font-weight: 500;
                }
                QLabel:hover {
                    background-color: #2a2a2a;
                    cursor: pointer;
                }
            """)
            
            # 添加點擊事件
            video_preview.mousePressEvent = lambda event: self._open_video_file(local_path)
            
            # 狀態標籤
            status_label = QLabel("📁 本地影片")
            status_color = "#34a853"
            
        else:
            # 影片不存在
            video_preview.setText("❌\n影片檔案\n不存在")
            video_preview.setStyleSheet("""
                QLabel {
                    border: 1px solid #f1f3f4;
                    border-radius: 8px;
                    background-color: #fafafa;
                    color: #ea4335;
                    font-size: 12px;
                }
            """)
            
            # 狀態標籤
            status_label = QLabel("❌ 檔案錯誤")
            status_color = "#ea4335"
        
        # 添加預覽區域
        media_layout.addWidget(video_preview)
        
        # 狀態標籤
        status_label.setWordWrap(True)
        status_label.setAlignment(Qt.AlignCenter)
        status_label.setStyleSheet(f"""
            QLabel {{
                font-size: 10px;
                color: {status_color};
                background: transparent;
                border: none;
                margin: 0;
                padding: 2px;
            }}
        """)
        
        if video_exists:
            status_label.setToolTip(f"檔案: {local_path}\n檔案大小: {file_size_mb:.1f} MB\n點擊預覽區域播放影片")
        else:
            status_label.setToolTip(f"檔案路徑: {local_path}")
        
        media_layout.addWidget(status_label)
        
        return media_item
    
    def _create_image_preview_widget(self, original_url, local_path, index, post_id, optimal_width):
        """創建圖片預覽部件（原有邏輯重構）"""
        # 直接載入圖片以獲取原始尺寸
        original_pixmap = None
        if local_path and os.path.exists(local_path):
            try:
                original_pixmap = QPixmap(local_path)
                if original_pixmap.isNull():
                    original_pixmap = None
            except Exception as e:
                print(f"[DEBUG] 載入圖片失敗: {e}")
                original_pixmap = None
        
        # 計算顯示高度（等比例縮放）
        if original_pixmap:
            original_width = original_pixmap.width()
            original_height = original_pixmap.height()
            if original_width > 0:
                # 等比例縮放計算高度
                scale_ratio = optimal_width / original_width
                display_height = int(original_height * scale_ratio)
            else:
                display_height = optimal_width  # 正方形預設
        else:
            display_height = optimal_width  # 預設正方形
        
        # 創建媒體項目部件
        media_item = QWidget()
        media_item.setFixedSize(optimal_width + 20, display_height + 50)  # 加上邊距和標籤空間
        media_item.setStyleSheet("""
            QWidget {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                background-color: white;
                margin: 0;
            }
        """)
        
        media_layout = QVBoxLayout(media_item)
        media_layout.setContentsMargins(10, 10, 10, 10)
        media_layout.setSpacing(8)
        
        # 圖片標籤 - 自適應尺寸
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setFixedSize(optimal_width, display_height)
        image_label.setScaledContents(True)  # 等比例縮放內容
        image_label.setStyleSheet("""
            QLabel {
                border: 1px solid #f1f3f4;
                border-radius: 8px;
                background-color: #fafafa;
            }
        """)
        
        # 載入和顯示圖片
        if original_pixmap and not original_pixmap.isNull():
            # 等比例縮放圖片
            scaled_pixmap = original_pixmap.scaled(
                optimal_width, display_height, 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            )
            image_label.setPixmap(scaled_pixmap)
            print(f"[DEBUG] 成功載入並縮放圖片: {local_path} -> {optimal_width}x{display_height}")
            
            # 狀態標籤
            status_label = QLabel("📁 本地檔案")
            status_label.setWordWrap(True)
            status_label.setAlignment(Qt.AlignCenter)
            status_label.setStyleSheet("""
                QLabel {
                    font-size: 10px;
                    color: #34a853;
                    background: transparent;
                    border: none;
                    margin: 0;
                    padding: 2px;
                }
            """)
            status_label.setToolTip(f"檔案: {local_path}\n原始尺寸: {original_pixmap.width()}x{original_pixmap.height()}\n顯示尺寸: {optimal_width}x{display_height}")
            
            media_layout.addWidget(image_label)
            media_layout.addWidget(status_label)
            
            return media_item
        else:
            print(f"[DEBUG] 本地檔案不存在或損壞: {local_path}")
        
        # 如果圖片載入失敗，顯示錯誤狀態
        self.show_image_error(image_label, "本地檔案錯誤")
        
        # 錯誤狀態標籤
        error_label = QLabel("❌ 檔案錯誤")
        error_label.setWordWrap(True)
        error_label.setAlignment(Qt.AlignCenter)
        error_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #ea4335;
                background: transparent;
                border: none;
                margin: 0;
                padding: 2px;
            }
        """)
        error_label.setToolTip(f"檔案路徑: {local_path}")
        
        media_layout.addWidget(image_label)
        media_layout.addWidget(error_label)
        
        return media_item
    
    def _open_video_file(self, video_path):
        """使用系統默認程序打開影片檔案"""
        try:
            import subprocess
            import platform
            
            system = platform.system()
            
            if system == "Darwin":  # macOS
                subprocess.run(["open", video_path])
            elif system == "Windows":
                subprocess.run(["start", video_path], shell=True)
            else:  # Linux
                subprocess.run(["xdg-open", video_path])
                
            print(f"[DEBUG] 已打開影片檔案: {video_path}")
            
        except Exception as e:
            print(f"[DEBUG] 打開影片檔案失敗: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "播放失敗", f"無法打開影片檔案：\n{video_path}\n\n錯誤：{str(e)}")

    def download_and_cache_image(self, image_label, url, cache_file):
        """下載並緩存圖片"""
        try:
            # 創建網路管理器（如果不存在）
            if not hasattr(self, 'network_manager'):
                self.network_manager = QNetworkAccessManager()
            
            # 創建請求
            request = QNetworkRequest(QUrl(url))
            request.setRawHeader(b'User-Agent', b'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
            
            # 發送請求
            reply = self.network_manager.get(request)
            
            # 處理回覆
            def on_finished():
                try:
                    if reply.error() == reply.NoError:
                        data = reply.readAll()
                        
                        # 嘗試載入圖片
                        pixmap = QPixmap()
                        if pixmap.loadFromData(data):
                            # 成功載入圖片
                            image_label.setPixmap(pixmap)
                            
                            # 保存到緩存
                            try:
                                if pixmap.save(cache_file, "JPG"):
                                    print(f"圖片已緩存: {cache_file}")
                                else:
                                    print(f"緩存圖片失敗: {cache_file}")
                            except Exception as cache_error:
                                print(f"保存緩存時出錯: {cache_error}")
                        else:
                            # 資料無效
                            self.show_image_error(image_label, "無效圖片")
                    else:
                        # 網路錯誤
                        self.show_image_error(image_label, "網路錯誤")
                        
                except Exception as e:
                    print(f"處理網路圖片回覆時出錯: {e}")
                    self.show_image_error(image_label, "處理錯誤")
                finally:
                    reply.deleteLater()
            
            reply.finished.connect(on_finished)
            
        except Exception as e:
            print(f"下載圖片時出錯: {e}")
            self.show_image_error(image_label, "下載錯誤")

    def show_image_error(self, image_label, error_type):
        """顯示圖片錯誤狀態 - Apple風格"""
        error_messages = {
            "緩存損壞": ("❌", "#ea4335"),
            "無法載入": ("🖼️", "#ea4335"), 
            "載入失敗": ("❌", "#ea4335"),
            "無效圖片": ("❌", "#ea4335"),
            "網路錯誤": ("🌐", "#fbbc04"),
            "處理錯誤": ("❌", "#ea4335"),
            "下載錯誤": ("❌", "#ea4335")
        }
        
        icon, color = error_messages.get(error_type, ("❌", "#ea4335"))
        
        image_label.setText(f"{icon}")
        image_label.setStyleSheet(f"""
            QLabel {{
                border: 1px solid #f1f3f4;
                border-radius: 8px;
                background-color: #fafafa;
                color: {color};
                font-size: 14px;
            }}
        """)

    def adjust_preview_layout_for_no_media(self):
        """沒有圖片時調整預覽區域布局"""
        # 移除所有項目的拉伸因子，重新設置
        for i in range(self.preview_layout.count()):
            item = self.preview_layout.itemAt(i)
            if item and item.widget():
                self.preview_layout.removeWidget(item.widget())
        
        # 重新添加，調整空間分配
        self.preview_layout.addWidget(self.content_group, 3)  # 內容區域獲得更多空間
        if self.media_group.isVisible():
            self.preview_layout.addWidget(self.media_group, 0)
        self.preview_layout.addWidget(self.analysis_group, 2)  # 分析結果區域獲得較多空間
    
    def adjust_preview_layout_for_media(self):
        """有圖片時調整預覽區域布局"""
        # 移除所有項目的拉伸因子，重新設置
        for i in range(self.preview_layout.count()):
            item = self.preview_layout.itemAt(i)
            if item and item.widget():
                self.preview_layout.removeWidget(item.widget())
        
        # 重新添加，調整空間分配
        self.preview_layout.addWidget(self.content_group, 2)  # 內容區域空間稍微減少
        self.preview_layout.addWidget(self.media_group, 0)   # 圖片區域固定空間
        self.preview_layout.addWidget(self.analysis_group, 1)  # 分析結果區域空間減少
    
    def view_selected_post_detail(self):
        """查看選中爆文的詳情 - 支援連續觀看模式，保持選中狀態"""
        current_row = self.posts_table.currentRow()
        if current_row < 0:
            QMessageBox.information(self, "提示", "請先選擇一篇爆文")
            return
        
        # 獲取品牌資訊
        brand_text = self.brand_selector.currentText()
        if brand_text == "選擇品牌...":
            QMessageBox.warning(self, "警告", "請先選擇品牌")
            return
            
        brand_id = self.get_brand_id_from_display_text(brand_text)
        
        # 獲取當前篩選的所有爆文數據
        filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
        all_posts = self.get_filtered_posts(brand_id, filter_index)
        
        if not all_posts:
            QMessageBox.information(self, "提示", "沒有爆文數據")
            return
        
        # 記住當前選中的行索引
        selected_row = current_row
        
        # 打開連續觀看對話框
        try:
            continuous_dialog = ContinuousPostViewDialog(
                posts_data=all_posts,
                current_index=current_row,
                brand_id=brand_id,
                parent=self
            )
            # 對話框關閉後，恢復選中狀態
            dialog_result = continuous_dialog.exec_()
            
            # 恢復選中狀態和預覽內容
            if selected_row < self.posts_table.rowCount():
                # 清除當前選中，然後重新選中目標行
                self.posts_table.clearSelection()
                self.posts_table.selectRow(selected_row)
                
                # 手動觸發選中狀態更新，確保預覽區域更新
                self.update_preview_area(selected_row)
                
                # 啟用相關按鈕
                self.send_to_creation_btn.setEnabled(True)
                self.view_detail_btn.setEnabled(True)
            
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"打開連續觀看模式時出錯: {str(e)}")
            
            # 如果連續觀看模式失敗，使用傳統單篇模式
            self.show_single_post_detail(selected_row)
            
            # 恢復選中狀態
            if selected_row < self.posts_table.rowCount():
                self.posts_table.selectRow(selected_row)
                self.update_preview_area(selected_row)
                self.send_to_creation_btn.setEnabled(True)
                self.view_detail_btn.setEnabled(True)
    
    def show_single_post_detail(self, row):
        """顯示單篇爆文詳情"""
        if row < 0 or row >= self.posts_table.rowCount():
            QMessageBox.information(self, "提示", "請先選擇一篇爆文")
            return
        
        try:
            # 獲取爆文資訊
            username = self.posts_table.item(row, 0).text()
            content_preview = self.posts_table.item(row, 1).text()
            like_count = self.posts_table.item(row, 2).text()
            
            # 獲取品牌資訊
            brand_text = self.brand_selector.currentText()
            brand_id = self.get_brand_id_from_display_text(brand_text)
            
            # 從資料庫獲取完整內容和分析資訊
            full_content = content_preview
            analysis_reason = ""
            topics_hit = ""
            reply_count = "0"
            created_at = ""
            relevance_score = ""
            status = "未分析"
            
            if self.db_manager:
                try:
                    conn = self.db_manager.get_connection()
                    cursor = conn.cursor()
                    
                    # 根據用戶名和點讚數查找完整內容和分析資訊
                    cursor.execute("""
                        SELECT p.text, p.reply_count, p.created_at, 
                               ba.relevance_score, ba.short_reason, ba.topics_hit,
                               CASE WHEN ba.post_id IS NOT NULL THEN '已分析' ELSE '未分析' END as status
                        FROM posts p 
                        LEFT JOIN brand_viral_posts ba ON p.id = ba.post_id AND ba.brand = ?
                        WHERE p.username = ? AND p.like_count = ?
                        ORDER BY p.created_at DESC
                        LIMIT 1
                    """, (brand_id, username, int(like_count.replace(',', ''))))
                    
                    result = cursor.fetchone()
                    if result:
                        full_content = result[0] or content_preview
                        reply_count = str(result[1] or 0)
                        created_at = result[2] or ""
                        relevance_score = str(result[3] or "")
                        analysis_reason = result[4] or ""
                        topics_hit = result[5] or ""
                        status = result[6] or "未分析"
                        
                except Exception as e:
                    print(f"獲取完整爆文內容時出錯: {e}")
            
            # 創建詳情對話框
            self.show_post_detail_dialog(username, full_content, like_count, reply_count, 
                                       created_at, relevance_score, status, analysis_reason, topics_hit)
            
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"獲取爆文詳情時出錯: {str(e)}")
    
    def show_post_detail_dialog(self, username, content, like_count, reply_count, 
                               created_at, relevance_score, status, analysis_reason, topics_hit):
        """顯示爆文詳情對話框"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"爆文詳情 - {username}")
        dialog.setMinimumSize(800, 600)
        dialog.resize(900, 700)
        
        layout = QVBoxLayout(dialog)
        
        # 標題區域
        header_layout = QHBoxLayout()
        title_label = QLabel(f"<h2>👤 {username}</h2>")
        title_label.setStyleSheet("color: #2C3E50; margin: 10px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # 狀態標籤
        status_color = "#27AE60" if status == "已分析" else "#95A5A6"
        status_label = QLabel(f"<span style='background-color: {status_color}; color: white; padding: 4px 8px; border-radius: 4px;'>{status}</span>")
        header_layout.addWidget(status_label)
        
        layout.addLayout(header_layout)
        
        # 統計信息區域
        stats_group = QGroupBox("統計信息")
        stats_layout = QFormLayout(stats_group)
        
        stats_layout.addRow("👍 讚數:", QLabel(like_count))
        stats_layout.addRow("💬 回覆數:", QLabel(reply_count))
        stats_layout.addRow("📅 發布時間:", QLabel(created_at))
        
        if relevance_score and relevance_score != "":
            score_text = f"{relevance_score} 分"
            if relevance_score.replace('.', '').isdigit():
                score = float(relevance_score)
                if score >= 70:
                    score_text += " (高相關性)"
                    score_color = "#27AE60"
                elif score >= 50:
                    score_text += " (中等相關性)"
                    score_color = "#F39C12"
                else:
                    score_text += " (低相關性)"
                    score_color = "#E74C3C"
            else:
                score_color = "#95A5A6"
            
            score_label = QLabel(score_text)
            score_label.setStyleSheet(f"color: {score_color}; font-weight: bold;")
            stats_layout.addRow("🎯 相關性評分:", score_label)
        
        # 顯示切合主題標籤
        topics_display = self.format_topics_for_detail(topics_hit)
        if topics_display:
            topics_label = QLabel(topics_display)
            topics_label.setWordWrap(True)
            topics_label.setTextFormat(Qt.RichText)  # 支援HTML格式
            stats_layout.addRow("🏷️ 切合主題:", topics_label)
        elif status == "已分析":
            # 已分析但無切合主題
            no_topics_label = QLabel("<span style='color: #95A5A6; font-style: italic;'>無切合主題</span>")
            no_topics_label.setTextFormat(Qt.RichText)
            stats_layout.addRow("🏷️ 切合主題:", no_topics_label)
        
        layout.addWidget(stats_group)
        
        # 內容區域
        content_group = QGroupBox("爆文內容")
        content_layout = QVBoxLayout(content_group)
        
        content_text = QTextEdit()
        content_text.setPlainText(content)
        content_text.setReadOnly(True)
        content_text.setMinimumHeight(200)
        content_text.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                line-height: 1.6;
                padding: 15px;
                border: 1px solid #ddd;
                border-radius: 8px;
                background-color: #fafafa;
            }
        """)
        content_layout.addWidget(content_text)
        
        layout.addWidget(content_group)
        
        # 分析結果區域（如果有）
        if analysis_reason:
            analysis_group = QGroupBox("AI 分析結果")
            analysis_layout = QVBoxLayout(analysis_group)
            
            reason_label = QLabel(analysis_reason)
            reason_label.setWordWrap(True)
            reason_label.setStyleSheet("""
                QLabel {
                    font-style: italic;
                    color: #34495E;
                    padding: 10px;
                    background-color: #ECF0F1;
                    border-radius: 5px;
                }
            """)
            analysis_layout.addWidget(reason_label)
            
            layout.addWidget(analysis_group)
        
        # 按鈕區域
        button_layout = QHBoxLayout()
        
        # 發送到內容創作按鈕
        send_to_creation_btn = QPushButton("📝 發送到內容創作")
        send_to_creation_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498DB;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
        """)
        send_to_creation_btn.clicked.connect(lambda: self.send_to_creation(content, dialog))
        
        # 關閉按鈕
        close_btn = QPushButton("關閉")
        close_btn.setMinimumWidth(100)
        close_btn.clicked.connect(dialog.accept)
        
        button_layout.addWidget(send_to_creation_btn)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        # 顯示對話框
        dialog.exec_()
    
    def send_to_creation(self, content, dialog):
        """將爆文發送到內容創作頁面"""
        try:
            # 關閉當前對話框
            dialog.accept()
            
            # 通知父組件切換到內容創作頁面並填入內容
            if self.parent and hasattr(self.parent, 'switch_to_creation_with_content'):
                self.parent.switch_to_creation_with_content(content)
            else:
                QMessageBox.information(self, "提示", f"內容已複製:\n\n{content[:100]}...")
                
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"發送到內容創作時出錯: {str(e)}")

    def format_topics_for_list(self, topics_hit, status):
        """格式化主題顯示（爆文列表用）- 簡潔顯示"""
        if status != "已分析":
            return "未分析"
        
        if not topics_hit or topics_hit.strip() == "" or topics_hit == "[]":
            return "無"
        
        try:
            # 嘗試解析JSON格式的主題
            if topics_hit.startswith('[') and topics_hit.endswith(']'):
                topics_list = json.loads(topics_hit)
                if topics_list:
                    topic_count = len(topics_list)
                    if topic_count == 1:
                        return topics_list[0]  # 只有一個主題時直接顯示
                    else:
                        return f"{topics_list[0]} +{topic_count-1}個"  # 多個主題時顯示第一個和數量
                else:
                    return "無"
            else:
                # 如果不是JSON格式，直接返回前15個字符
                return (topics_hit[:15] + "...") if len(topics_hit) > 15 else topics_hit
        except:
            # 解析失敗，直接返回前15個字符
            return (topics_hit[:15] + "...") if len(topics_hit) > 15 else topics_hit

    def format_topics_for_detail(self, topics_hit):
        """格式化主題顯示（詳細卡片用）- 完整顯示所有主題標籤"""
        if not topics_hit or topics_hit.strip() == "" or topics_hit == "[]":
            return None
        
        try:
            if topics_hit.startswith('[') and topics_hit.endswith(']'):
                topics_list = json.loads(topics_hit)
                if topics_list:
                    # 創建主題標籤的HTML
                    topic_tags = []
                    for topic in topics_list:
                        topic_tags.append(f'<span style="background-color: #e3f2fd; color: #1976d2; padding: 4px 8px; border-radius: 12px; font-size: 12px; margin: 2px; display: inline-block;">{topic}</span>')
                    return ' '.join(topic_tags)
                else:
                    return None
            else:
                # 如果不是JSON格式，作為單一主題處理
                return f'<span style="background-color: #e3f2fd; color: #1976d2; padding: 4px 8px; border-radius: 12px; font-size: 12px; margin: 2px; display: inline-block;">{topics_hit}</span>'
        except:
            # 解析失敗，作為單一主題處理
            return f'<span style="background-color: #e3f2fd; color: #1976d2; padding: 4px 8px; border-radius: 12px; font-size: 12px; margin: 2px; display: inline-block;">{topics_hit}</span>'

    def load_initial_data(self):
        """載入初始數據"""
        # 初始化時不自動載入爆文，等用戶選擇品牌後再載入
        pass
    
    def start_analysis(self):
        """開始分析"""
        if self.brand_selector.currentIndex() <= 0:
            QMessageBox.warning(self, "警告", "請先選擇要分析的品牌")
            return
        
        # 檢查是否有爆文可供分析
        brand_text = self.brand_selector.currentText()
        brand_id = self.get_brand_id_from_display_text(brand_text)
        
        # 獲取未分析的爆文數量
        unanalyzed_posts = self.get_filtered_posts(brand_id, 0)  # 0表示未分析爆文
        
        if not unanalyzed_posts:
            reply = QMessageBox.question(
                self, 
                "提示", 
                "沒有找到未分析的爆文。是否要重新分析已分析的爆文？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
            
            # 如果用戶同意，獲取所有爆文
            unanalyzed_posts = self.get_filtered_posts(brand_id, 1)  # 1表示所有爆文
        
        if not unanalyzed_posts:
            QMessageBox.information(self, "提示", "沒有找到任何爆文數據")
            return
        
        # 確認分析參數
        min_likes = self.min_likes_field.value() if hasattr(self, 'min_likes_field') else DEFAULT_MIN_LIKES
        analysis_limit = DEFAULT_ANALYSIS_LIMIT  # 固定分析數量限制為1000篇
        
        # 獲取當前選中的模型
        model = "gpt-4.1-nano"  # 預設模型
        if hasattr(self, 'model_selector'):
            model = self.model_selector.currentData() or self.model_selector.currentText()
        
        # 過濾掉讚數不足的爆文
        filtered_posts = [post for post in unanalyzed_posts if post.get('like_count', 0) >= min_likes]
        
        if not filtered_posts:
            QMessageBox.information(self, "提示", f"沒有找到讚數超過 {min_likes} 的爆文")
            return
        
        # 限制分析數量為1000篇
        total_available = len(filtered_posts)
        posts_to_analyze = filtered_posts[:analysis_limit]
        actual_count = len(posts_to_analyze)
        
        # 準備確認對話框的訊息
        confirm_message = f"即將分析 {actual_count} 篇爆文\n"
        confirm_message += f"品牌: {brand_text}\n"
        confirm_message += f"最低讚數: {min_likes}\n"
        confirm_message += f"使用模型: {model}\n"
        
        # 如果有數量限制，加入提醒
        if total_available > analysis_limit:
            confirm_message += f"\n⚠️ 注意：發現 {total_available} 篇符合條件的爆文\n"
            confirm_message += f"由於系統限制，將只分析前 {analysis_limit} 篇\n"
        
        confirm_message += "\n是否開始分析？"
        
        # 確認對話框
        reply = QMessageBox.question(
            self,
            "確認分析",
            confirm_message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            self.execute_analysis(brand_id, posts_to_analyze, model)
    
    def execute_analysis(self, brand_id, posts, model):
        """執行分析"""
        try:
            # 使用延遲導入
            AnalysisThread = get_analysis_thread()
            
            # 更新UI狀態
            self.start_analysis_btn.setEnabled(False)
            self.start_analysis_btn.setVisible(False)
            self.stop_analysis_btn.setEnabled(True)
            self.stop_analysis_btn.setVisible(True)
            
            # 顯示進度條
            self.progress_bar.setVisible(True)
            self.progress_bar.setMaximum(100)  # 使用百分比進度
            self.progress_bar.setValue(0)
            
            # 獲取分析參數
            min_likes = getattr(self, 'min_likes_field', None)
            min_likes_value = min_likes.value() if min_likes else DEFAULT_MIN_LIKES
            
            # 使用常數配置
            limit_value = DEFAULT_ANALYSIS_LIMIT
            
            batch_size_field = getattr(self, 'batch_size_field', None)
            batch_size_value = batch_size_field.value() if batch_size_field else DEFAULT_BATCH_SIZE
            
            # 🆕 NEW: 正確獲取排除選項設定
            exclude_filtered_value = True  # 預設值
            if hasattr(self, 'exclude_filtered_checkbox'):
                exclude_filtered_value = self.exclude_filtered_checkbox.isChecked()
                logger.info(f"🔍 用戶排除設定: {'排除已分析' if exclude_filtered_value else '包含已分析'}")
            
            # 初始化分析執行緒
            self.analysis_thread = AnalysisThread(
                brand_id=brand_id,
                min_likes=min_likes_value,
                limit=limit_value,
                batch_size=batch_size_value,
                exclude_filtered=exclude_filtered_value,  # 🆕 NEW: 使用用戶實際設定
                model=model
            )
            
            # 連接信號
            self.analysis_thread.update_progress.connect(self.on_analysis_progress_percent)
            self.analysis_thread.update_status.connect(self.on_analysis_status)
            self.analysis_thread.update_detail.connect(self.on_analysis_detail)
            self.analysis_thread.analysis_finished.connect(self.on_analysis_complete_thread)
            self.analysis_thread.token_stats_updated.connect(self.update_token_stats)
            
            # 開始分析
            self.analysis_thread.start()
            
            self.add_analysis_log(f"開始分析品牌 {brand_id}，模型: {model}")
            
        except ImportError as e:
            QMessageBox.warning(self, "錯誤", f"分析模組未找到，請檢查系統配置: {str(e)}")
            self.reset_analysis_ui()
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"啟動分析時出錯: {str(e)}")
            self.reset_analysis_ui()
    
    def stop_analysis(self):
        """停止分析"""
        if hasattr(self, 'analysis_thread') and self.analysis_thread:
            self.analysis_thread.stop()
            self.add_analysis_log("用戶手動停止分析")
        
        self.reset_analysis_ui()
    
    def reset_analysis_ui(self):
        """重置分析UI狀態"""
        self.start_analysis_btn.setEnabled(True)
        self.start_analysis_btn.setVisible(True)
        self.stop_analysis_btn.setEnabled(False)
        self.stop_analysis_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("待機中...")
    
    def on_analysis_progress_percent(self, progress):
        """分析進度更新"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(f"分析中... ({progress}%)")
    
    def on_analysis_status(self, status):
        """分析狀態更新"""
        self.status_label.setText(status)
        self.add_analysis_log(status)
    
    def on_analysis_detail(self, detail):
        """分析詳情更新"""
        # 處理字典格式的詳情訊息
        if isinstance(detail, dict):
            detail_text = "\n".join([f"{k}: {v}" for k, v in detail.items()])
        else:
            detail_text = str(detail)
            
        self.add_analysis_log(detail_text)
    
    def on_analysis_complete_thread(self, success, results):
        """分析完成"""
        self.reset_analysis_ui()
        
        # 更新Token統計（如果有的話）
        if results and isinstance(results, dict):
            # 計算 analyzed_count 
            analyzed_count = results.get('new_analyzed', 0)
            filtered_count = results.get('new_matched', 0)
            
            # 刷新爆文列表
            self.refresh_posts_list()
            
            # 顯示完成訊息
            if success:
                self.add_analysis_log(f"分析完成！新分析 {analyzed_count} 篇爆文，其中 {filtered_count} 篇符合調性")
                
                QMessageBox.information(
                    self, 
                    "分析完成", 
                    f"分析完成！\n\n新分析 {analyzed_count} 篇爆文\n其中 {filtered_count} 篇符合品牌調性\n\n請查看分析結果"
                )
            else:
                self.add_analysis_log(f"分析出現問題，但已儘可能完成")
                QMessageBox.warning(
                    self,
                    "分析完成",
                    f"分析過程中出現了一些問題，但已儘可能完成分析。\n\n請查看詳細日誌和分析結果。"
                )
        else:
            self.add_analysis_log("分析完成，但無法獲取詳細結果")
            QMessageBox.information(self, "分析完成", "分析已完成，請查看結果")
    
    def update_token_stats(self, token_stats):
        """更新Token統計"""
        try:
            total_tokens = token_stats.get('total_tokens', 0)
            analyzed_posts = token_stats.get('analyzed_posts', 0)
            estimated_cost_usd = token_stats.get('estimated_cost_usd', 0)
            estimated_cost_twd = token_stats.get('estimated_cost_twd', 0)
            
            # 計算平均每篇Token
            avg_tokens = int(total_tokens / analyzed_posts) if analyzed_posts > 0 else 0
            
            # 更新UI
            self.token_total_label.setText(f"{total_tokens:,}")
            self.token_posts_label.setText(f"{analyzed_posts}")
            self.token_average_label.setText(f"{avg_tokens}")
            self.token_cost_label.setText(f"${estimated_cost_usd:.4f}")
            self.token_cost_twd_label.setText(f"NT${estimated_cost_twd:.2f}")
            
            # 更新說明
            self.token_note_label.setText(
                f"基於 {token_stats.get('model', 'unknown')} 模型的Token使用統計，"
                f"匯率 1 USD = {token_stats.get('exchange_rate', 31.5)} TWD"
            )
            
        except Exception as e:
            print(f"更新Token統計時出錯: {e}")
    
    def add_analysis_log(self, message):
        """添加分析日誌"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        
        if hasattr(self, 'detail_text'):
            self.detail_text.append(log_message)
            # 自動滾動到底部
            scrollbar = self.detail_text.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
    def load_brands_for_analysis(self):
        """載入品牌列表供分析選擇"""
        try:
            self.brand_selector.clear()
            self.brand_selector.addItem("選擇品牌...")
            
            brands = []
            
            # 從品牌管理器獲取品牌
            if self.brand_manager and hasattr(self.brand_manager, 'get_all_brands'):
                brands = self.brand_manager.get_all_brands()
            
            # 如果失敗，從目錄讀取
            if not brands:
                brands_dir = "brands"
                if os.path.exists(brands_dir) and os.path.isdir(brands_dir):
                    for item in os.listdir(brands_dir):
                        item_path = os.path.join(brands_dir, item)
                        if os.path.isdir(item_path) and item not in ["templates", "__pycache__"]:
                            config_file = os.path.join(item_path, "brand_config.yaml")
                            if os.path.exists(config_file):
                                try:
                                    with open(config_file, 'r', encoding='utf-8') as f:
                                        config_data = yaml.safe_load(f)
                                        brand_name = config_data.get("name", item)
                                        brands.append((item, brand_name))
                                except:
                                    brands.append((item, item))
            
            # 添加到選擇器
            for brand_id, brand_name in brands:
                if brand_id:
                    display_text = f"{brand_name} ({brand_id})"
                    self.brand_selector.addItem(display_text)
        
        except Exception as e:
            print(f"載入品牌列表時出錯: {e}")
            if self.brand_selector.count() <= 1:
                self.brand_selector.addItem("森林之家 (forest_house)")
    
    def on_brand_changed_for_analysis(self, index):
        """品牌選擇變更時的處理 - 🆕 修復：正確設置selected_brand屬性"""
        if index <= 0:
            # 🆕 NEW: 清空selected_brand
            self.selected_brand = None
            # 禁用查看提示詞按鈕
            if hasattr(self, 'prompt_btn'):
                self.prompt_btn.setEnabled(False)
            return
        
        # 🆕 NEW: 獲取並設置selected_brand
        brand_text = self.brand_selector.currentText()
        self.selected_brand = self.get_brand_id_from_display_text(brand_text)
        print(f"✅ 品牌選擇變更: {self.selected_brand}")
        
        # 啟用查看提示詞按鈕
        if hasattr(self, 'prompt_btn'):
            self.prompt_btn.setEnabled(True)
        
        # 刷新爆文列表
        self.refresh_posts_list()
    
    def get_brand_id_from_display_text(self, display_text):
        """從顯示文本中提取品牌ID"""
        if " (" in display_text and ")" in display_text:
            return display_text.split(" (")[1].rstrip(")")
        return display_text
    
    def show_brand_analysis_prompt(self):
        """顯示品牌調性分析提示詞設定對話框"""
        if self.brand_selector.currentIndex() <= 0:
            QMessageBox.warning(self, "警告", "請先選擇要分析的品牌")
            return
        
        brand_text = self.brand_selector.currentText()
        brand_id = self.get_brand_id_from_display_text(brand_text)
        
        try:
            # 使用延遲導入
            get_brand_relevance_batch_prompt, ai_manager = get_brand_prompt()
            
            # 獲取品牌資訊
            client = ai_manager
            brand_info = client._load_brand_info(brand_id)
            
            # 獲取一些示例文章（用於展示提示詞）
            posts = self.get_filtered_posts(brand_id, 0)[:5]  # 只取前5篇文章作為示例
            if not posts:
                # 如果沒有真實文章，使用示例文章
                posts = [
                    {"id": "example1", "text": "這是一篇示例爆文內容，用於展示分析提示詞的格式..."},
                    {"id": "example2", "text": "這是另一篇示例爆文內容，展示AI如何分析品牌調性..."}
                ]
            
            # 獲取實際使用的提示詞
            messages = get_brand_relevance_batch_prompt(brand_info, posts)
            
            # 組合提示詞內容
            prompt_text = ""
            for msg in messages:
                role = msg.get("role", "").upper()
                content = msg.get("content", "")
                prompt_text += f"# {role} PROMPT\n\n{content}\n\n{'='*50}\n\n"
            
            # 創建對話框
            dialog = QDialog(self)
            dialog.setWindowTitle(f"品牌 {brand_id} 調性分析提示詞")
            dialog.setMinimumSize(1000, 800)  # 增大對話框尺寸
            dialog.resize(1200, 900)
            
            layout = QVBoxLayout(dialog)
            
            # 添加標題
            title_label = QLabel(f"<h2>品牌 {brand_id} 的AI調性分析提示詞</h2>")
            title_label.setAlignment(Qt.AlignCenter)
            title_label.setStyleSheet("margin: 10px; padding: 10px; background-color: #f0f0f0; border-radius: 5px;")
            layout.addWidget(title_label)
            
            # 添加說明標籤
            info_label = QLabel("此提示詞用於指導AI進行品牌調性分析，評估爆文是否符合品牌調性和風格。")
            info_label.setStyleSheet("color: #666; font-style: italic; margin: 5px; padding: 5px;")
            info_label.setWordWrap(True)
            layout.addWidget(info_label)
            
            # 添加提示詞文本編輯框
            prompt_edit = QTextEdit()
            prompt_edit.setReadOnly(True)
            prompt_edit.setPlainText(prompt_text)
            prompt_edit.setStyleSheet("""
                QTextEdit {
                    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                    font-size: 11px;
                    line-height: 1.4;
                    padding: 15px;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    background-color: #fafafa;
                }
            """)
            layout.addWidget(prompt_edit)
            
            # 添加按鈕
            button_layout = QHBoxLayout()
            
            # 添加模型信息 - 使用統一的 AI 客戶端管理器
            try:
                # 從統一的 AI 客戶端管理器獲取當前模型
                current_provider = ai_manager.get_current_provider()
                
                if current_provider == "gemini":
                    current_model = ai_manager.config.get_gemini_brand_analysis_model()
                else:
                    current_model = ai_manager.config.get_brand_analysis_model()
                
                model_info = QLabel(f"使用模型: {current_model} ({current_provider.upper()})")
                model_info.setStyleSheet("color: #2C3E50; font-weight: bold; padding: 5px;")
                button_layout.addWidget(model_info)
            except Exception as e:
                print(f"獲取模型信息時出錯: {e}")
                # 備用方案
                current_model = "gpt-4.1-nano"
                model_info = QLabel(f"使用模型: {current_model} (預設)")
                model_info.setStyleSheet("color: #2C3E50; font-weight: bold; padding: 5px;")
                button_layout.addWidget(model_info)
            
            button_layout.addStretch()
            
            close_btn = QPushButton("關閉")
            close_btn.setMinimumWidth(100)
            close_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(close_btn)
            
            layout.addLayout(button_layout)
            
            # 顯示對話框
            dialog.exec_()
            
        except Exception as e:
            traceback.print_exc()
            error_msg = f"獲取品牌提示詞失敗: {str(e)}"
            print(error_msg)
            QMessageBox.warning(self, "錯誤", error_msg)
    
    def filter_posts(self):
        """過濾爆文"""
        self.refresh_posts_list()
    
    def on_sort_changed(self, index):
        """排序選項變更時調用"""
        self.refresh_posts_list()
    
    def get_filtered_posts(self, brand_id, filter_option):
        """獲取過濾後的爆文列表（支援搜尋和排序，包含topics_hit主題資訊）"""
        posts = []
        
        try:
            if not self.db_manager:
                return posts
            
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 獲取搜尋文字
            search_text = self.search_field.text().strip() if hasattr(self, 'search_field') else ""
            search_condition = ""
            search_params = []
            
            # 如果有搜尋文字，添加搜尋條件（支援內容、用戶名和主題標籤搜尋）
            if search_text:
                search_condition = " AND (p.text LIKE ? OR p.username LIKE ? OR ba.topics_hit LIKE ?)"
                search_params = [f"%{search_text}%", f"%{search_text}%", f"%{search_text}%"]
            
            # 獲取排序選項
            sort_option = "like_count_desc"  # 預設排序
            if hasattr(self, 'sort_selector') and self.sort_selector:
                sort_option = self.sort_selector.currentData() or "like_count_desc"
            
            # 根據排序選項構建ORDER BY子句
            order_by_map = {
                "like_count_desc": "p.like_count DESC",
                "like_count_asc": "p.like_count ASC",
                "score_desc": "COALESCE(ba.relevance_score, 0) DESC",
                "score_asc": "COALESCE(ba.relevance_score, 0) ASC",
                "time_desc": "p.created_at DESC",
                "time_asc": "p.created_at ASC",
                "user_asc": "p.username ASC",
                "user_desc": "p.username DESC",
                "topics_first": "CASE WHEN ba.topics_hit IS NOT NULL AND ba.topics_hit != '' AND ba.topics_hit != '[]' THEN 0 ELSE 1 END, p.like_count DESC",
                "no_topics_first": "CASE WHEN ba.topics_hit IS NULL OR ba.topics_hit = '' OR ba.topics_hit = '[]' THEN 0 ELSE 1 END, p.like_count DESC"
            }
            order_by = order_by_map.get(sort_option, "p.like_count DESC")
            
            # 根據過濾選項構建查詢
            if filter_option == 0:  # 未分析爆文
                sql = f"""
                SELECT DISTINCT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, '' as relevance_score, '未分析' as status, '' as topics_hit
                FROM viral_posts vp
                JOIN posts p ON vp.post_id = p.id
                LEFT JOIN brand_viral_posts ba ON p.id = ba.post_id AND ba.brand = ?
                WHERE ba.post_id IS NULL AND p.like_count >= ?{search_condition}
                ORDER BY {order_by}
                LIMIT 1000
                """
                params = [brand_id, 1000] + search_params
            elif filter_option == 1:  # 所有爆文
                sql = f"""
                SELECT DISTINCT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, ba.relevance_score,
                       CASE WHEN ba.post_id IS NOT NULL THEN '已分析' ELSE '未分析' END as status,
                       COALESCE(ba.topics_hit, '') as topics_hit
                FROM viral_posts vp
                JOIN posts p ON vp.post_id = p.id
                LEFT JOIN brand_viral_posts ba ON p.id = ba.post_id AND ba.brand = ?
                WHERE p.like_count >= ?{search_condition}
                ORDER BY {order_by}
                LIMIT 1000
                """
                params = [brand_id, 1000] + search_params
            elif filter_option == 2:  # 已分析爆文
                sql = f"""
                SELECT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, ba.relevance_score, '已分析' as status, 
                       COALESCE(ba.topics_hit, '') as topics_hit
                FROM brand_viral_posts ba
                JOIN posts p ON ba.post_id = p.id
                WHERE ba.brand = ?{search_condition}
                ORDER BY {order_by}
                """
                params = [brand_id] + search_params
            elif filter_option == 3:  # 高相關性爆文
                sql = f"""
                SELECT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, ba.relevance_score, '已分析' as status,
                       COALESCE(ba.topics_hit, '') as topics_hit
                FROM brand_viral_posts ba
                JOIN posts p ON ba.post_id = p.id
                WHERE ba.brand = ? AND ba.relevance_score >= 70{search_condition}
                ORDER BY {order_by}
                """
                params = [brand_id] + search_params
            elif filter_option == 4:  # 低相關性爆文
                sql = f"""
                SELECT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, ba.relevance_score, '已分析' as status,
                       COALESCE(ba.topics_hit, '') as topics_hit
                FROM brand_viral_posts ba
                JOIN posts p ON ba.post_id = p.id
                WHERE ba.brand = ? AND ba.relevance_score < 70{search_condition}
                ORDER BY {order_by}
                """
                params = [brand_id] + search_params
            elif filter_option == 5:  # 創作文
                # 獲取狀態篩選條件（從排序選擇器獲取）
                status_filter = "all"
                if hasattr(self, 'sort_selector') and self.sort_selector:
                    status_filter = self.sort_selector.currentData() or "all"
                
                # 調整搜尋條件，針對創作文的搜尋
                creation_search_condition = ""
                creation_search_params = []
                
                if search_text:
                    creation_search_condition = " AND polished_text LIKE ?"
                    creation_search_params = [f"%{search_text}%"]
                
                if status_filter == "all":
                    # 獲取所有創作文
                    sql = """
                        SELECT 'AI創作' as username, polished_text as text, status, created_at, id 
                        FROM polished_posts 
                        WHERE brand = ?{search_condition}
                        ORDER BY created_at DESC
                    """.format(search_condition=creation_search_condition)
                    params = [brand_id] + creation_search_params
                else:
                    # 根據狀態篩選創作文
                    sql = """
                        SELECT 'AI創作' as username, polished_text as text, status, created_at, id 
                        FROM polished_posts 
                        WHERE brand = ? AND status = ?{search_condition}
                        ORDER BY created_at DESC
                    """.format(search_condition=creation_search_condition)
                    params = [brand_id, status_filter] + creation_search_params
                
            elif filter_option == 6:  # 🆕 NEW: 我的最愛
                # 獲取我的最愛爆文（is_favorite = 1）
                sql = f"""
                SELECT DISTINCT p.id, p.username, p.text, p.like_count, p.reply_count, 
                       p.created_at, ba.relevance_score,
                       CASE WHEN ba.post_id IS NOT NULL THEN '已分析' ELSE '未分析' END as status,
                       COALESCE(ba.topics_hit, '') as topics_hit
                FROM posts p
                LEFT JOIN brand_viral_posts ba ON p.id = ba.post_id AND ba.brand = ?
                WHERE p.is_favorite = 1{search_condition}
                ORDER BY {order_by}
                LIMIT 1000
                """
                params = [brand_id] + search_params
                
            cursor.execute(sql, params)
            
            # 定義欄位名稱
            if filter_option == 5:  # 創作文
                columns = ['username', 'text', 'status', 'created_at', 'id']
            else:
                # 其他篩選選項的欄位 - 修正欄位映射
                if filter_option == 0:  # 未分析爆文
                    columns = ['id', 'username', 'text', 'like_count', 'reply_count', 
                              'created_at', 'relevance_score', 'status', 'topics_hit']
                elif filter_option in [1, 2, 3, 4]:  # 所有爆文、已分析爆文、高相關性、低相關性
                    columns = ['id', 'username', 'text', 'like_count', 'reply_count', 
                              'created_at', 'relevance_score', 'status', 'topics_hit']
                elif filter_option == 6:  # 🆕 NEW: 我的最愛
                    columns = ['id', 'username', 'text', 'like_count', 'reply_count', 
                              'created_at', 'relevance_score', 'status', 'topics_hit']
                else:
                    columns = ['username', 'text', 'like_count', 'reply_count', 'created_at']
            
            
            for row in cursor.fetchall():
                post = dict(zip(columns, row))
                
                # 為創作文補充缺失的欄位
                if filter_option == 5:
                    post['like_count'] = 0  # 創作文沒有讚數
                    post['reply_count'] = 0  # 創作文沒有回覆數
                    post['relevance_score'] = ''  # 創作文沒有相關性評分
                    post['analysis_reason'] = ''  # 創作文沒有分析原因
                    post['topics_hit'] = ''  # 創作文沒有主題標籤
                else:
                    # 為非創作文補充analysis_reason欄位（如果需要的話）
                    if 'analysis_reason' not in post:
                        post['analysis_reason'] = ''
                    
                posts.append(post)
                
        except Exception as e:
            print(f"獲取爆文數據時出錯: {e}")
        
        return posts
    
    def refresh_posts_list(self):
        """刷新爆文列表"""
        print("🔍 [DEBUG] refresh_posts_list 開始執行")  # 🆕 NEW: 調試信息
        
        try:
            # 清空現有數據
            self.posts_table.setRowCount(0)
            
            if self.brand_selector.currentIndex() <= 0:
                # 更新狀態
                self.posts_status_label.setText("已載入 0 篇爆文")
                print("🔍 [DEBUG] 沒有選擇品牌，停止載入")  # 🆕 NEW: 調試信息
                return
            
            brand_text = self.brand_selector.currentText()
            brand_id = self.get_brand_id_from_display_text(brand_text)
            print(f"🔍 [DEBUG] 品牌: {brand_id}")  # 🆕 NEW: 調試信息
            
            # 獲取過濾選項
            filter_index = self.filter_selector.currentIndex() if self.filter_selector else 0
            print(f"🔍 [DEBUG] 過濾選項: {filter_index}")  # 🆕 NEW: 調試信息
            
            # 根據過濾選項動態調整表格欄位
            if filter_index == 5:  # 創作文
                self.posts_table.setColumnCount(3)
                self.posts_table.setHorizontalHeaderLabels([
                    "作者", "內容預覽", "狀態"
                ])
                # 調整欄位寬度比例
                header = self.posts_table.horizontalHeader()
                header.setSectionResizeMode(0, QHeaderView.Fixed)
                header.setSectionResizeMode(1, QHeaderView.Stretch)
                header.setSectionResizeMode(2, QHeaderView.Fixed)
                self.posts_table.setColumnWidth(0, 100)  # 作者欄位
                self.posts_table.setColumnWidth(2, 120)  # 狀態欄位
            else:  # 一般爆文
                self.posts_table.setColumnCount(5)
                self.posts_table.setHorizontalHeaderLabels([
                    "用戶", "內容預覽", "讚數", "評分", "切合主題"
                ])
                # 恢復原始欄位寬度設置
                header = self.posts_table.horizontalHeader()
                header.setSectionResizeMode(0, QHeaderView.Fixed)
                header.setSectionResizeMode(1, QHeaderView.Stretch)
                header.setSectionResizeMode(2, QHeaderView.Fixed)
                header.setSectionResizeMode(3, QHeaderView.Fixed)
                header.setSectionResizeMode(4, QHeaderView.Fixed)
                self.posts_table.setColumnWidth(0, 120)
                self.posts_table.setColumnWidth(2, 80)
                self.posts_table.setColumnWidth(3, 80)
                self.posts_table.setColumnWidth(4, 120)
            
            # 🆕 NEW: 重新確保選擇模式設置正確（在改變列數後）
            self.posts_table.setSelectionBehavior(QTableWidget.SelectRows)
            self.posts_table.setSelectionMode(QTableWidget.SingleSelection)
            
            # 獲取爆文數據
            posts = self.get_filtered_posts(brand_id, filter_index)
            print(f"🔍 [DEBUG] 獲取到 {len(posts)} 篇爆文")  # 🆕 NEW: 調試信息
            
            # 填充表格
            for i, post in enumerate(posts):
                self.posts_table.insertRow(i)
                
                username = post.get('username', '')
                text_preview = (post.get('text', '')[:50] + '...') if len(post.get('text', '')) > 50 else post.get('text', '')
                
                # 創建帶樣式的表格項
                username_item = QTableWidgetItem(username)
                username_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                
                content_item = QTableWidgetItem(text_preview)
                content_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                
                self.posts_table.setItem(i, 0, username_item)
                self.posts_table.setItem(i, 1, content_item)
                
                if filter_index == 5:  # 創作文
                    # 狀態欄位
                    status = post.get('status', '未知')
                    
                    # 狀態映射和顏色設置
                    status_map = {
                        "ready": "可發布",
                        "review": "待審核", 
                        "draft": "草稿",
                        "favorite": "我的最愛"
                    }
                    display_status = status_map.get(status, status or "草稿")
                    
                    status_item = QTableWidgetItem(display_status)
                    status_item.setTextAlignment(Qt.AlignCenter)
                    
                    # 根據狀態設置顏色
                    status_colors = {
                        "可發布": QColor(34, 139, 34),     # 綠色
                        "待審核": QColor(30, 144, 255),    # 藍色
                        "草稿": QColor(255, 140, 0),       # 橙色
                        "我的最愛": QColor(233, 30, 99)    # 粉紅色
                    }
                    color = status_colors.get(display_status, QColor(128, 128, 128))
                    status_item.setForeground(color)
                    
                    self.posts_table.setItem(i, 2, status_item)
                else:  # 一般爆文
                    like_count = str(post.get('like_count', 0))
                    relevance_score = post.get('relevance_score', '')
                    status = post.get('status', '未分析')
                    topics_hit = post.get('topics_hit', '')
                    
                    likes_item = QTableWidgetItem(f"{int(like_count):,}" if like_count.isdigit() else like_count)
                    likes_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    
                    score_item = QTableWidgetItem(str(relevance_score))
                    score_item.setTextAlignment(Qt.AlignCenter)
                    
                    # 處理切合主題欄位 - 簡潔顯示
                    topics_display = self.format_topics_for_list(topics_hit, status)
                    topics_item = QTableWidgetItem(topics_display)
                    topics_item.setTextAlignment(Qt.AlignCenter)
                    
                    # 根據狀態和主題設置顏色
                    if status == "已分析":
                        if topics_hit and topics_hit.strip() and topics_hit != "[]":
                            # 有切合主題 - 綠色
                            topics_item.setForeground(QColor(34, 139, 34))  # 深綠色
                        else:
                            # 已分析但無切合主題 - 灰色
                            topics_item.setForeground(QColor(128, 128, 128))
                    else:
                        # 未分析 - 預設顏色
                        topics_item.setForeground(QTableWidgetItem().foreground())
                    
                    self.posts_table.setItem(i, 2, likes_item)
                    self.posts_table.setItem(i, 3, score_item)
                    self.posts_table.setItem(i, 4, topics_item)
            
            print(f"🔍 [DEBUG] 表格填充完成，共 {self.posts_table.rowCount()} 行")  # 🆕 NEW: 調試信息
            
            # 🆕 NEW: 關鍵修復 - 重新連接選擇變更事件
            # 首先斷開現有連接（如果存在）
            try:
                self.posts_table.selectionModel().selectionChanged.disconnect()
                print("🔍 [DEBUG] 斷開舊的選擇事件連接")  # 🆕 NEW: 調試信息
            except:
                pass  # 可能沒有現有連接
            
            # 重新連接選擇變更事件
            self.posts_table.selectionModel().selectionChanged.connect(self.on_post_selection_changed)
            print("🔍 [DEBUG] 重新連接選擇變更事件")  # 🆕 NEW: 調試信息
            
            # 更新爆文列表標題和狀態
            post_count = len(posts)
            filter_text = self.filter_selector.currentText()
            
            # 獲取當前排序選項的顯示文字
            sort_text = ""
            if hasattr(self, 'sort_selector') and self.sort_selector:
                sort_text = f" - {self.sort_selector.currentText()}"
            
            # 檢查是否有搜尋條件
            search_text = self.search_field.text().strip() if hasattr(self, 'search_field') else ""
            
            if search_text:
                self.posts_count_label.setText(f"爆文列表 ({post_count} 篇)")
                # 檢查是否是主題篩選搜尋
                if hasattr(self, 'current_topic_filter') and self.current_topic_filter == search_text:
                    self.posts_status_label.setText(f"🏷️ 主題篩選「{search_text}」找到 {post_count} 篇爆文 - {filter_text}{sort_text}")
                else:
                    self.posts_status_label.setText(f"🔍 搜尋「{search_text}」找到 {post_count} 篇爆文 - {filter_text}{sort_text}")
            else:
                self.posts_count_label.setText(f"爆文列表 ({post_count} 篇)")
                self.posts_status_label.setText(f"已載入 {post_count} 篇爆文 - {filter_text}{sort_text}")
            
            print(f"🔍 [DEBUG] refresh_posts_list 完成，狀態: {self.posts_status_label.text()}")  # 🆕 NEW: 調試信息
                
        except Exception as e:
            print(f"🔍 [DEBUG] 刷新爆文列表時出錯: {e}")  # 🆕 NEW: 調試信息
            import traceback
            traceback.print_exc()  # 🆕 NEW: 打印完整錯誤堆棧
            self.add_analysis_log(f"刷新爆文列表時出錯: {e}")
            # 更新狀態
            self.posts_status_label.setText("載入爆文時發生錯誤")

    def on_search_text_changed(self, text):
        """當搜尋文字變更時調用"""
        # 即時搜尋（輸入時實時過濾）
        if text.strip():
            # 有搜尋文字時，立即更新結果
            self.refresh_posts_list()
        elif not text.strip() and hasattr(self, '_last_search_text') and self._last_search_text:
            # 清空搜尋時，恢復原始結果並清除篩選標籤
            if hasattr(self, 'current_topic_filter') and self.current_topic_filter:
                self.clear_filter_tags()
                self.current_topic_filter = None
            self.refresh_posts_list()
        
        self._last_search_text = text.strip()

    def perform_search(self):
        """執行搜尋（按Enter鍵時調用）"""
        search_text = self.search_field.text().strip()
        if search_text:
            self.refresh_posts_list()
            self.add_analysis_log(f"🔍 搜尋關鍵字: {search_text}")
        else:
            self.refresh_posts_list()
            self.add_analysis_log("🔍 清空搜尋，顯示所有結果")

    def toggle_advanced_settings(self, checked):
        """切換進階設定顯示狀態"""
        self.advanced_section.setVisible(checked)
        
        # 動態調整控制卡片的高度
        if checked:
            # 展開進階設定時，增加控制卡片的最小高度
            self.advanced_section.parent().setMinimumHeight(180)  # 增加高度以容納進階設定
        else:
            # 收合進階設定時，恢復控制卡片的原始最小高度
            self.advanced_section.parent().setMinimumHeight(100)
        
        # 強制重繪以確保高度變化生效
        self.advanced_section.parent().updateGeometry()
        self.advanced_section.parent().update()

    def create_posts_list_section(self):
        """創建爆文列表區域"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 16, 20)
        
        # 標題區域
        header_layout = QHBoxLayout()
        
        # 爆文列表標題和數量
        self.posts_count_label = QLabel("爆文列表")
        self.posts_count_label.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0;
            }
        """)
        header_layout.addWidget(self.posts_count_label)
        
        # 功能按鈕組（查看提示詞和刷新）
        function_layout = QHBoxLayout()
        function_layout.setSpacing(12)
        
        # 查看提示詞按鈕
        self.prompt_btn = QPushButton("📋 查看提示詞")
        self.prompt_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #e8eaed;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
                color: #5f6368;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #1a73e8;
            }
            QPushButton:disabled {
                background-color: #f8f9fa;
                color: #9aa0a6;
                border-color: #f1f3f4;
            }
        """)
        self.prompt_btn.clicked.connect(self.show_brand_analysis_prompt)
        self.prompt_btn.setEnabled(False)  # 初始禁用，需要先選擇品牌
        
        # 刷新按鈕
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #e8eaed;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
                color: #5f6368;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #1a73e8;
            }
        """)
        self.refresh_btn.clicked.connect(self.refresh_posts_list)
        
        function_layout.addWidget(self.prompt_btn)
        function_layout.addWidget(self.refresh_btn)
        header_layout.addLayout(function_layout)
        
        header_layout.addStretch()
        
        # 排序選擇器
        sort_layout = QHBoxLayout()
        sort_layout.setSpacing(6)
        
        self.sort_label = QLabel("排序:")  # 改為成員變數，方便動態修改
        self.sort_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 12px;
                font-weight: 500;
                margin: 0;
            }
        """)
        sort_layout.addWidget(self.sort_label)
        
        self.sort_selector = QComboBox()
        self.sort_selector.addItem("讚數 (高到低)", "like_count_desc")
        self.sort_selector.addItem("讚數 (低到高)", "like_count_asc")
        self.sort_selector.addItem("評分 (高到低)", "score_desc")
        self.sort_selector.addItem("評分 (低到高)", "score_asc")
        self.sort_selector.addItem("發布時間 (新到舊)", "time_desc")
        self.sort_selector.addItem("發布時間 (舊到新)", "time_asc")
        self.sort_selector.addItem("用戶名 (A-Z)", "user_asc")
        self.sort_selector.addItem("用戶名 (Z-A)", "user_desc")
        self.sort_selector.addItem("有主題優先", "topics_first")
        self.sort_selector.addItem("無主題優先", "no_topics_first")
        self.sort_selector.setStyleSheet("""
            QComboBox {
                padding: 6px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
                min-width: 120px;
            }
            QComboBox:hover {
                border-color: #1E6E5F;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
            }
        """)
        self.sort_selector.currentIndexChanged.connect(self.on_sort_changed)
        sort_layout.addWidget(self.sort_selector)
        
        header_layout.addLayout(sort_layout)
        
        layout.addLayout(header_layout)
        
        # 狀態顯示區域
        status_layout = QHBoxLayout()
        status_layout.setSpacing(8)
        status_layout.setContentsMargins(0, 0, 0, 8)
        
        self.status_icon = QLabel("📊")
        self.status_icon.setStyleSheet("font-size: 14px; color: #5f6368;")
        status_layout.addWidget(self.status_icon)
        
        self.posts_status_label = QLabel("已載入 0 篇爆文")
        self.posts_status_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                margin: 0;
            }
        """)
        status_layout.addWidget(self.posts_status_label)
        
        # 添加篩選標籤容器
        self.filter_tags_container = QWidget()
        filter_tags_layout = QHBoxLayout(self.filter_tags_container)
        filter_tags_layout.setContentsMargins(0, 0, 0, 0)
        filter_tags_layout.setSpacing(8)
        self.filter_tags_layout = filter_tags_layout
        status_layout.addWidget(self.filter_tags_container)
        
        status_layout.addStretch()
        
        layout.addLayout(status_layout)
        
        # 爆文表格
        self.posts_table = QTableWidget(0, 5)
        self.posts_table.setHorizontalHeaderLabels([
            "用戶", "內容預覽", "讚數", "評分", "切合主題"
        ])
        
        # Apple風格表格樣式 - 修正選中狀態樣式問題
        self.posts_table.setStyleSheet("""
            QTableWidget {
                border: none;
                background-color: transparent;
                gridline-color: #f1f3f4;
                font-size: 13px;
                selection-background-color: rgba(26, 115, 232, 0.08);
                alternate-background-color: transparent;
            }
            QTableWidget::item {
                padding: 12px 8px;
                border-bottom: 1px solid #f1f3f4;
                background-color: transparent;
            }
            QTableWidget::item:selected {
                background-color: rgba(26, 115, 232, 0.08);
                color: #1a73e8;
                border: none;
            }
            QTableWidget::item:focus {
                background-color: rgba(26, 115, 232, 0.08);
                color: #1a73e8;
                border: none;
                outline: none;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                border: none;
                border-bottom: 1px solid #e8eaed;
                padding: 12px 8px;
                font-size: 12px;
                font-weight: 600;
                color: #5f6368;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background-color: #BDC3C7;
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #95A5A6;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        # 設置表格屬性
        header = self.posts_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # 用戶
        header.setSectionResizeMode(1, QHeaderView.Stretch)           # 內容預覽
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # 讚數
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # 評分
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 狀態
        
        self.posts_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.posts_table.setSelectionMode(QTableWidget.SingleSelection)
        self.posts_table.setAlternatingRowColors(False)
        self.posts_table.verticalHeader().setVisible(False)
        
        # 禁用表格編輯功能（防止雙擊進入編輯模式）
        self.posts_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        # 連接事件
        self.posts_table.selectionModel().selectionChanged.connect(self.on_post_selection_changed)
        self.posts_table.doubleClicked.connect(self.view_selected_post_detail)
        
        layout.addWidget(self.posts_table)
        
        # 表格下方的操作按鈕區域（左下角）
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)
        bottom_layout.setContentsMargins(0, 8, 0, 0)
        
        # 檢視詳情按鈕
        self.view_detail_btn = QPushButton("🔍 檢視詳情")
        self.view_detail_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #e8eaed;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                color: #5f6368;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #1a73e8;
            }
            QPushButton:disabled {
                background-color: #f8f9fa;
                color: #9aa0a6;
                border-color: #f1f3f4;
            }
        """)
        self.view_detail_btn.clicked.connect(self.view_selected_post_detail)
        self.view_detail_btn.setEnabled(False)
        
        bottom_layout.addWidget(self.view_detail_btn)
        
        # 🆕 NEW: 刪除創作文按鈕（僅在創作文模式下顯示）
        self.delete_polished_btn = QPushButton("🗑️ 刪除創作文")
        self.delete_polished_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #ea4335;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                color: #ea4335;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #ea4335;
                color: white;
            }
            QPushButton:disabled {
                background-color: #f8f9fa;
                color: #9aa0a6;
                border-color: #f1f3f4;
            }
        """)
        self.delete_polished_btn.clicked.connect(self.delete_selected_polished_post)
        self.delete_polished_btn.setEnabled(False)
        self.delete_polished_btn.setVisible(False)  # 初始隱藏
        
        bottom_layout.addWidget(self.delete_polished_btn)
        
        # 🆕 NEW: 刪除爆文按鈕（用於刪除原始爆文）
        self.delete_post_btn = QPushButton("🗑️ 刪除爆文")
        self.delete_post_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #d32f2f;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                color: #d32f2f;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #d32f2f;
                color: white;
            }
            QPushButton:disabled {
                background-color: #f8f9fa;
                color: #9aa0a6;
                border-color: #f1f3f4;
            }
        """)
        self.delete_post_btn.clicked.connect(self.delete_selected_post)
        self.delete_post_btn.setEnabled(False)  # 初始禁用
        self.delete_post_btn.setVisible(True)   # 在一般模式下顯示
        
        bottom_layout.addWidget(self.delete_post_btn)
        bottom_layout.addStretch()  # 推到左邊
        
        layout.addLayout(bottom_layout)
        
        return section

    def create_content_card(self):
        """創建內容卡片（爆文列表和預覽）- 使用動態分割器支援三欄模式"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 12px;
                border: none;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 創建主分割器（水平）
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #f1f3f4;
                width: 1px;
            }
            QSplitter::handle:hover {
                background-color: #e8eaed;
            }
        """)
        
        # 左側：爆文列表
        left_section = self.create_posts_list_section()
        self.main_splitter.addWidget(left_section)
        
        # 右側：內容預覽
        right_section = self.create_preview_section()
        self.main_splitter.addWidget(right_section)
        
        # 設置初始比例（左側60%，右側40% - 即6:4比例）
        self.main_splitter.setSizes([600, 400])
        
        layout.addWidget(self.main_splitter)
        
        return card

    def on_analysis_link_clicked(self, url):
        """當分析結果中的連結被點擊時調用"""
        print(f"✅ [主題點擊] URL: {url}")  # 🔧 簡化調試信息
        try:
            # 檢查是否是主題標籤的點擊
            if url.startswith("#"):
                # 處理類似 "#topic:主題名稱" 的URL
                if "topic:" in url:
                    topic = url.replace("#", "").replace("topic:", "")
                    print(f"✅ [主題點擊] 主題名稱: {topic}")  # 🔧 簡化調試信息
                    self.on_topic_clicked(topic)
                else:
                    # 處理其他類型的fragment連結
                    topic = url.replace("#", "")
                    print(f"✅ [主題點擊] 主題名稱（無前綴）: {topic}")  # 🔧 簡化調試信息
                    self.on_topic_clicked(topic)
            else:
                # 處理其他類型的連結
                QMessageBox.information(self, "連結點擊", f"點擊了連結: {url}")
        except Exception as e:
            print(f"❌ 處理連結點擊時出錯: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "錯誤", f"處理連結時出錯: {str(e)}")

    def clear_preview_area(self):
        """清空預覽區域"""
        try:
            self.content_preview.setPlainText("選擇爆文以查看完整內容...")
            self.content_preview.setReadOnly(True)
            self.content_preview.setStyleSheet("""
                QTextEdit {
                    border: 1px solid #e8eaed;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 14px;
                    line-height: 1.5;
                    background-color: #fafafa;
                    color: #5f6368;
                }
            """)
            
            self.analysis_result.setText("尚未分析")
            self.analysis_result.setVisible(True)
            
            # 隱藏編輯控制區域（如果存在）
            if hasattr(self, 'edit_controls_widget'):
                self.edit_controls_widget.setVisible(False)
            
            self.media_group.setVisible(False)
            
            # 清空媒體預覽
            if hasattr(self, 'media_container_layout'):
                for i in reversed(range(self.media_container_layout.count())):
                    item = self.media_container_layout.itemAt(i)
                    if item and item.widget():
                        item.widget().deleteLater()
                    
        except Exception as e:
            print(f"清空預覽區域時出錯: {e}")

    def send_current_to_creation(self):
        """發送當前預覽的內容到創作頁面"""
        current_content = self.content_preview.toPlainText()
        if current_content and current_content != "選擇爆文以查看完整內容..." and current_content != "無法載入完整內容":
            try:
                if self.parent and hasattr(self.parent, 'switch_to_creation_with_content'):
                    self.parent.switch_to_creation_with_content(current_content)
                    QMessageBox.information(self, "成功", "已發送到內容創作頁面！")
                else:
                    QMessageBox.information(self, "提示", f"內容已複製:\n\n{current_content[:100]}...")
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"發送到內容創作時出錯: {str(e)}")
        else:
            QMessageBox.warning(self, "提示", "請先選擇一篇爆文並載入完整內容")

    def show_execution_monitor(self):
        """顯示執行監控對話框"""
        try:
            from ui.modules.analysis_components.execution_monitor_dialog import ExecutionMonitorDialog
            dialog = ExecutionMonitorDialog(self)
            dialog.exec_()
        except ImportError as e:
            QMessageBox.warning(self, "錯誤", f"無法載入執行監控對話框: {str(e)}")
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"顯示執行監控時出錯: {str(e)}")

    def create_removable_filter_tag(self, text, tag_type="topic"):
        """創建可移除的篩選標籤"""
        tag_widget = QWidget()
        tag_widget.setStyleSheet("""
            QWidget {
                background-color: #e3f2fd;
                border: 1px solid #90caf9;
                border-radius: 16px;
                padding: 0;
                margin: 0;
            }
            QWidget:hover {
                background-color: #bbdefb;
            }
        """)
        tag_widget.setFixedHeight(32)
        
        tag_layout = QHBoxLayout(tag_widget)
        tag_layout.setContentsMargins(12, 6, 8, 6)
        tag_layout.setSpacing(6)
        
        # 標籤文字
        tag_label = QLabel(f"🏷️ {text}")
        tag_label.setStyleSheet("""
            QLabel {
                color: #1976d2;
                font-size: 12px;
                font-weight: 500;
                background-color: transparent;
                border: none;
                padding: 0;
                margin: 0;
            }
        """)
        tag_layout.addWidget(tag_label)
        
        # 移除按鈕
        remove_btn = QPushButton("✕")
        remove_btn.setFixedSize(18, 18)
        remove_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976d2;
                color: white;
                border: none;
                border-radius: 9px;
                font-size: 10px;
                font-weight: bold;
                padding: 0;
                margin: 0;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #b71c1c;
            }
        """)
        
        # 連接移除事件
        if tag_type == "topic":
            remove_btn.clicked.connect(lambda: self.remove_topic_filter())
        
        tag_layout.addWidget(remove_btn)
        
        return tag_widget

    def add_topic_filter_tag(self, topic):
        """添加主題篩選標籤"""
        # 先清除現有的篩選標籤
        self.clear_filter_tags()
        
        # 創建新的篩選標籤
        filter_tag = self.create_removable_filter_tag(topic, "topic")
        self.filter_tags_layout.addWidget(filter_tag)
        
        # 記錄當前篩選狀態
        self.current_topic_filter = topic

    def remove_topic_filter(self):
        """移除主題篩選"""
        try:
            # 清除篩選標籤
            self.clear_filter_tags()
            
            # 清除搜尋欄位
            if hasattr(self, 'search_field') and self.search_field:
                self.search_field.clear()
            
            # 清除篩選狀態
            self.current_topic_filter = None
            
            # 重新載入完整列表
            self.refresh_posts_list()
            
        except Exception as e:
            print(f"移除主題篩選時出錯: {e}")

    def clear_filter_tags(self):
        """清除所有篩選標籤"""
        # 移除所有篩選標籤
        for i in reversed(range(self.filter_tags_layout.count())):
            item = self.filter_tags_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()

    def keyPressEvent(self, event):
        """處理鍵盤事件 - 左右鍵控制主標籤頁切換"""
        # Ctrl + 左右鍵：切換主標籤頁
        if event.modifiers() == Qt.ControlModifier:
            if self.parent and hasattr(self.parent, 'main_content'):
                current_index = self.parent.main_content.currentIndex()
                total_tabs = self.parent.main_content.count()
                
                if event.key() == Qt.Key_Left:
                    # Ctrl+左鍵：切換到上一個主標籤
                    new_index = (current_index - 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                    return
                elif event.key() == Qt.Key_Right:
                    # Ctrl+右鍵：切換到下一個主標籤
                    new_index = (current_index + 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                    return
        
        # 單純左右鍵：也切換主標籤頁（分析頁面沒有傳統意義的子分頁）
        elif event.key() in (Qt.Key_Left, Qt.Key_Right):
            if self.parent and hasattr(self.parent, 'main_content'):
                current_index = self.parent.main_content.currentIndex()
                total_tabs = self.parent.main_content.count()
                
                if event.key() == Qt.Key_Left:
                    # 左鍵：切換到上一個標籤
                    new_index = (current_index - 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                    return
                elif event.key() == Qt.Key_Right:
                    # 右鍵：切換到下一個標籤
                    new_index = (current_index + 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                    return
        
        # 如果沒有處理，傳遞給父類
        super().keyPressEvent(event)

    def get_optimal_image_size(self):
        """計算最佳圖片顯示尺寸 - 螢幕寬度的1/4"""
        try:
            # 獲取螢幕尺寸
            desktop = QApplication.desktop()
            screen_rect = desktop.screenGeometry()
            screen_width = screen_rect.width()
            
            # 計算目標寬度（螢幕寬度的1/4）
            target_width = screen_width // 4
            
            # 設置合理的範圍限制
            min_width = 200  # 最小寬度
            max_width = 400  # 最大寬度
            
            # 確保在合理範圍內
            optimal_width = max(min_width, min(target_width, max_width))
            
            return optimal_width
        except Exception as e:
            print(f"[DEBUG] 計算最佳圖片尺寸失敗: {e}")
            return 300  # 預設值

    def create_image_preview_widget(self, image_url, index, current_post_id=None):
        """為媒體創建圖片預覽部件 - 備用方案，自適應尺寸"""
        print(f"[DEBUG] 創建備用圖片預覽部件: URL={image_url[:80]}..., post_id={current_post_id}")
        
        # 獲取最佳顯示寬度
        optimal_width = self.get_optimal_image_size()
        
        # 創建媒體項目容器 - 先設定預設高度，之後會根據圖片調整
        media_item = QWidget()
        media_item.setFixedWidth(optimal_width + 20)  # 加上邊距
        media_item.setStyleSheet("""
            QWidget {
                border: 1px solid #e8eaed;
                border-radius: 12px;
                background-color: white;
                margin: 0;
            }
        """)
        
        media_layout = QVBoxLayout(media_item)
        media_layout.setContentsMargins(10, 10, 10, 10)
        media_layout.setSpacing(8)
        
        # 創建圖片標籤 - 初始設定，稍後會根據圖片調整
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setFixedWidth(optimal_width)
        image_label.setScaledContents(True)  # 等比例縮放內容
        image_label.setStyleSheet("""
            QLabel {
                border: 1px solid #f1f3f4;
                border-radius: 8px;
                background-color: #fafafa;
            }
        """)
        
        # 嘗試載入本地圖片（使用MediaManager）
        local_image_loaded = False
        
        try:
            # 使用MediaManager載入本地圖片
            if current_post_id and hasattr(self, 'media_manager'):
                local_path = self.media_manager.get_local_media_path(image_url, current_post_id)
                if local_path and os.path.exists(local_path):
                    pixmap = QPixmap(local_path)
                    if not pixmap.isNull():
                        # 計算等比例縮放後的高度
                        original_width = pixmap.width()
                        original_height = pixmap.height()
                        if original_width > 0:
                            scale_ratio = optimal_width / original_width
                            display_height = int(original_height * scale_ratio)
                        else:
                            display_height = optimal_width
                        
                        # 等比例縮放圖片
                        scaled_pixmap = pixmap.scaled(
                            optimal_width, display_height,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                        
                        # 設定圖片和高度
                        image_label.setFixedHeight(display_height)
                        image_label.setPixmap(scaled_pixmap)
                        
                        # 調整容器高度
                        media_item.setFixedHeight(display_height + 70)  # 加上標籤和邊距
                        
                        local_image_loaded = True
                        print(f"[DEBUG] 成功載入本地圖片: {local_path} -> {optimal_width}x{display_height}")
        except Exception as e:
            print(f"[DEBUG] MediaManager載入失敗: {e}")
        
        # 如果本地圖片載入失敗，嘗試下載或顯示錯誤狀態
        if not local_image_loaded:
            # 設定預設高度和錯誤狀態
            default_height = optimal_width * 3 // 4  # 4:3 比例
            image_label.setFixedHeight(default_height)
            media_item.setFixedHeight(default_height + 70)
            
            # 嘗試從快取載入或下載圖片
            try:
                cache_file = self.get_cache_file_path(image_url)
                if os.path.exists(cache_file):
                    # 從快取載入
                    pixmap = QPixmap(cache_file)
                    if not pixmap.isNull():
                        # 等比例縮放
                        scaled_pixmap = pixmap.scaled(
                            optimal_width, default_height,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                        image_label.setPixmap(scaled_pixmap)
                        print(f"[DEBUG] 從快取載入圖片: {cache_file}")
                    else:
                        self.show_image_error(image_label, "快取檔案損壞")
                else:
                    # 顯示下載中狀態，然後嘗試下載
                    image_label.setText("📥\n正在下載...")
                    image_label.setStyleSheet("""
                        QLabel {
                            border: 1px solid #f1f3f4;
                            border-radius: 8px;
                            background-color: #fff3e0;
                            color: #e65100;
                            font-size: 12px;
                        }
                    """)
                    # 開始下載
                    self.download_and_cache_image(image_label, image_url, cache_file)
            except Exception as e:
                print(f"[DEBUG] 圖片處理失敗: {e}")
                self.show_image_error(image_label, "載入失敗")
        
        # 狀態標籤
        if local_image_loaded:
            status_text = "📁 本地檔案"
            status_color = "#34a853"
        else:
            status_text = f"#{index+1} 網路圖片"
            status_color = "#9aa0a6"
        
        status_label = QLabel(status_text)
        status_label.setAlignment(Qt.AlignCenter)
        status_label.setStyleSheet(f"""
            QLabel {{
                font-size: 10px;
                color: {status_color};
                background: transparent;
                border: none;
                margin: 0;
                padding: 2px;
            }}
        """)
        status_label.setToolTip(image_url[:100] + "..." if len(image_url) > 100 else image_url)
        
        media_layout.addWidget(image_label)
        media_layout.addWidget(status_label)
        
        return media_item
    
    def get_cache_file_path(self, image_url):
        """獲取圖片快取檔案路徑"""
        import hashlib
        url_hash = hashlib.md5(image_url.encode()).hexdigest()
        cache_filename = f"cached_image_{url_hash}.jpg"
        return os.path.join(self.image_cache_dir, cache_filename)

    def delete_selected_polished_post(self):
        """刪除選中的創作文"""
        try:
            # 檢查是否有選中的行
            selected_indexes = self.posts_table.selectionModel().selectedRows()
            if not selected_indexes:
                QMessageBox.warning(self, "警告", "請先選擇要刪除的創作文")
                return
                
            row = selected_indexes[0].row()
            
            # 獲取創作文信息
            author_item = self.posts_table.item(row, 0)
            content_item = self.posts_table.item(row, 1)
            status_item = self.posts_table.item(row, 2)
            
            if not (author_item and content_item and status_item):
                QMessageBox.warning(self, "錯誤", "無法獲取創作文信息")
                return
                
            content_preview = content_item.text()
            status = status_item.text()
            
            # 確認刪除
            reply = QMessageBox.question(
                self, 
                "確認刪除創作文", 
                f"確定要刪除這篇創作文嗎？\n\n內容預覽：{content_preview[:100]}{'...' if len(content_preview) > 100 else ''}\n狀態：{status}\n\n⚠️ 此操作無法復原！",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return
                
            # 從資料庫刪除
            if not self.db_manager:
                QMessageBox.critical(self, "錯誤", "資料庫管理器未初始化")
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 根據內容預覽查詢並刪除對應的創作文
            cursor.execute("""
                SELECT id FROM polished_posts 
                WHERE polished_text LIKE ?
                ORDER BY created_at DESC
                LIMIT 1
            """, (f"{content_preview[:50]}%",))
            
            result = cursor.fetchone()
            if result:
                polished_post_id = result[0]
                
                # 刪除創作文記錄
                cursor.execute("DELETE FROM polished_posts WHERE id = ?", (polished_post_id,))
                conn.commit()
                
                # 顯示成功消息
                QMessageBox.information(self, "刪除成功", "創作文已成功刪除")
                
                # 記錄日誌
                self.add_analysis_log(f"🗑️ 已刪除創作文: {content_preview[:50]}...")
                
                # 刷新列表
                self.refresh_posts_list()
                
                # 清空預覽區域
                self.clear_preview_area()
                
                # 通知父組件刷新統計數據
                if self.parent and hasattr(self.parent, 'refresh_dashboard_stats'):
                    self.parent.refresh_dashboard_stats()
                    
                print(f"✅ 創作文已刪除 - ID: {polished_post_id}")
                
            else:
                QMessageBox.warning(self, "錯誤", "在資料庫中找不到對應的創作文記錄")
                
        except Exception as e:
            error_msg = f"刪除創作文時出錯: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "刪除失敗", error_msg)

    def delete_selected_post(self):
        """刪除選中的爆文（永久刪除）"""
        try:
            # 檢查是否有選中的行
            selected_indexes = self.posts_table.selectionModel().selectedRows()
            if not selected_indexes:
                QMessageBox.warning(self, "警告", "請先選擇要刪除的爆文")
                return
                
            row = selected_indexes[0].row()
            
            # 獲取文章信息
            username_item = self.posts_table.item(row, 0)
            content_item = self.posts_table.item(row, 1)
            
            if not (username_item and content_item):
                QMessageBox.warning(self, "錯誤", "無法獲取文章信息")
                return
                
            username = username_item.text()
            content_preview = content_item.text()
            
            # 從資料庫獲取完整文章信息以取得post_id
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 根據當前過濾選項獲取正確的post_id
            filter_index = self.filter_selector.currentIndex() if hasattr(self, 'filter_selector') else 0
            
            if filter_index == 5:  # 創作文模式
                QMessageBox.warning(self, "錯誤", "請使用'刪除創作文'功能來刪除創作文")
                return
            else:
                # 一般爆文模式 - 從posts表查詢
                cursor.execute("""
                    SELECT id, text, media_urls, like_count 
                    FROM posts 
                    WHERE username = ? AND text LIKE ? 
                    AND is_deleted = 0
                    ORDER BY like_count DESC 
                    LIMIT 1
                """, (username, f"{content_preview[:50]}%"))
                
            post_data = cursor.fetchone()
            
            if not post_data:
                QMessageBox.warning(self, "錯誤", "無法找到對應的文章記錄")
                return
                
            post_id, full_text, media_urls, like_count = post_data
            
            # 確認對話框
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Warning)
            msg.setWindowTitle("確認刪除爆文")
            msg.setText("⚠️ 此操作將永久刪除這篇爆文")
            msg.setInformativeText(f"""
作者：{username}
按讚數：{like_count}
內容：{full_text[:100]}{'...' if len(full_text) > 100 else ''}

⚠️ 注意：
• 文章將從爆文庫中永久移除
• 如有關聯的圖檔也會一併刪除
• 此文章ID將加入黑名單，防止重複爬取
• 此操作無法復原！

確定要刪除嗎？
            """)
            msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            msg.setDefaultButton(QMessageBox.No)
            
            if msg.exec_() == QMessageBox.Yes:
                try:
                    # 1. 刪除關聯的媒體檔案
                    if media_urls:
                        import json
                        import os
                        try:
                            urls_list = json.loads(media_urls) if media_urls else []
                            for url in urls_list:
                                # 刪除本地快取檔案
                                cache_file = self.get_cache_file_path(url)
                                if os.path.exists(cache_file):
                                    os.remove(cache_file)
                                    print(f"已刪除圖檔: {cache_file}")
                        except Exception as e:
                            print(f"刪除媒體檔案時出錯: {e}")
                    
                    # 2. 加入黑名單
                    cursor.execute("""
                        INSERT OR REPLACE INTO deleted_posts_blacklist 
                        (post_id, username, like_count, deleted_at, deletion_reason, content_summary)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        post_id, 
                        username, 
                        like_count, 
                        datetime.datetime.now().isoformat(),  # 🔧 修復: 使用正確的datetime調用
                        "用戶手動刪除",  # 🔧 修復: 使用正確的欄位名稱deletion_reason
                        full_text[:200]  # 保存前200字作為摘要，使用正確的欄位名稱content_summary
                    ))
                    
                    # 3. 標記文章為已刪除（軟刪除）
                    cursor.execute("""
                        UPDATE posts 
                        SET is_deleted = 1
                        WHERE id = ?
                    """, (post_id,))
                    
                    # 4. 刪除相關的分析記錄（可選）
                    cursor.execute("""
                        DELETE FROM brand_viral_posts 
                        WHERE post_id = ?
                    """, (post_id,))
                    
                    conn.commit()
                    
                    # 5. 顯示成功訊息並刷新列表
                    self.add_analysis_log(f"✅ 已刪除爆文 - 作者: {username}, 按讚數: {like_count}")
                    
                    # 6. 刷新爆文列表和儀表板統計
                    self.refresh_posts_list()
                    
                    # 7. 清空預覽區域
                    self.clear_preview_area()
                    
                    QMessageBox.information(self, "刪除成功", "爆文已刪除並加入黑名單")
                    
                except Exception as e:
                    conn.rollback()
                    raise e
            
        except Exception as e:
            print(f"刪除爆文時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"刪除爆文時出錯: {str(e)}")
            import traceback
            traceback.print_exc()

    def toggle_favorite(self):
        """切換收藏狀態"""
        try:
            if not hasattr(self, 'current_post_id') or not self.current_post_id:
                QMessageBox.warning(self, "提示", "請先選擇一篇爆文")
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 獲取當前收藏狀態
            cursor.execute("SELECT is_favorite FROM posts WHERE id = ?", (self.current_post_id,))
            result = cursor.fetchone()
            
            if not result:
                QMessageBox.warning(self, "錯誤", "找不到對應的文章")
                return
                
            current_favorite = result[0] or 0  # 處理None值
            new_favorite = 1 if current_favorite == 0 else 0
            
            # 更新收藏狀態
            cursor.execute("""
                UPDATE posts 
                SET is_favorite = ? 
                WHERE id = ?
            """, (new_favorite, self.current_post_id))
            
            conn.commit()
            
            # 更新愛心按鈕外觀
            self.update_favorite_button(new_favorite)
            
            # 記錄日誌
            action = "加入收藏" if new_favorite else "取消收藏"
            self.add_analysis_log(f"💝 {action}爆文 - ID: {self.current_post_id}")
            
            # 如果當前在"我的最愛"篩選模式且取消收藏，刷新列表
            if hasattr(self, 'filter_selector') and self.filter_selector.currentIndex() == 6 and not new_favorite:
                self.refresh_posts_list()
                
        except Exception as e:
            print(f"切換收藏狀態時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"操作失敗: {str(e)}")

    def update_favorite_button(self, is_favorite):
        """更新愛心按鈕的外觀"""
        if is_favorite:
            # 已收藏 - 實心愛心
            self.favorite_btn.setText("♥")
            self.favorite_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    color: #ea4335;
                    font-size: 18px;
                    border-radius: 16px;
                    text-align: center;
                    padding: 0px;
                }
                QPushButton:hover {
                    background-color: #fce8e6;
                    color: #d32f2f;
                }
                QPushButton:pressed {
                    background-color: #f8bbb6;
                }
            """)
            self.favorite_btn.setToolTip("點擊取消收藏")
        else:
            # 未收藏 - 空心愛心
            self.favorite_btn.setText("♡")
            self.favorite_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    color: #5f6368;
                    font-size: 18px;
                    border-radius: 16px;
                    text-align: center;
                    padding: 0px;
                }
                QPushButton:hover {
                    background-color: #f1f3f4;
                    color: #ea4335;
                }
                QPushButton:pressed {
                    background-color: #e8eaed;
                }
            """)
            self.favorite_btn.setToolTip("點擊收藏")

    def check_and_update_favorite_status(self, post_id):
        """檢查並更新愛心按鈕狀態"""
        try:
            self.current_post_id = post_id
            
            if not post_id:
                self.favorite_btn.setVisible(False)
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT is_favorite FROM posts WHERE id = ?", (post_id,))
            result = cursor.fetchone()
            
            if result:
                is_favorite = result[0] or 0  # 處理None值
                self.update_favorite_button(is_favorite)
                self.favorite_btn.setVisible(True)
            else:
                self.favorite_btn.setVisible(False)
                
        except Exception as e:
            print(f"檢查收藏狀態時出錯: {e}")
            self.favorite_btn.setVisible(False)
