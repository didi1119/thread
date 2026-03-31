#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
品牌管理標籤頁模組 - 完全複製原版實現並修復功能
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                            QLabel, QPushButton, QComboBox, QTabWidget, QLineEdit,
                            QTextEdit, QListWidget, QTableWidget, QTableWidgetItem,
                            QGroupBox, QHeaderView, QMessageBox, QInputDialog,
                            QDialog, QListWidgetItem, QAbstractItemView, QFileDialog,
                            QDialogButtonBox)
from PyQt5.QtCore import Qt
import os
import yaml
import time
import re

class BrandTab(QWidget):
    """品牌管理標籤頁 - 完全複製原版實現並修復功能"""
    
    def __init__(self, parent=None, brand_manager=None):
        super().__init__(parent)
        self.parent = parent
        self.brand_manager = brand_manager
        
        # 設置鍵盤焦點，讓標籤頁能接收鍵盤事件
        self.setFocusPolicy(Qt.StrongFocus)
        
        # 從父組件獲取樣式顏色（與原版一致）
        if parent and hasattr(parent, 'brand_color'):
            self.brand_color = parent.brand_color
            self.secondary_color = parent.secondary_color
            self.accent_color = parent.accent_color
            self.text_color = parent.text_color
            self.panel_color = parent.panel_color
        else:
            # 默認顏色（與原版一致）
            self.brand_color = "#1E6E5F"
            self.secondary_color = "#4BAEA0"
            self.accent_color = "#F39C12"
            self.text_color = "#2C3E50"
            self.panel_color = "#FFFFFF"
        
        # 初始化UI元件引用（與原版一致）
        self.brand_selector = None
        self.brand_id_field = None
        self.brand_name_field = None
        self.brand_description = None
        
        # 各種列表和表格的引用（與原版一致）
        self.intention_list = None
        self.rhythm_list = None
        self.drives_list = None
        self.emotion_function_list = None
        self.speak_as_list = None
        self.audience_list = None
        self.categories_table = None
        self.styles_table = None
        self.accounts_list = None
        self.allows_list = None
        self.redlines_list = None
        self.examples_list = None
        self.topics_pool_list = None
        
        # 數據模型（與原版一致）- 確保初始化為列表格式
        # 移除額外的數據模型，改為直接使用UI列表
        # examples_data仍需要保留，因為examples有複雜的數據結構
        self.examples_data = []
        
        # 品牌ID和名稱的對應關係（與原版一致）
        self.brand_id_to_name = {}
        
        # 設置全局QMessageBox樣式
        self.setup_global_dialog_styles()
        
        self.setup_ui()
    
    def setup_global_dialog_styles(self):
        """設置全局對話框樣式"""
        # 為整個應用程序設置QMessageBox樣式
        global_style = """
            QMessageBox {
                background-color: #FFFFFF;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
            QMessageBox QLabel {
                color: #2C3E50;
                font-size: 14px;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', Arial, sans-serif;
            }
            QMessageBox QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                padding: 8px 20px;
                min-width: 80px;
                min-height: 32px;
            }
            QMessageBox QPushButton:hover {
                background-color: #4BAEA0;
            }
            QMessageBox QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """
        
        # 應用到當前widget
        self.setStyleSheet(self.styleSheet() + global_style)
    
    def setup_ui(self):
        """設置UI界面（簡約風格重新設計）"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 設置主容器樣式
        self.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
        """)
        
        # 頂部操作區（簡約卡片設計）
        top_card = QWidget()
        top_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        top_layout = QHBoxLayout(top_card)
        top_layout.setContentsMargins(20, 16, 20, 16)
        top_layout.setSpacing(16)
        
        # 品牌選擇器
        brand_label = QLabel("品牌:")
        brand_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #2C3E50;
                background-color: transparent;
                border: none;
            }
        """)
        
        self.brand_selector = QComboBox()
        self.brand_selector.addItem("選擇品牌...")
        self.brand_selector.setStyleSheet("""
            QComboBox {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
                min-width: 200px;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
                background: transparent;
            }
            QComboBox::down-arrow {
                image: none;
                border-style: solid;
                border-width: 4px 4px 0px 4px;
                border-color: #7F8C8D transparent transparent transparent;
                margin-right: 8px;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                background-color: #FFFFFF;
                selection-background-color: #E3F2FD;
                selection-color: #1976D2;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 12px;
                border: none;
                min-height: 20px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #F5F5F5;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #E3F2FD;
                color: #1976D2;
            }
            QComboBox QAbstractItemView QScrollBar:vertical {
                background-color: transparent;
                width: 0px;
                border: none;
            }
        """)
        
        # 動態載入品牌列表
        self.load_brand_selector()
        
        # 品牌選擇器變更時觸發載入品牌詳細資訊
        self.brand_selector.currentIndexChanged.connect(self.update_brand_details)
        
        # 操作按鈕
        refresh_brands_btn = QPushButton("刷新")
        refresh_brands_btn.setFixedHeight(36)
        refresh_brands_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                padding: 0px 16px;
            }
            QPushButton:hover {
                background-color: #F8F9FA;
                border-color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
            }
        """)
        refresh_brands_btn.clicked.connect(lambda: self.load_brand_selector())
        
        create_brand_btn = QPushButton("新增品牌")
        create_brand_btn.setFixedHeight(36)
        create_brand_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 600;
                padding: 0px 20px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        create_brand_btn.clicked.connect(self.create_new_brand)
        
        top_layout.addWidget(brand_label)
        top_layout.addWidget(self.brand_selector)
        top_layout.addWidget(refresh_brands_btn)
        top_layout.addStretch()
        top_layout.addWidget(create_brand_btn)
        
        # 品牌詳情區 - 使用TabWidget組織不同類別的資訊
        self.brand_details = QTabWidget()
        self.brand_details.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #E8E8E8;
                border-radius: 8px;
                background-color: #FFFFFF;
                margin-top: -1px;
            }
            QTabWidget::tab-bar {
                alignment: left;
            }
            QTabBar::tab {
                background-color: #F8F9FA;
                color: #7F8C8D;
                border: 1px solid #E8E8E8;
                padding: 10px 16px;
                margin-right: 1px;
                font-size: 13px;
                font-weight: 500;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border-bottom: none;
                min-width: 60px;
            }
            QTabBar::tab:selected {
                background-color: #FFFFFF;
                color: #2C3E50;
                border-bottom: 2px solid #1E6E5F;
                font-weight: 600;
                margin-bottom: -2px;
            }
            QTabBar::tab:hover:!selected {
                background-color: #F1F3F4;
                color: #5F6368;
            }
        """)
        
        # 創建各個標籤頁
        self.create_basic_tab()
        self.create_essence_tab()
        self.create_rhythm_tab()
        self.create_values_tab()
        self.create_emotion_tab()
        self.create_perspective_tab()
        self.create_audience_tab()
        self.create_categories_tab()
        self.create_accounts_tab()
        self.create_topics_pool_tab()
        self.create_allows_tab()
        self.create_redlines_tab()
        self.create_styles_tab()
        self.create_examples_tab()
        
        # 底部操作按鈕（簡約卡片設計）
        bottom_card = QWidget()
        bottom_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        btn_layout = QHBoxLayout(bottom_card)
        btn_layout.setContentsMargins(20, 16, 20, 16)
        btn_layout.setSpacing(12)
        
        export_btn = QPushButton("匯出配置")
        export_btn.setFixedHeight(40)
        export_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                padding: 0px 24px;
            }
            QPushButton:hover {
                background-color: #F8F9FA;
                border-color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
            }
        """)
        export_btn.clicked.connect(self.export_brand_config)
        
        save_btn = QPushButton("保存設定")
        save_btn.setFixedHeight(40)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 600;
                padding: 0px 30px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        save_btn.clicked.connect(self.save_brand_config)
        
        btn_layout.addWidget(export_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(save_btn)
        
        # 添加所有區域到主佈局
        layout.addWidget(top_card)
        layout.addWidget(self.brand_details, 1)
        layout.addWidget(bottom_card)
    
    def create_basic_tab(self):
        """創建基本資訊標籤頁（簡約風格重新設計）"""
        self.basic_tab = QWidget()
        self.basic_tab.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border: none;
            }
        """)
        basic_layout = QVBoxLayout(self.basic_tab)
        basic_layout.setContentsMargins(24, 24, 24, 24)
        basic_layout.setSpacing(20)
        
        # ID和名稱區域
        id_name_section = QWidget()
        id_name_section.setStyleSheet("""
            QWidget {
                background-color: #F8F9FA;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        id_name_layout = QFormLayout(id_name_section)
        id_name_layout.setContentsMargins(20, 20, 20, 20)
        id_name_layout.setVerticalSpacing(16)
        id_name_layout.setLabelAlignment(Qt.AlignRight)
        
        # 創建樣式化的輸入欄位
        input_style = """
            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QLineEdit::placeholder {
                color: #BDC3C7;
            }
        """
        
        # 只讀欄位樣式
        readonly_input_style = """
            QLineEdit {
                border: 1px solid #E8E8E8;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #F8F9FA;
                color: #7F8C8D;
            }
            QLineEdit::placeholder {
                color: #BDC3C7;
            }
        """
        
        label_style = """
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #2C3E50;
                background-color: transparent;
                border: none;
            }
        """
        
        self.brand_id_field = QLineEdit()
        self.brand_id_field.setStyleSheet(readonly_input_style)
        self.brand_id_field.setPlaceholderText("從品牌選擇器選擇品牌後自動填入")
        self.brand_id_field.setReadOnly(True)  # 設為只讀
        
        self.brand_name_field = QLineEdit()
        self.brand_name_field.setStyleSheet(readonly_input_style)
        self.brand_name_field.setPlaceholderText("從品牌配置自動載入")
        self.brand_name_field.setReadOnly(True)  # 設為只讀
        
        id_label = QLabel("品牌 ID:")
        id_label.setStyleSheet(label_style)
        name_label = QLabel("品牌名稱:")
        name_label.setStyleSheet(label_style)
        
        id_name_layout.addRow(id_label, self.brand_id_field)
        id_name_layout.addRow(name_label, self.brand_name_field)
        
        # 描述區域
        desc_section = QWidget()
        desc_section.setStyleSheet("""
            QWidget {
                background-color: #F8F9FA;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        desc_layout = QVBoxLayout(desc_section)
        desc_layout.setContentsMargins(20, 20, 20, 20)
        desc_layout.setSpacing(12)
        
        desc_title = QLabel("品牌描述")
        desc_title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 600;
                color: #2C3E50;
                background-color: transparent;
                border: none;
                margin-bottom: 8px;
            }
        """)
        
        self.brand_description = QTextEdit()
        self.brand_description.setMinimumHeight(180)
        self.brand_description.setStyleSheet("""
            QTextEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', Arial, sans-serif;
                line-height: 1.5;
            }
            QTextEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                border: none;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(0, 0, 0, 0.2);
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(0, 0, 0, 0.3);
            }
        """)
        self.brand_description.setPlaceholderText("輸入品牌描述、定位、特色等詳細信息...")
        
        desc_layout.addWidget(desc_title)
        desc_layout.addWidget(self.brand_description)
        
        # 添加到主佈局
        basic_layout.addWidget(id_name_section)
        basic_layout.addWidget(desc_section, 1)
        basic_layout.addStretch()
        
        self.brand_details.addTab(self.basic_tab, "基本資訊")
    
    def create_essence_tab(self):
        """創建寫作意圖標籤頁（從語言本質拆分）"""
        self.essence_tab = QWidget()
        styles = self.get_common_styles()
        self.essence_tab.setStyleSheet(styles['tab_content'])
        essence_layout = QVBoxLayout(self.essence_tab)
        essence_layout.setContentsMargins(24, 24, 24, 24)
        essence_layout.setSpacing(20)
        
        # 意圖區塊（佔據整個標籤頁）
        intention_section = QWidget()
        intention_section.setStyleSheet(styles['section'])
        intention_layout = QVBoxLayout(intention_section)
        intention_layout.setContentsMargins(20, 20, 20, 20)
        intention_layout.setSpacing(12)
        
        intention_title = QLabel("品牌寫作意圖")
        intention_title.setStyleSheet(styles['title'])
        
        intention_subtitle = QLabel("品牌內容創作的核心目的與意圖，用於指導所有內容的創作方向")
        intention_subtitle.setStyleSheet(styles['subtitle'])
        
        self.intention_list = QListWidget()
        self.intention_list.setStyleSheet(styles['list'])
        self.intention_list.setMinimumHeight(300)
        
        intention_btns = QHBoxLayout()
        intention_btns.setSpacing(8)
        add_intention_btn = QPushButton("新增意圖")
        add_intention_btn.setStyleSheet(styles['button'])
        add_intention_btn.clicked.connect(lambda: self.add_list_item(self.intention_list))
        
        remove_intention_btn = QPushButton("移除選中")
        remove_intention_btn.setStyleSheet(styles['secondary_button'])
        remove_intention_btn.clicked.connect(lambda: self.remove_selected_item(self.intention_list))
        
        intention_btns.addWidget(add_intention_btn)
        intention_btns.addWidget(remove_intention_btn)
        intention_btns.addStretch()
        
        intention_layout.addWidget(intention_title)
        intention_layout.addWidget(intention_subtitle)
        intention_layout.addWidget(self.intention_list, 1)
        intention_layout.addLayout(intention_btns)
        
        essence_layout.addWidget(intention_section, 1)
        
        self.brand_details.addTab(self.essence_tab, "寫作意圖")
    
    def create_rhythm_tab(self):
        """創建節奏偏好標籤頁（從語言本質拆分）"""
        self.rhythm_tab = QWidget()
        styles = self.get_common_styles()
        self.rhythm_tab.setStyleSheet(styles['tab_content'])
        rhythm_tab_layout = QVBoxLayout(self.rhythm_tab)
        rhythm_tab_layout.setContentsMargins(24, 24, 24, 24)
        rhythm_tab_layout.setSpacing(20)
        
        # 節奏偏好區塊（佔據整個標籤頁）
        rhythm_section = QWidget()
        rhythm_section.setStyleSheet(styles['section'])
        rhythm_layout = QVBoxLayout(rhythm_section)
        rhythm_layout.setContentsMargins(20, 20, 20, 20)
        rhythm_layout.setSpacing(12)
        
        rhythm_title = QLabel("節奏偏好")
        rhythm_title.setStyleSheet(styles['title'])
        
        rhythm_subtitle = QLabel("品牌語言的節奏、斷句與流動感特點，影響文字的韻律和閱讀體驗")
        rhythm_subtitle.setStyleSheet(styles['subtitle'])
        
        self.rhythm_list = QListWidget()
        self.rhythm_list.setStyleSheet(styles['list'])
        self.rhythm_list.setMinimumHeight(300)
        
        rhythm_btns = QHBoxLayout()
        rhythm_btns.setSpacing(8)
        add_rhythm_btn = QPushButton("新增節奏特點")
        add_rhythm_btn.setStyleSheet(styles['button'])
        add_rhythm_btn.clicked.connect(lambda: self.add_list_item(self.rhythm_list))
        
        remove_rhythm_btn = QPushButton("移除選中")
        remove_rhythm_btn.setStyleSheet(styles['secondary_button'])
        remove_rhythm_btn.clicked.connect(lambda: self.remove_selected_item(self.rhythm_list))
        
        rhythm_btns.addWidget(add_rhythm_btn)
        rhythm_btns.addWidget(remove_rhythm_btn)
        rhythm_btns.addStretch()
        
        rhythm_layout.addWidget(rhythm_title)
        rhythm_layout.addWidget(rhythm_subtitle)
        rhythm_layout.addWidget(self.rhythm_list, 1)
        rhythm_layout.addLayout(rhythm_btns)
        
        rhythm_tab_layout.addWidget(rhythm_section, 1)
        
        self.brand_details.addTab(self.rhythm_tab, "節奏偏好")
    
    def create_values_tab(self):
        """創建核心動機標籤頁（從核心價值拆分）"""
        self.values_tab = QWidget()
        styles = self.get_common_styles()
        self.values_tab.setStyleSheet(styles['tab_content'])
        values_layout = QVBoxLayout(self.values_tab)
        values_layout.setContentsMargins(24, 24, 24, 24)
        values_layout.setSpacing(20)
        
        # 核心動機區塊（佔據整個標籤頁）
        drives_section = QWidget()
        drives_section.setStyleSheet(styles['section'])
        drives_layout = QVBoxLayout(drives_section)
        drives_layout.setContentsMargins(20, 20, 20, 20)
        drives_layout.setSpacing(12)
        
        drives_title = QLabel("品牌核心動機")
        drives_title.setStyleSheet(styles['title'])
        
        drives_subtitle = QLabel("品牌內容創作的深層動機與價值驅動，是品牌表達的根本動力")
        drives_subtitle.setStyleSheet(styles['subtitle'])
        
        self.drives_list = QListWidget()
        self.drives_list.setStyleSheet(styles['list'])
        self.drives_list.setMinimumHeight(300)
        
        drives_btns = QHBoxLayout()
        drives_btns.setSpacing(8)
        add_drive_btn = QPushButton("新增動機")
        add_drive_btn.setStyleSheet(styles['button'])
        add_drive_btn.clicked.connect(lambda: self.add_list_item(self.drives_list))
        
        remove_drive_btn = QPushButton("移除選中")
        remove_drive_btn.setStyleSheet(styles['secondary_button'])
        remove_drive_btn.clicked.connect(lambda: self.remove_selected_item(self.drives_list))
        
        drives_btns.addWidget(add_drive_btn)
        drives_btns.addWidget(remove_drive_btn)
        drives_btns.addStretch()
        
        drives_layout.addWidget(drives_title)
        drives_layout.addWidget(drives_subtitle)
        drives_layout.addWidget(self.drives_list, 1)
        drives_layout.addLayout(drives_btns)
        
        values_layout.addWidget(drives_section, 1)
        
        self.brand_details.addTab(self.values_tab, "核心動機")
    
    def create_emotion_tab(self):
        """創建情緒價值標籤頁（從核心價值拆分）"""
        self.emotion_tab = QWidget()
        styles = self.get_common_styles()
        self.emotion_tab.setStyleSheet(styles['tab_content'])
        emotion_tab_layout = QVBoxLayout(self.emotion_tab)
        emotion_tab_layout.setContentsMargins(24, 24, 24, 24)
        emotion_tab_layout.setSpacing(20)
        
        # 情緒價值區塊（佔據整個標籤頁）
        emotion_section = QWidget()
        emotion_section.setStyleSheet(styles['section'])
        emotion_layout = QVBoxLayout(emotion_section)
        emotion_layout.setContentsMargins(20, 20, 20, 20)
        emotion_layout.setSpacing(12)
        
        emotion_title = QLabel("情緒價值")
        emotion_title.setStyleSheet(styles['title'])
        
        emotion_subtitle = QLabel("給讀者的情緒功能與感受，描述品牌內容如何影響和支持讀者的情感狀態")
        emotion_subtitle.setStyleSheet(styles['subtitle'])
        
        self.emotion_function_list = QListWidget()
        self.emotion_function_list.setStyleSheet(styles['list'])
        self.emotion_function_list.setMinimumHeight(300)
        
        emotion_function_btns = QHBoxLayout()
        emotion_function_btns.setSpacing(8)
        add_emotion_btn = QPushButton("新增情緒功能")
        add_emotion_btn.setStyleSheet(styles['button'])
        add_emotion_btn.clicked.connect(self.add_emotion_function_item)
        
        remove_emotion_btn = QPushButton("移除選中")
        remove_emotion_btn.setStyleSheet(styles['secondary_button'])
        remove_emotion_btn.clicked.connect(lambda: self.remove_selected_item(self.emotion_function_list))
        
        emotion_function_btns.addWidget(add_emotion_btn)
        emotion_function_btns.addWidget(remove_emotion_btn)
        emotion_function_btns.addStretch()
        
        emotion_layout.addWidget(emotion_title)
        emotion_layout.addWidget(emotion_subtitle)
        emotion_layout.addWidget(self.emotion_function_list, 1)
        emotion_layout.addLayout(emotion_function_btns)
        
        # 創建情緒功能層次顯示區域
        self.emotion_function_data = []
        
        emotion_tab_layout.addWidget(emotion_section, 1)
        
        self.brand_details.addTab(self.emotion_tab, "情緒價值")
    
    def create_perspective_tab(self):
        """創建語言視角標籤頁（簡約風格重新設計）"""
        self.perspective_tab = QWidget()
        styles = self.get_common_styles()
        self.perspective_tab.setStyleSheet(styles['tab_content'])
        perspective_layout = QVBoxLayout(self.perspective_tab)
        perspective_layout.setContentsMargins(24, 24, 24, 24)
        perspective_layout.setSpacing(20)
        
        # 語言視角區塊（佔據整個標籤頁）
        speak_as_section = QWidget()
        speak_as_section.setStyleSheet(styles['section'])
        speak_as_layout = QVBoxLayout(speak_as_section)
        speak_as_layout.setContentsMargins(20, 20, 20, 20)
        speak_as_layout.setSpacing(12)
        
        speak_as_title = QLabel("語言視角")
        speak_as_title.setStyleSheet(styles['title'])
        
        speak_as_subtitle = QLabel("品牌語言可採用的視角與身份，定義內容的敘述角度和語調")
        speak_as_subtitle.setStyleSheet(styles['subtitle'])
        
        self.speak_as_list = QListWidget()
        self.speak_as_list.setStyleSheet(styles['list'])
        self.speak_as_list.setMinimumHeight(300)
        
        # 創建語言視角數據
        self.speak_as_data = []
        
        speak_as_btns = QHBoxLayout()
        speak_as_btns.setSpacing(8)
        add_speak_as_btn = QPushButton("新增視角")
        add_speak_as_btn.setStyleSheet(styles['button'])
        add_speak_as_btn.clicked.connect(self.add_speak_as_item)
        
        remove_speak_as_btn = QPushButton("移除選中")
        remove_speak_as_btn.setStyleSheet(styles['secondary_button'])
        remove_speak_as_btn.clicked.connect(lambda: self.remove_selected_item(self.speak_as_list))
        
        speak_as_btns.addWidget(add_speak_as_btn)
        speak_as_btns.addWidget(remove_speak_as_btn)
        speak_as_btns.addStretch()
        
        speak_as_layout.addWidget(speak_as_title)
        speak_as_layout.addWidget(speak_as_subtitle)
        speak_as_layout.addWidget(self.speak_as_list, 1)
        speak_as_layout.addLayout(speak_as_btns)
        
        perspective_layout.addWidget(speak_as_section, 1)
        
        self.brand_details.addTab(self.perspective_tab, "語言視角")
    
    def create_audience_tab(self):
        """創建目標受眾標籤頁（從受眾與類別拆分）"""
        self.audience_tab = QWidget()
        styles = self.get_common_styles()
        self.audience_tab.setStyleSheet(styles['tab_content'])
        audience_layout = QVBoxLayout(self.audience_tab)
        audience_layout.setContentsMargins(24, 24, 24, 24)
        audience_layout.setSpacing(20)
        
        # 受眾區塊（佔據整個標籤頁）
        audience_section = QWidget()
        audience_section.setStyleSheet(styles['section'])
        audience_inner_layout = QVBoxLayout(audience_section)
        audience_inner_layout.setContentsMargins(20, 20, 20, 20)
        audience_inner_layout.setSpacing(12)
        
        audience_title = QLabel("目標受眾與需求情境")
        audience_title.setStyleSheet(styles['title'])
        
        audience_subtitle = QLabel("什麼情況下，受眾最需要這種品牌語言，定義具體的使用場景和情境")
        audience_subtitle.setStyleSheet(styles['subtitle'])
        
        self.audience_list = QListWidget()
        self.audience_list.setStyleSheet(styles['list'])
        self.audience_list.setMinimumHeight(300)
        
        audience_btns = QHBoxLayout()
        audience_btns.setSpacing(8)
        add_audience_btn = QPushButton("新增需求情境")
        add_audience_btn.setStyleSheet(styles['button'])
        add_audience_btn.clicked.connect(lambda: self.add_list_item(self.audience_list))
        
        remove_audience_btn = QPushButton("移除選中")
        remove_audience_btn.setStyleSheet(styles['secondary_button'])
        remove_audience_btn.clicked.connect(lambda: self.remove_selected_item(self.audience_list))
        
        audience_btns.addWidget(add_audience_btn)
        audience_btns.addWidget(remove_audience_btn)
        audience_btns.addStretch()
        
        audience_inner_layout.addWidget(audience_title)
        audience_inner_layout.addWidget(audience_subtitle)
        audience_inner_layout.addWidget(self.audience_list, 1)
        audience_inner_layout.addLayout(audience_btns)
        
        audience_layout.addWidget(audience_section, 1)
        
        self.brand_details.addTab(self.audience_tab, "目標受眾")
    
    def create_categories_tab(self):
        """創建內容類別標籤頁（從受眾與類別拆分）"""
        self.categories_tab = QWidget()
        styles = self.get_common_styles()
        self.categories_tab.setStyleSheet(styles['tab_content'])
        categories_main_layout = QVBoxLayout(self.categories_tab)
        categories_main_layout.setContentsMargins(24, 24, 24, 24)
        categories_main_layout.setSpacing(20)
        
        # 類別區塊（佔據整個標籤頁）
        categories_section = QWidget()
        categories_section.setStyleSheet(styles['section'])
        categories_layout = QVBoxLayout(categories_section)
        categories_layout.setContentsMargins(20, 20, 20, 20)
        categories_layout.setSpacing(12)
        
        categories_title = QLabel("內容類別")
        categories_title.setStyleSheet(styles['title'])
        
        categories_subtitle = QLabel("定義品牌可以創作的內容類型和對應的子分類")
        categories_subtitle.setStyleSheet(styles['subtitle'])
        
        self.categories_table = QTableWidget(0, 2)
        self.categories_table.setHorizontalHeaderLabels(["類別名稱", "子分類"])
        self.categories_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.categories_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.categories_table.setColumnWidth(0, 200)  # 設置類別名稱列的固定寬度
        self.categories_table.verticalHeader().setDefaultSectionSize(40)  # 設置行高為40像素
        self.categories_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                background-color: #FFFFFF;
                color: #2C3E50;
                font-size: 14px;
                gridline-color: #F0F0F0;
                selection-background-color: #E3F2FD;
                selection-color: #1976D2;
            }
            QTableWidget::item {
                padding: 8px 12px;
                border: none;
                border-bottom: 1px solid #F0F0F0;
            }
            QTableWidget::item:hover {
                background-color: #F5F5F5;
            }
            QTableWidget::item:selected {
                background-color: #E3F2FD;
                color: #1976D2;
            }
            QHeaderView::section {
                background-color: #F8F9FA;
                color: #5F6368;
                font-weight: 600;
                font-size: 13px;
                padding: 12px;
                border: none;
                border-bottom: 2px solid #E8E8E8;
                border-right: 1px solid #E8E8E8;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
                border-right: none;
            }
        """)
        self.categories_table.setMinimumHeight(300)
        
        categories_btns = QHBoxLayout()
        categories_btns.setSpacing(8)
        add_category_btn = QPushButton("新增類別")
        add_category_btn.setStyleSheet(styles['button'])
        add_category_btn.clicked.connect(self.add_category)
        
        remove_category_btn = QPushButton("移除選中")
        remove_category_btn.setStyleSheet(styles['secondary_button'])
        remove_category_btn.clicked.connect(self.remove_category)
        
        categories_btns.addWidget(add_category_btn)
        categories_btns.addWidget(remove_category_btn)
        categories_btns.addStretch()
        
        categories_layout.addWidget(categories_title)
        categories_layout.addWidget(categories_subtitle)
        categories_layout.addWidget(self.categories_table, 1)
        categories_layout.addLayout(categories_btns)
        
        categories_main_layout.addWidget(categories_section, 1)
        
        self.brand_details.addTab(self.categories_tab, "內容類別")
    
    def create_accounts_tab(self):
        """創建參考帳號標籤頁（簡約風格重新設計）"""
        self.accounts_tab = QWidget()
        styles = self.get_common_styles()
        self.accounts_tab.setStyleSheet(styles['tab_content'])
        accounts_layout = QVBoxLayout(self.accounts_tab)
        accounts_layout.setContentsMargins(24, 24, 24, 24)
        accounts_layout.setSpacing(20)
        
        # 參考帳號區塊（佔據整個標籤頁）
        accounts_section = QWidget()
        accounts_section.setStyleSheet(styles['section'])
        accounts_inner_layout = QVBoxLayout(accounts_section)
        accounts_inner_layout.setContentsMargins(20, 20, 20, 20)
        accounts_inner_layout.setSpacing(12)
        
        accounts_title = QLabel("參考帳號")
        accounts_title.setStyleSheet(styles['title'])
        
        accounts_subtitle = QLabel("值得學習的優質帳號，用於風格分析和內容靈感參考")
        accounts_subtitle.setStyleSheet(styles['subtitle'])
        
        self.accounts_list = QListWidget()
        self.accounts_list.setStyleSheet(styles['list'])
        self.accounts_list.setMinimumHeight(300)
        
        accounts_btns = QHBoxLayout()
        accounts_btns.setSpacing(8)
        add_account_btn = QPushButton("新增帳號")
        add_account_btn.setStyleSheet(styles['button'])
        add_account_btn.clicked.connect(lambda: self.add_list_item(self.accounts_list, "@"))
        
        remove_account_btn = QPushButton("移除選中")
        remove_account_btn.setStyleSheet(styles['secondary_button'])
        remove_account_btn.clicked.connect(lambda: self.remove_selected_item(self.accounts_list))
        
        import_accounts_btn = QPushButton("匯入帳號")
        import_accounts_btn.setStyleSheet(styles['button'])
        import_accounts_btn.clicked.connect(self.import_accounts)
        
        accounts_btns.addWidget(add_account_btn)
        accounts_btns.addWidget(remove_account_btn)
        accounts_btns.addWidget(import_accounts_btn)
        accounts_btns.addStretch()
        
        accounts_inner_layout.addWidget(accounts_title)
        accounts_inner_layout.addWidget(accounts_subtitle)
        accounts_inner_layout.addWidget(self.accounts_list, 1)
        accounts_inner_layout.addLayout(accounts_btns)
        
        accounts_layout.addWidget(accounts_section, 1)
        
        self.brand_details.addTab(self.accounts_tab, "參考帳號")
    
    def create_topics_pool_tab(self):
        """創建主題庫標籤頁（簡約風格重新設計）"""
        self.topics_pool_tab = QWidget()
        styles = self.get_common_styles()
        self.topics_pool_tab.setStyleSheet(styles['tab_content'])
        topics_pool_layout = QVBoxLayout(self.topics_pool_tab)
        topics_pool_layout.setContentsMargins(24, 24, 24, 24)
        topics_pool_layout.setSpacing(20)
        
        # 主題庫區塊（佔據整個標籤頁）
        topics_pool_section = QWidget()
        topics_pool_section.setStyleSheet(styles['section'])
        topics_pool_inner_layout = QVBoxLayout(topics_pool_section)
        topics_pool_inner_layout.setContentsMargins(20, 20, 20, 20)
        topics_pool_inner_layout.setSpacing(12)
        
        topics_pool_title = QLabel("主題庫")
        topics_pool_title.setStyleSheet(styles['title'])
        
        topics_pool_subtitle = QLabel("品牌可使用的主題庫，收集適合的內容方向和話題範圍")
        topics_pool_subtitle.setStyleSheet(styles['subtitle'])
        
        self.topics_pool_list = QListWidget()
        self.topics_pool_list.setStyleSheet(styles['list'])
        self.topics_pool_list.setMinimumHeight(300)
        
        topics_pool_btns = QHBoxLayout()
        topics_pool_btns.setSpacing(8)
        add_topic_btn = QPushButton("新增主題")
        add_topic_btn.setStyleSheet(styles['button'])
        add_topic_btn.clicked.connect(lambda: self.add_list_item(self.topics_pool_list))
        
        remove_topic_btn = QPushButton("移除選中")
        remove_topic_btn.setStyleSheet(styles['secondary_button'])
        remove_topic_btn.clicked.connect(lambda: self.remove_selected_item(self.topics_pool_list))
        
        import_topics_btn = QPushButton("匯入主題")
        import_topics_btn.setStyleSheet(styles['button'])
        import_topics_btn.clicked.connect(lambda: self.import_topics_for_brand(self.brand_id_field.text() if self.brand_id_field else ""))
        
        topics_pool_btns.addWidget(add_topic_btn)
        topics_pool_btns.addWidget(remove_topic_btn)
        topics_pool_btns.addWidget(import_topics_btn)
        topics_pool_btns.addStretch()
        
        topics_pool_inner_layout.addWidget(topics_pool_title)
        topics_pool_inner_layout.addWidget(topics_pool_subtitle)
        topics_pool_inner_layout.addWidget(self.topics_pool_list, 1)
        topics_pool_inner_layout.addLayout(topics_pool_btns)
        
        topics_pool_layout.addWidget(topics_pool_section, 1)
        
        self.brand_details.addTab(self.topics_pool_tab, "主題庫")
    
    def create_allows_tab(self):
        """創建允許變化標籤頁（簡約風格重新設計）"""
        self.allows_tab = QWidget()
        styles = self.get_common_styles()
        self.allows_tab.setStyleSheet(styles['tab_content'])
        allows_layout = QVBoxLayout(self.allows_tab)
        allows_layout.setContentsMargins(24, 24, 24, 24)
        allows_layout.setSpacing(20)
        
        # 允許變化區塊（佔據整個標籤頁）
        allows_section = QWidget()
        allows_section.setStyleSheet(styles['section'])
        allows_inner_layout = QVBoxLayout(allows_section)
        allows_inner_layout.setContentsMargins(20, 20, 20, 20)
        allows_inner_layout.setSpacing(12)
        
        allows_title = QLabel("允許的變化")
        allows_title.setStyleSheet(styles['title'])
        
        allows_subtitle = QLabel("品牌內容允許的彈性與變化範圍，定義可接受的風格調整空間")
        allows_subtitle.setStyleSheet(styles['subtitle'])
        
        self.allows_list = QListWidget()
        self.allows_list.setStyleSheet(styles['list'])
        self.allows_list.setMinimumHeight(300)
        
        allows_btns = QHBoxLayout()
        allows_btns.setSpacing(8)
        add_allows_btn = QPushButton("新增允許項")
        add_allows_btn.setStyleSheet(styles['button'])
        add_allows_btn.clicked.connect(lambda: self.add_list_item(self.allows_list))
        
        remove_allows_btn = QPushButton("移除選中")
        remove_allows_btn.setStyleSheet(styles['secondary_button'])
        remove_allows_btn.clicked.connect(lambda: self.remove_selected_item(self.allows_list))
        
        allows_btns.addWidget(add_allows_btn)
        allows_btns.addWidget(remove_allows_btn)
        allows_btns.addStretch()
        
        allows_inner_layout.addWidget(allows_title)
        allows_inner_layout.addWidget(allows_subtitle)
        allows_inner_layout.addWidget(self.allows_list, 1)
        allows_inner_layout.addLayout(allows_btns)
        
        allows_layout.addWidget(allows_section, 1)
        
        self.brand_details.addTab(self.allows_tab, "允許變化")
    
    def create_redlines_tab(self):
        """創建絕對禁忌標籤頁（簡約風格重新設計）"""
        self.redlines_tab = QWidget()
        styles = self.get_common_styles()
        self.redlines_tab.setStyleSheet(styles['tab_content'])
        redlines_layout = QVBoxLayout(self.redlines_tab)
        redlines_layout.setContentsMargins(24, 24, 24, 24)
        redlines_layout.setSpacing(20)
        
        # 絕對禁忌區塊（佔據整個標籤頁）
        redlines_section = QWidget()
        redlines_section.setStyleSheet(styles['section'])
        redlines_inner_layout = QVBoxLayout(redlines_section)
        redlines_inner_layout.setContentsMargins(20, 20, 20, 20)
        redlines_inner_layout.setSpacing(12)
        
        redlines_title = QLabel("絕對禁忌")
        redlines_title.setStyleSheet(styles['title'])
        
        redlines_subtitle = QLabel("品牌內容絕對不能出現的元素與特徵，明確定義不可觸碰的底線")
        redlines_subtitle.setStyleSheet(styles['subtitle'])
        
        self.redlines_list = QListWidget()
        self.redlines_list.setStyleSheet(styles['list'])
        self.redlines_list.setMinimumHeight(300)
        
        redlines_btns = QHBoxLayout()
        redlines_btns.setSpacing(8)
        add_redline_btn = QPushButton("新增禁忌")
        add_redline_btn.setStyleSheet(styles['button'])
        add_redline_btn.clicked.connect(lambda: self.add_list_item(self.redlines_list))
        
        remove_redline_btn = QPushButton("移除選中")
        remove_redline_btn.setStyleSheet(styles['secondary_button'])
        remove_redline_btn.clicked.connect(lambda: self.remove_selected_item(self.redlines_list))
        
        redlines_btns.addWidget(add_redline_btn)
        redlines_btns.addWidget(remove_redline_btn)
        redlines_btns.addStretch()
        
        redlines_inner_layout.addWidget(redlines_title)
        redlines_inner_layout.addWidget(redlines_subtitle)
        redlines_inner_layout.addWidget(self.redlines_list, 1)
        redlines_inner_layout.addLayout(redlines_btns)
        
        redlines_layout.addWidget(redlines_section, 1)
        
        self.brand_details.addTab(self.redlines_tab, "絕對禁忌")
    
    def create_styles_tab(self):
        """創建寫作風格標籤頁（簡約風格重新設計）"""
        self.styles_tab = QWidget()
        styles = self.get_common_styles()
        self.styles_tab.setStyleSheet(styles['tab_content'])
        styles_layout = QVBoxLayout(self.styles_tab)
        styles_layout.setContentsMargins(24, 24, 24, 24)
        styles_layout.setSpacing(20)
        
        # 寫作風格區塊（佔據整個標籤頁）
        styles_section = QWidget()
        styles_section.setStyleSheet(styles['section'])
        styles_inner_layout = QVBoxLayout(styles_section)
        styles_inner_layout.setContentsMargins(20, 20, 20, 20)
        styles_inner_layout.setSpacing(12)
        
        styles_title = QLabel("寫作風格")
        styles_title.setStyleSheet(styles['title'])
        
        styles_subtitle = QLabel("定義的寫作風格庫，包含風格ID、名稱和詳細描述")
        styles_subtitle.setStyleSheet(styles['subtitle'])
        
        self.styles_table = QTableWidget(0, 3)
        self.styles_table.setHorizontalHeaderLabels(["風格ID", "名稱", "描述"])
        self.styles_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.styles_table.verticalHeader().setDefaultSectionSize(40)  # 設置行高為40像素
        self.styles_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                background-color: #FFFFFF;
                color: #2C3E50;
                font-size: 14px;
                gridline-color: #F0F0F0;
                selection-background-color: #E3F2FD;
                selection-color: #1976D2;
            }
            QTableWidget::item {
                padding: 8px 12px;
                border: none;
                border-bottom: 1px solid #F0F0F0;
            }
            QTableWidget::item:hover {
                background-color: #F5F5F5;
            }
            QTableWidget::item:selected {
                background-color: #E3F2FD;
                color: #1976D2;
            }
            QHeaderView::section {
                background-color: #F8F9FA;
                color: #5F6368;
                font-weight: 600;
                font-size: 13px;
                padding: 12px;
                border: none;
                border-bottom: 2px solid #E8E8E8;
                border-right: 1px solid #E8E8E8;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
                border-right: none;
            }
        """)
        self.styles_table.setMinimumHeight(300)
        
        styles_btns = QHBoxLayout()
        styles_btns.setSpacing(8)
        add_style_btn = QPushButton("新增風格")
        add_style_btn.setStyleSheet(styles['button'])
        add_style_btn.clicked.connect(self.add_writing_style)
        
        remove_style_btn = QPushButton("移除選中")
        remove_style_btn.setStyleSheet(styles['secondary_button'])
        remove_style_btn.clicked.connect(self.remove_writing_style)
        
        edit_style_btn = QPushButton("編輯詳情")
        edit_style_btn.setStyleSheet(styles['button'])
        edit_style_btn.clicked.connect(self.edit_writing_style)
        
        styles_btns.addWidget(add_style_btn)
        styles_btns.addWidget(remove_style_btn)
        styles_btns.addWidget(edit_style_btn)
        styles_btns.addStretch()
        
        styles_inner_layout.addWidget(styles_title)
        styles_inner_layout.addWidget(styles_subtitle)
        styles_inner_layout.addWidget(self.styles_table, 1)
        styles_inner_layout.addLayout(styles_btns)
        
        styles_layout.addWidget(styles_section, 1)
        
        self.brand_details.addTab(self.styles_tab, "寫作風格")
    
    def create_examples_tab(self):
        """創建範例文本標籤頁（簡約風格重新設計）"""
        self.examples_tab = QWidget()
        styles = self.get_common_styles()
        self.examples_tab.setStyleSheet(styles['tab_content'])
        examples_layout = QVBoxLayout(self.examples_tab)
        examples_layout.setContentsMargins(24, 24, 24, 24)
        examples_layout.setSpacing(20)
        
        # 範例文本區塊（佔據整個標籤頁）
        examples_section = QWidget()
        examples_section.setStyleSheet(styles['section'])
        examples_inner_layout = QVBoxLayout(examples_section)
        examples_inner_layout.setContentsMargins(20, 20, 20, 20)
        examples_inner_layout.setSpacing(12)
        
        examples_title = QLabel("範例文本")
        examples_title.setStyleSheet(styles['title'])
        
        examples_subtitle = QLabel("品牌過去的優質文案範例，作為風格學習和創作靈感的參考")
        examples_subtitle.setStyleSheet(styles['subtitle'])
        
        self.examples_list = QListWidget()
        self.examples_list.setStyleSheet(styles['list'])
        self.examples_list.setMinimumHeight(300)
        
        examples_btns = QHBoxLayout()
        examples_btns.setSpacing(8)
        add_example_btn = QPushButton("新增範例")
        add_example_btn.setStyleSheet(styles['button'])
        add_example_btn.clicked.connect(self.add_example)
        
        remove_example_btn = QPushButton("移除選中")
        remove_example_btn.setStyleSheet(styles['secondary_button'])
        remove_example_btn.clicked.connect(lambda: self.remove_selected_item(self.examples_list))
        
        view_example_btn = QPushButton("查看詳情")
        view_example_btn.setStyleSheet(styles['button'])
        view_example_btn.clicked.connect(self.view_example)
        
        examples_btns.addWidget(add_example_btn)
        examples_btns.addWidget(remove_example_btn)
        examples_btns.addWidget(view_example_btn)
        examples_btns.addStretch()
        
        examples_inner_layout.addWidget(examples_title)
        examples_inner_layout.addWidget(examples_subtitle)
        examples_inner_layout.addWidget(self.examples_list, 1)
        examples_inner_layout.addLayout(examples_btns)
        
        examples_layout.addWidget(examples_section, 1)
        
        self.brand_details.addTab(self.examples_tab, "範例文本")
    
    # 輔助方法
    def load_brand_selector(self):
        """載入品牌選擇器（完全複製原版實現並修復）"""
        try:
            print("載入品牌管理器品牌選擇器...")
            # 保存當前選中的品牌(如果有)
            current_brand = self.brand_selector.currentText()
            if current_brand == "選擇品牌...":
                current_brand = None
            
            # 清空現有選項
            self.brand_selector.clear()
            self.brand_selector.addItem("選擇品牌...")
            
            # 儲存品牌ID和名稱的對應關係
            self.brand_id_to_name = {}
            
            # 獲取品牌列表
            brands = []
            
            # 先嘗試從品牌管理器獲取品牌
            if self.brand_manager and hasattr(self.brand_manager, 'get_all_brands'):
                try:
                    brands_data = self.brand_manager.get_all_brands()
                    print(f"從品牌管理器獲取到原始數據: {brands_data}")
                    
                    # 處理品牌數據格式
                    if brands_data:
                        for brand_data in brands_data:
                            if isinstance(brand_data, tuple) and len(brand_data) >= 2:
                                # 格式: (brand_id, brand_name)
                                brand_id, brand_name = brand_data[0], brand_data[1]
                                brands.append((brand_id, brand_name))
                            elif isinstance(brand_data, dict):
                                # 格式: {'id': brand_id, 'name': brand_name}
                                brand_id = brand_data.get('id', '')
                                brand_name = brand_data.get('name', brand_id)
                                brands.append((brand_id, brand_name))
                            elif isinstance(brand_data, str):
                                # 格式: 只有brand_id
                                brands.append((brand_data, brand_data))
                    
                    print(f"處理後的品牌數據: {brands}")
                except Exception as e:
                    print(f"從品牌管理器獲取品牌失敗: {e}")
                    brands = []
            
            # 如果品牌管理器獲取失敗，從brands目錄讀取品牌資料夾
            if not brands:
                try:
                    brands_dir = "brands"
                    if os.path.exists(brands_dir) and os.path.isdir(brands_dir):
                        for item in os.listdir(brands_dir):
                            item_path = os.path.join(brands_dir, item)
                            # 只加入品牌資料夾（排除templates和__pycache__等系統資料夾）
                            if os.path.isdir(item_path) and item not in ["templates", "__pycache__"]:
                                # 驗證是否存在brand_config.yaml
                                config_file = os.path.join(item_path, "brand_config.yaml")
                                if os.path.exists(config_file):
                                    # 嘗試讀取品牌名稱
                                    try:
                                        with open(config_file, 'r', encoding='utf-8') as f:
                                            config_data = yaml.safe_load(f)
                                            brand_name = config_data.get("name", item)
                                            brands.append((item, brand_name))
                                    except Exception as e:
                                        print(f"讀取配置文件失敗 {config_file}: {e}")
                                        # 如果讀取失敗，直接使用目錄名
                                        brands.append((item, item))
                                else:
                                    brands.append((item, item))
                        print(f"從brands目錄獲取到 {len(brands)} 個品牌")
                except Exception as e:
                    print(f"從brands目錄獲取品牌失敗: {e}")
                    brands = []
            
            # 如果仍然沒有找到品牌，使用默認品牌
            if not brands:
                default_brands = [("forest_house", "靜謐森林屋"), ("atttlab", "注意力研究所")]
                for brand_id, brand_name in default_brands:
                    if os.path.exists(os.path.join("brands", brand_id)):
                        brands.append((brand_id, brand_name))
                if not brands:  # 如果仍然沒有找到，使用硬編碼的品牌
                    brands = default_brands
                print(f"使用默認品牌: {brands}")
            
            # 添加到下拉選單
            for brand_id, brand_name in brands:
                if brand_id:  # 檢查是否為空
                    display_text = f"{brand_name} ({brand_id})"
                    self.brand_selector.addItem(display_text)
                    self.brand_id_to_name[brand_id] = display_text
                    print(f"添加品牌到選擇器: {display_text}")
            
            # 如果有之前選擇的品牌，重新選中它
            if current_brand:
                # 先檢查是否在新的顯示格式中
                for i in range(self.brand_selector.count()):
                    text = self.brand_selector.itemText(i)
                    if current_brand in text:
                        self.brand_selector.setCurrentIndex(i)
                        # 觸發品牌詳情載入
                        self.update_brand_details(i)
                        break
                else:
                    # 如果沒找到，嘗試原始方式
                    index = self.brand_selector.findText(current_brand)
                    if index >= 0:
                        self.brand_selector.setCurrentIndex(index)
            
            if brands:
                print(f"品牌選擇器載入完成，共 {len(brands)} 個品牌")
            else:
                print("未找到任何品牌")
                
        except Exception as e:
            print(f"載入品牌選擇器失敗: {e}")
            import traceback
            traceback.print_exc()
            # 確保至少有一個默認值
            if self.brand_selector.count() <= 1:  # 只有"選擇品牌..."
                self.brand_selector.addItem("靜謐森林屋 (forest_house)")
    
    def update_brand_details(self, index):
        """更新品牌詳細信息（完全複製原版實現）"""
        self.load_brand_details(index)
    
    def load_brand_details(self, index):
        """載入品牌詳細資訊（完全複製原版實現）"""
        if index <= 0:  # "選擇品牌..."選項
            self.clear_brand_fields()
            return
        
        display_text = self.brand_selector.currentText()
        
        # 從顯示文本中提取品牌ID
        brand_id = self.get_brand_id_from_display_text(display_text)
        print(f"正在載入品牌: {brand_id}, 顯示名稱: {display_text}")
        
        try:
            # 首先修復品牌配置文件中的缺失欄位
            self.fix_brand_config_fields(brand_id)
            
            # 載入品牌配置
            config_path = os.path.join("brands", brand_id, "brand_config.yaml")
            if not os.path.exists(config_path):
                print(f"找不到品牌配置檔案: {config_path}")
                # 創建空的配置
                if self.brand_id_field:
                    self.brand_id_field.setText(brand_id)
                if self.brand_name_field:
                    self.brand_name_field.setText(brand_id)
                return
                
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # 確保config_data中有正確的brand_id
            if "id" not in config_data or not config_data["id"]:
                config_data["id"] = brand_id
            elif config_data["id"] != brand_id:
                # 修正config_data中的brand_id以匹配選擇的brand_id
                print(f"修正品牌ID: 從 {config_data['id']} 到 {brand_id}")
                config_data["id"] = brand_id
            
            # 清空所有現有數據，確保不會混合顯示不同品牌的數據
            self.clear_all_lists()
            
            # 顯示品牌基本資訊於品牌詳細資訊區域
            self.populate_brand_details(config_data, brand_id)
            
        except Exception as e:
            print(f"載入品牌詳細資訊時出錯: {e}")
            import traceback
            traceback.print_exc()
    
    def get_brand_id_from_display_text(self, display_text):
        """從顯示文本中提取品牌ID（完全複製原版實現）"""
        # 檢查是否是格式化的名稱+ID
        if " (" in display_text and display_text.endswith(")"):
            # 提取括號中的ID
            return display_text.split(" (")[-1].rstrip(")")
        
        # 如果是舊格式或找不到括號格式，直接返回文本
        return display_text
    
    def clear_brand_fields(self):
        """清空品牌字段"""
        if self.brand_id_field:
            self.brand_id_field.clear()
        if self.brand_name_field:
            self.brand_name_field.clear()
        if self.brand_description:
            self.brand_description.clear()
        # 清空所有列表
        self.clear_all_lists()
    
    def clear_all_lists(self):
        """清空所有列表部件"""
        lists = [
            self.intention_list, self.rhythm_list, self.drives_list,
            self.emotion_function_list, self.speak_as_list, self.audience_list,
            self.accounts_list, self.allows_list, self.redlines_list,
            self.examples_list, self.topics_pool_list
        ]
        
        for list_widget in lists:
            if list_widget:
                list_widget.clear()
        
        # 清空表格
        if self.categories_table:
            self.categories_table.setRowCount(0)
        if self.styles_table:
            self.styles_table.setRowCount(0)
        
        # examples_data仍需要保留，因為examples有複雜的數據結構
        if hasattr(self, 'examples_data'):
            self.examples_data = []
    
    def populate_brand_details(self, config_data, brand_id):
        """填充品牌詳細信息（完全複製原版實現）"""
        try:
            # 如果沒有提供brand_id，從config_data中獲取
            if not brand_id:
                brand_id = config_data.get("id", "")
            
            print(f"開始填充品牌 {brand_id} 的詳細資料...")
            
            # 基本信息
            if self.brand_id_field:
                self.brand_id_field.setText(brand_id)
            if self.brand_name_field:
                self.brand_name_field.setText(config_data.get("name", ""))
            if self.brand_description:
                self.brand_description.setPlainText(config_data.get("description", ""))
            
            print(f"✓ 基本信息：ID={brand_id}, 名稱={config_data.get('name', '')}")
            
            # 加載主題庫
            self.load_topics_pool_from_txt(brand_id)
            
            # 語言本質
            lang_essence = config_data.get("language_essence", {})
            
            # 意圖
            intention_count = 0
            if self.intention_list is not None:
                self.intention_list.clear()
                intentions = lang_essence.get("intention", [])
                for item in intentions:
                    self.intention_list.addItem(str(item))
                    intention_count += 1
            print(f"✓ 載入意圖：{intention_count} 項")
                    
            # 節奏偏好
            rhythm_count = 0
            if self.rhythm_list is not None:
                self.rhythm_list.clear()
                rhythms = lang_essence.get("rhythm_preference", [])
                for item in rhythms:
                    self.rhythm_list.addItem(str(item))
                    rhythm_count += 1
            print(f"✓ 載入節奏偏好：{rhythm_count} 項")
            
            # 核心價值
            drives_count = 0
            if self.drives_list is not None:
                self.drives_list.clear()
                drives = config_data.get("core_drives", [])
                for item in drives:
                    self.drives_list.addItem(str(item))
                    drives_count += 1
            print(f"✓ 載入核心動機：{drives_count} 項")
            
            # 目標受眾
            audience_count = 0
            if self.audience_list is not None:
                self.audience_list.clear()
                audiences = config_data.get("when_this_language_is_needed", [])
                for item in audiences:
                    self.audience_list.addItem(str(item))
                    audience_count += 1
            print(f"✓ 載入目標受眾：{audience_count} 項")
            
            # 載入內容類別（從 categories.yaml）
            self.load_categories_from_yaml(brand_id)
            
            # 載入寫作風格（從 writing_styles.yaml）
            self.load_writing_styles_from_yaml(brand_id)
            
            # 載入參考帳號（從 accounts.txt）
            self.import_accounts_from_brand(brand_id)
            
            # 載入範例文本（從 examples.yaml）
            self.load_examples_from_yaml(brand_id)
                
            # 彈性與限制
            flexibility = config_data.get("flexibility", {})
            
            allows_count = 0
            if self.allows_list is not None:
                self.allows_list.clear()
                allows = flexibility.get("allows", [])
                for item in allows:
                    self.allows_list.addItem(str(item))
                    allows_count += 1
            print(f"✓ 載入允許變化：{allows_count} 項")
                    
            redlines_count = 0
            if self.redlines_list is not None:
                self.redlines_list.clear()
                redlines = flexibility.get("redlines", [])
                for item in redlines:
                    self.redlines_list.addItem(str(item))
                    redlines_count += 1
            print(f"✓ 載入絕對禁忌：{redlines_count} 項")
            
            # 情緒功能（簡化處理，與core_drives一致）
            emotion_count = 0
            if self.emotion_function_list is not None:
                self.emotion_function_list.clear()
                emotion_functions = config_data.get("emotion_function", [])
                for item in emotion_functions:
                    self.emotion_function_list.addItem(str(item))
                    emotion_count += 1
            print(f"✓ 載入情緒功能：{emotion_count} 項")
                
            # 語言視角（簡化處理，與core_drives一致）
            speak_as_count = 0
            if self.speak_as_list is not None:
                self.speak_as_list.clear()
                speak_as_items = config_data.get("speak_as", [])
                for item in speak_as_items:
                    self.speak_as_list.addItem(str(item))
                    speak_as_count += 1
            print(f"✓ 載入語言視角：{speak_as_count} 項")
            
            print(f"成功載入品牌 {brand_id} 的詳細資料")
            
        except Exception as e:
            print(f"填充品牌詳細資訊時出錯: {e}")
            import traceback
            traceback.print_exc()
    
    def populate_list(self, list_widget, items):
        """填充列表部件（與原版一致）"""
        if list_widget and items:
            list_widget.clear()
            for item in items:
                if isinstance(item, str):
                    list_widget.addItem(item)
                else:
                    list_widget.addItem(str(item))
    
    # 基本的方法實現
    def add_list_item(self, list_widget, prefix=""):
        """添加列表項目（與原版一致）"""
        text, ok = self.show_input_dialog("新增項目", "請輸入內容:")
        if ok and text.strip():
            item_text = prefix + text.strip() if prefix else text.strip()
            list_widget.addItem(item_text)
    
    def remove_selected_item(self, list_widget):
        """移除選中的列表項目（簡化為統一處理）"""
        current_row = list_widget.currentRow()
        if current_row >= 0:
            list_widget.takeItem(current_row)
    
    def add_category(self):
        """添加類別（實現功能）"""
        try:
            # 獲取類別名稱
            category_name, ok = self.show_input_dialog("新增類別", "類別名稱:")
            if not ok or not category_name.strip():
                return
            
            # 獲取子分類
            subcategories_text, ok = self.show_input_dialog("新增子分類", "子分類（以逗號分隔）:")
            if not ok:
                subcategories_text = ""
            
            if self.categories_table:
                # 添加到表格
                row = self.categories_table.rowCount()
                self.categories_table.insertRow(row)
                
                name_item = QTableWidgetItem(category_name.strip())
                self.categories_table.setItem(row, 0, name_item)
                
                subcategories_item = QTableWidgetItem(subcategories_text.strip())
                self.categories_table.setItem(row, 1, subcategories_item)
                
        except Exception as e:
            print(f"添加類別時出錯: {e}")
    
    def remove_category(self):
        """移除類別（實現功能）"""
        try:
            if self.categories_table:
                current_row = self.categories_table.currentRow()
                if current_row >= 0:
                    self.categories_table.removeRow(current_row)
                else:
                    QMessageBox.information(self, "提示", "請先選擇要移除的類別")
        except Exception as e:
            print(f"移除類別時出錯: {e}")
    
    def add_emotion_function_item(self):
        """添加情緒功能項目（簡化為與其他列表一致）"""
        self.add_list_item(self.emotion_function_list)
    
    def add_speak_as_item(self):
        """添加語言視角項目（簡化為與其他列表一致）"""
        self.add_list_item(self.speak_as_list)
    
    def add_writing_style(self):
        """添加寫作風格（實現功能）"""
        try:
            # 獲取風格ID
            style_id, ok = self.show_input_dialog("新增寫作風格", "風格ID:")
            if not ok or not style_id.strip():
                return
            
            # 獲取風格名稱
            style_name, ok = self.show_input_dialog("風格名稱", "風格名稱:")
            if not ok:
                style_name = style_id
            
            # 獲取風格描述
            style_desc, ok = self.show_input_dialog("風格描述", "風格描述:")
            if not ok:
                style_desc = ""
            
            
            if self.styles_table:
                # 添加到表格
                row = self.styles_table.rowCount()
                self.styles_table.insertRow(row)
                
                id_item = QTableWidgetItem(style_id.strip())
                self.styles_table.setItem(row, 0, id_item)
                
                name_item = QTableWidgetItem(style_name.strip())
                self.styles_table.setItem(row, 1, name_item)
                
                desc_item = QTableWidgetItem(style_desc.strip())
                self.styles_table.setItem(row, 2, desc_item)
                
        except Exception as e:
            print(f"添加寫作風格時出錯: {e}")
    
    def remove_writing_style(self):
        """移除寫作風格（實現功能）"""
        try:
            if self.styles_table:
                current_row = self.styles_table.currentRow()
                if current_row >= 0:
                    self.styles_table.removeRow(current_row)
                else:
                    QMessageBox.information(self, "提示", "請先選擇要移除的寫作風格")
        except Exception as e:
            print(f"移除寫作風格時出錯: {e}")
    
    def edit_writing_style(self):
        """編輯寫作風格（實現功能）"""
        try:
            if not self.styles_table:
                return
                
            current_row = self.styles_table.currentRow()
            if current_row < 0:
                QMessageBox.information(self, "提示", "請先選擇要編輯的寫作風格")
                return
            
            # 獲取當前值
            id_item = self.styles_table.item(current_row, 0)
            name_item = self.styles_table.item(current_row, 1)
            desc_item = self.styles_table.item(current_row, 2)
            
            current_id = id_item.text() if id_item else ""
            current_name = name_item.text() if name_item else ""
            current_desc = desc_item.text() if desc_item else ""
            
            # 編輯名稱
            new_name, ok = self.show_input_dialog("編輯風格名稱", "風格名稱:", current_name)
            if ok:
                if name_item:
                    name_item.setText(new_name)
                else:
                    self.styles_table.setItem(current_row, 1, QTableWidgetItem(new_name))
            
            # 編輯描述
            new_desc, ok = self.show_input_dialog("編輯風格描述", "風格描述:", current_desc)
            if ok:
                if desc_item:
                    desc_item.setText(new_desc)
                else:
                    self.styles_table.setItem(current_row, 2, QTableWidgetItem(new_desc))
                    
        except Exception as e:
            print(f"編輯寫作風格時出錯: {e}")
    
    def add_example(self):
        """添加範例（修復功能）"""
        try:
            dialog = QDialog(self)
            dialog.setWindowTitle("新增範例文本")
            dialog.setModal(True)
            dialog.setFixedSize(600, 500)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: #FFFFFF;
                    border-radius: 8px;
                }
            """)
            
            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(24, 24, 24, 24)
            layout.setSpacing(20)
            
            # 標題
            title_label = QLabel("新增範例文本")
            title_label.setStyleSheet("""
                QLabel {
                    font-size: 20px;
                    font-weight: 600;
                    color: #2C3E50;
                    margin-bottom: 8px;
                }
            """)
            
            subtitle_label = QLabel("添加優質的品牌文案範例，用於指導內容創作")
            subtitle_label.setStyleSheet("""
                QLabel {
                    font-size: 14px;
                    color: #7F8C8D;
                    margin-bottom: 16px;
                }
            """)
            
            # 表單區域
            form_widget = QWidget()
            form_widget.setStyleSheet("""
                QWidget {
                    background-color: #F8F9FA;
                    border-radius: 8px;
                    border: 1px solid #E8E8E8;
                }
            """)
            form_layout = QFormLayout(form_widget)
            form_layout.setContentsMargins(24, 24, 24, 24)
            form_layout.setVerticalSpacing(20)
            
            # 樣式
            input_style = """
                QLineEdit {
                    border: 1px solid #E0E0E0;
                    border-radius: 6px;
                    padding: 10px 12px;
                    font-size: 14px;
                    background-color: #FFFFFF;
                    color: #2C3E50;
                }
                QLineEdit:focus {
                    border-color: #1E6E5F;
                    outline: none;
                }
            """
            
            textEdit_style = """
                QTextEdit {
                    border: 1px solid #E0E0E0;
                    border-radius: 6px;
                    padding: 12px;
                    font-size: 14px;
                    background-color: #FFFFFF;
                    color: #2C3E50;
                    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', Arial, sans-serif;
                    line-height: 1.6;
                }
                QTextEdit:focus {
                    border-color: #1E6E5F;
                    outline: none;
                }
            """
            
            label_style = """
                QLabel {
                    font-size: 14px;
                    font-weight: 600;
                    color: #2C3E50;
                }
            """
            
            # 範例標題
            title_label_form = QLabel("範例標題:")
            title_label_form.setStyleSheet(label_style)
            title_input = QLineEdit()
            title_input.setStyleSheet(input_style)
            title_input.setPlaceholderText("為這個範例取一個描述性的標題")
            
            # 內容類型
            type_label = QLabel("內容類型:")
            type_label.setStyleSheet(label_style)
            type_input = QLineEdit()
            type_input.setStyleSheet(input_style)
            type_input.setPlaceholderText("例如：社群貼文、文章開頭、產品介紹")
            
            # 範例內容
            content_label = QLabel("範例內容:")
            content_label.setStyleSheet(label_style)
            content_input = QTextEdit()
            content_input.setStyleSheet(textEdit_style)
            content_input.setPlaceholderText("貼上或輸入完整的範例文本...")
            content_input.setFixedHeight(200)
            
            # 風格標籤
            tags_label = QLabel("風格標籤:")
            tags_label.setStyleSheet(label_style)
            tags_input = QLineEdit()
            tags_input.setStyleSheet(input_style)
            tags_input.setPlaceholderText("用逗號分隔，例如：溫暖,治癒,深度")
            
            form_layout.addRow(title_label_form, title_input)
            form_layout.addRow(type_label, type_input)
            form_layout.addRow(content_label, content_input)
            form_layout.addRow(tags_label, tags_input)
            
            # 按鈕
            button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            button_box.setStyleSheet(self.get_dialog_button_style())
            
            def accept_example():
                title = title_input.text().strip()
                content_type = type_input.text().strip()
                content = content_input.toPlainText().strip()
                tags = tags_input.text().strip()
                
                if not title:
                    QMessageBox.warning(dialog, "警告", "請輸入範例標題")
                    return
                
                if not content:
                    QMessageBox.warning(dialog, "警告", "請輸入範例內容")
                    return
                
                try:
                    # 創建範例項目顯示文本
                    display_text = f"{title}"
                    if content_type:
                        display_text += f" ({content_type})"
                    
                    # 添加到列表
                    if self.examples_list:
                        self.examples_list.addItem(display_text)
                        
                        # 初始化範例數據結構（如果不存在）
                        if not hasattr(self, 'examples_data'):
                            self.examples_data = []
                        
                        # 保存完整的範例數據
                        example_data = {
                            'title': title,
                            'type': content_type,
                            'content': content,
                            'tags': tags.split(',') if tags else []
                        }
                        self.examples_data.append(example_data)
                        
                    dialog.accept()
                    QMessageBox.information(self, "成功", "範例添加成功！")
                    
                except Exception as e:
                    print(f"添加範例時出錯: {e}")
                    QMessageBox.critical(dialog, "錯誤", f"添加範例失敗: {str(e)}")
            
            button_box.accepted.connect(accept_example)
            button_box.rejected.connect(dialog.reject)
            
            layout.addWidget(title_label)
            layout.addWidget(subtitle_label)
            layout.addWidget(form_widget)
            layout.addWidget(button_box)
            
            # 聚焦到標題輸入框
            title_input.setFocus()
            
            dialog.exec_()
            
        except Exception as e:
            print(f"創建新增範例對話框時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"無法打開新增範例對話框: {str(e)}")
    
    def view_example(self):
        """查看範例（修復功能）"""
        try:
            if not self.examples_list:
                QMessageBox.warning(self, "警告", "範例列表未初始化")
                return
                
            current_item = self.examples_list.currentItem()
            if not current_item:
                QMessageBox.information(self, "提示", "請先選擇一個範例")
                return
            
            current_row = self.examples_list.currentRow()
            
            # 檢查是否有對應的範例數據
            if hasattr(self, 'examples_data') and current_row < len(self.examples_data):
                example_data = self.examples_data[current_row]
                
                # 創建詳細查看對話框
                dialog = QDialog(self)
                dialog.setWindowTitle("範例詳情")
                dialog.setModal(True)
                dialog.setFixedSize(600, 450)
                dialog.setStyleSheet("""
                    QDialog {
                        background-color: #FFFFFF;
                        border-radius: 8px;
                    }
                """)
                
                layout = QVBoxLayout(dialog)
                layout.setContentsMargins(24, 24, 24, 24)
                layout.setSpacing(16)
                
                # 標題
                title_label = QLabel(f"標題: {example_data.get('title', '未知')}")
                title_label.setStyleSheet("""
                    QLabel {
                        font-size: 18px;
                        font-weight: 600;
                        color: #2C3E50;
                        margin-bottom: 8px;
                    }
                """)
                
                # 類型
                if example_data.get('type'):
                    type_label = QLabel(f"類型: {example_data['type']}")
                    type_label.setStyleSheet("""
                        QLabel {
                            font-size: 14px;
                            color: #7F8C8D;
                            margin-bottom: 8px;
                        }
                    """)
                    layout.addWidget(type_label)
                
                # 內容
                content_label = QLabel("內容:")
                content_label.setStyleSheet("""
                    QLabel {
                        font-size: 16px;
                        font-weight: 600;
                        color: #2C3E50;
                        margin-bottom: 8px;
                    }
                """)
                
                content_text = QTextEdit()
                content_text.setPlainText(example_data.get('content', '無內容'))
                content_text.setReadOnly(True)
                content_text.setStyleSheet("""
                    QTextEdit {
                        border: 1px solid #E0E0E0;
                        border-radius: 6px;
                        padding: 12px;
                        font-size: 14px;
                        background-color: #F8F9FA;
                        color: #2C3E50;
                        line-height: 1.6;
                    }
                """)
                
                # 標籤
                if example_data.get('tags'):
                    tags_label = QLabel(f"標籤: {', '.join(example_data['tags'])}")
                    tags_label.setStyleSheet("""
                        QLabel {
                            font-size: 14px;
                            color: #7F8C8D;
                            margin-top: 8px;
                        }
                    """)
                    layout.addWidget(tags_label)
                
                # 關閉按鈕
                close_btn = QPushButton("關閉")
                close_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #1E6E5F;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                        font-weight: 500;
                        padding: 8px 20px;
                        min-height: 32px;
                    }
                    QPushButton:hover {
                        background-color: #4BAEA0;
                    }
                """)
                close_btn.clicked.connect(dialog.accept)
                
                layout.addWidget(title_label)
                layout.addWidget(content_label)
                layout.addWidget(content_text, 1)
                layout.addWidget(close_btn)
                
                dialog.exec_()
            else:
                # 如果沒有詳細數據，顯示簡單信息
                example_title = current_item.text()
                QMessageBox.information(self, "範例詳情", f"範例標題: {example_title}\n\n詳細內容功能已升級，請重新添加範例以查看完整內容。")
                    
        except Exception as e:
            print(f"查看範例時出錯: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "錯誤", f"查看範例失敗: {str(e)}")
    
    def import_accounts(self):
        """匯入帳號（實現功能）"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "匯入帳號列表",
                "",
                "Text Files (*.txt);;All Files (*)"
            )
            
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    accounts = [line.strip() for line in f.readlines() if line.strip()]
                
                if self.accounts_list:
                    for account in accounts:
                        self.accounts_list.addItem(account)
                
                QMessageBox.information(self, "成功", f"已匯入 {len(accounts)} 個帳號")
                
        except Exception as e:
            print(f"匯入帳號時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"匯入失敗: {str(e)}")
    
    def import_topics_for_brand(self, brand_id):
        """為品牌匯入主題（實現功能）"""
        try:
            if not brand_id:
                brand_id = self.brand_id_field.text().strip() if self.brand_id_field else ""
                if not brand_id:
                    QMessageBox.warning(self, "警告", "請先選擇一個品牌")
                    return
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "匯入主題庫",
                "",
                "Text Files (*.txt);;All Files (*)"
            )
            
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    topics = [line.strip() for line in f.readlines() if line.strip()]
                
                if self.topics_pool_list:
                    for topic in topics:
                        self.topics_pool_list.addItem(topic)
                
                QMessageBox.information(self, "成功", f"已匯入 {len(topics)} 個主題")
                
        except Exception as e:
            print(f"匯入主題時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"匯入失敗: {str(e)}")
    
    def export_brand_config(self):
        """匯出品牌配置（實現功能）"""
        try:
            # 獲取當前品牌ID
            brand_id = self.brand_id_field.text().strip() if self.brand_id_field else ""
            if not brand_id:
                QMessageBox.warning(self, "警告", "請先選擇一個品牌")
                return
            
            # 選擇導出位置
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "匯出品牌配置",
                f"{brand_id}_config.yaml",
                "YAML Files (*.yaml);;All Files (*)"
            )
            
            if file_path:
                # 讀取品牌配置
                config_path = os.path.join("brands", brand_id, "brand_config.yaml")
                if os.path.exists(config_path):
                    import shutil
                    shutil.copy2(config_path, file_path)
                    QMessageBox.information(self, "成功", f"品牌配置已匯出到: {file_path}")
                else:
                    QMessageBox.warning(self, "警告", "找不到品牌配置文件")
                    
        except Exception as e:
            print(f"匯出品牌配置時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"匯出失敗: {str(e)}")
    
    def create_new_brand(self):
        """創建新品牌（優化用戶體驗）"""
        dialog = QDialog(self)
        dialog.setWindowTitle("創建新品牌")
        dialog.setModal(True)
        dialog.setFixedSize(550, 420)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #FFFFFF;
                border-radius: 8px;
            }
        """)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # 標題
        title_label = QLabel("新增品牌")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #2C3E50;
                margin-bottom: 8px;
            }
        """)
        
        subtitle_label = QLabel("請輸入新品牌的基本信息")
        subtitle_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7F8C8D;
                margin-bottom: 16px;
            }
        """)
        
        # 表單區域
        form_widget = QWidget()
        form_widget.setStyleSheet("""
            QWidget {
                background-color: #F8F9FA;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        form_layout = QFormLayout(form_widget)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setVerticalSpacing(16)
        
        # 樣式
        input_style = """
            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """
        
        textEdit_style = """
            QTextEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', Arial, sans-serif;
            }
            QTextEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """
        
        label_style = """
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #2C3E50;
            }
        """
        
        # 品牌名稱
        name_label = QLabel("品牌名稱:")
        name_label.setStyleSheet(label_style)
        name_input = QLineEdit()
        name_input.setStyleSheet(input_style)
        name_input.setPlaceholderText("例如：靜謐森林屋")
        
        # 品牌ID（自動生成但可編輯）
        id_label = QLabel("品牌 ID:")
        id_label.setStyleSheet(label_style)
        id_input = QLineEdit()
        id_input.setStyleSheet(input_style)
        id_input.setPlaceholderText("將自動生成，也可手動輸入")
        
        # 品牌描述
        desc_label = QLabel("品牌描述:")
        desc_label.setStyleSheet(label_style)
        desc_input = QTextEdit()
        desc_input.setStyleSheet(textEdit_style)
        desc_input.setPlaceholderText("簡述品牌定位、特色和風格...")
        desc_input.setFixedHeight(100)
        
        # 自動生成ID的功能
        def auto_generate_id():
            name = name_input.text().strip()
            if name and not id_input.text().strip():
                # 簡化名稱生成ID
                simplified_name = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fff]', '', name)
                if len(simplified_name) > 0:
                    # 如果有中文，轉為拼音或保留中文
                    if re.search(r'[\u4e00-\u9fff]', simplified_name):
                        # 保留中文，但轉為小寫英文替代
                        id_suggestion = re.sub(r'[^a-zA-Z0-9]', '', name.lower())
                        if not id_suggestion:
                            id_suggestion = "brand"
                    else:
                        id_suggestion = simplified_name.lower()
                    
                    # 添加時間戳確保唯一性
                    brand_id = f"{id_suggestion}_{int(time.time())}"
                    id_input.setText(brand_id)
        
        name_input.textChanged.connect(auto_generate_id)
        
        form_layout.addRow(name_label, name_input)
        form_layout.addRow(id_label, id_input)
        form_layout.addRow(desc_label, desc_input)
        
        # 按鈕
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.setStyleSheet(self.get_dialog_button_style())
        
        def accept_creation():
            name = name_input.text().strip()
            brand_id = id_input.text().strip()
            description = desc_input.toPlainText().strip()
            
            if not name:
                QMessageBox.warning(dialog, "警告", "請輸入品牌名稱")
                return
            
            if not brand_id:
                QMessageBox.warning(dialog, "警告", "請輸入品牌ID")
                return
            
            # 檢查ID是否已存在
            if os.path.exists(os.path.join('brands', brand_id)):
                QMessageBox.warning(dialog, "警告", f"品牌ID '{brand_id}' 已存在，請使用其他ID")
                return
            
            try:
                self.create_brand_files(brand_id, name, description)
                dialog.accept()
                
                # 重新載入品牌列表並選中新品牌
                self.load_brand_selector()
                for i in range(self.brand_selector.count()):
                    if brand_id in self.brand_selector.itemText(i):
                        self.brand_selector.setCurrentIndex(i)
                        # 觸發品牌詳情載入
                        self.update_brand_details(i)
                        break
                
                QMessageBox.information(self, "成功", f"品牌 '{name}' 創建成功！")
                
            except Exception as e:
                QMessageBox.critical(dialog, "錯誤", f"創建品牌失敗：{str(e)}")
        
        button_box.accepted.connect(accept_creation)
        button_box.rejected.connect(dialog.reject)
        
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        layout.addWidget(form_widget)
        layout.addWidget(button_box)
        
        # 聚焦到名稱輸入框
        name_input.setFocus()
        
        dialog.exec_()
    
    def save_brand_config(self):
        """保存品牌配置（完全複製原版實現）"""
        try:
            # 獲取當前品牌ID
            brand_id = self.brand_id_field.text().strip() if self.brand_id_field else ""
            if not brand_id:
                self.show_message_box("警告", "請先選擇或創建一個品牌", "warning")
                return
            
            # 收集所有數據
            config_data = {
                "id": brand_id,
                "name": self.brand_name_field.text().strip() if self.brand_name_field else "",
                "description": self.brand_description.toPlainText().strip() if self.brand_description else "",
                "language_essence": {
                    "intention": [self.intention_list.item(i).text() for i in range(self.intention_list.count())] if self.intention_list else [],
                    "rhythm_preference": [self.rhythm_list.item(i).text() for i in range(self.rhythm_list.count())] if self.rhythm_list else []
                },
                "core_drives": [self.drives_list.item(i).text() for i in range(self.drives_list.count())] if self.drives_list else [],
                "when_this_language_is_needed": [self.audience_list.item(i).text() for i in range(self.audience_list.count())] if self.audience_list else [],
                "flexibility": {
                    "allows": [self.allows_list.item(i).text() for i in range(self.allows_list.count())] if self.allows_list else [],
                    "redlines": [self.redlines_list.item(i).text() for i in range(self.redlines_list.count())] if self.redlines_list else []
                }
            }
            
            # 添加emotion_function和speak_as數據
            # 直接從UI列表收集emotion_function數據，確保統一為列表格式
            emotion_functions = []
            if self.emotion_function_list:
                for i in range(self.emotion_function_list.count()):
                    item_text = self.emotion_function_list.item(i).text().strip()
                    if item_text:
                        emotion_functions.append(item_text)
            config_data["emotion_function"] = emotion_functions
            
            # 直接從UI列表收集speak_as數據
            speak_as_data = []
            if self.speak_as_list:
                for i in range(self.speak_as_list.count()):
                    item_text = self.speak_as_list.item(i).text().strip()
                    if item_text:
                        speak_as_data.append(item_text)
            config_data["speak_as"] = speak_as_data
            
            # 確保品牌目錄存在
            brand_dir = os.path.join('brands', brand_id)
            if not os.path.exists(brand_dir):
                os.makedirs(brand_dir)
            
            # 保存主配置文件
            config_path = os.path.join(brand_dir, 'brand_config.yaml')
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            
            # 保存其他數據文件
            self.save_categories_to_yaml(brand_id)
            self.save_writing_styles_to_yaml(brand_id)
            self.save_accounts_to_txt(brand_id)
            self.save_topics_pool_to_txt(brand_id)
            self.save_examples_to_yaml(brand_id)
            
            self.show_message_box("成功", f"品牌 {brand_id} 的配置已保存", "success")
            print(f"品牌 {brand_id} 配置保存成功")
            
        except Exception as e:
            print(f"保存品牌配置時出錯: {e}")
            self.show_message_box("錯誤", f"保存配置失敗: {str(e)}", "error")
    
    def save_categories_to_yaml(self, brand_id):
        """保存類別到YAML文件（輔助方法）"""
        try:
            if not self.categories_table:
                return
                
            categories_data = {}
            for row in range(self.categories_table.rowCount()):
                name_item = self.categories_table.item(row, 0)
                subcategories_item = self.categories_table.item(row, 1)
                
                if name_item:
                    category_name = name_item.text().strip()
                    subcategories_text = subcategories_item.text().strip() if subcategories_item else ""
                    subcategories = [s.strip() for s in subcategories_text.split(",") if s.strip()]
                    
                    categories_data[category_name] = {
                        "子分類": subcategories
                    }
            
            categories_path = os.path.join('brands', brand_id, 'categories.yaml')
            with open(categories_path, 'w', encoding='utf-8') as f:
                yaml.dump(categories_data, f, default_flow_style=False, allow_unicode=True)
                
        except Exception as e:
            print(f"保存類別時出錯: {e}")
    
    def save_writing_styles_to_yaml(self, brand_id):
        """保存寫作風格到YAML文件（輔助方法）"""
        try:
            if not self.styles_table:
                return
                
            styles_data = {}
            for row in range(self.styles_table.rowCount()):
                id_item = self.styles_table.item(row, 0)
                name_item = self.styles_table.item(row, 1)
                desc_item = self.styles_table.item(row, 2)
                
                if id_item:
                    style_id = id_item.text().strip()
                    style_name = name_item.text().strip() if name_item else style_id
                    style_desc = desc_item.text().strip() if desc_item else ""
                    
                    styles_data[style_id] = {
                        "name": style_name,
                        "description": style_desc
                    }
            
            styles_path = os.path.join('brands', brand_id, 'writing_styles.yaml')
            with open(styles_path, 'w', encoding='utf-8') as f:
                yaml.dump(styles_data, f, default_flow_style=False, allow_unicode=True)
                
        except Exception as e:
            print(f"保存寫作風格時出錯: {e}")
    
    def save_accounts_to_txt(self, brand_id):
        """保存參考帳號到TXT文件（輔助方法）"""
        try:
            if not self.accounts_list:
                return
                
            accounts = []
            for i in range(self.accounts_list.count()):
                account = self.accounts_list.item(i).text().strip()
                if account:
                    accounts.append(account)
            
            accounts_path = os.path.join('brands', brand_id, 'accounts.txt')
            with open(accounts_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(accounts))
                
        except Exception as e:
            print(f"保存參考帳號時出錯: {e}")
    
    def save_topics_pool_to_txt(self, brand_id):
        """保存主題庫到TXT文件（輔助方法）"""
        try:
            if not self.topics_pool_list:
                return
                
            topics = []
            for i in range(self.topics_pool_list.count()):
                topic = self.topics_pool_list.item(i).text().strip()
                if topic:
                    topics.append(topic)
            
            topics_path = os.path.join('brands', brand_id, 'topics_pool.txt')
            with open(topics_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(topics))
                
        except Exception as e:
            print(f"保存主題庫時出錯: {e}")
    
    def save_examples_to_yaml(self, brand_id):
        """保存範例文本到YAML文件（輔助方法）"""
        try:
            if not self.examples_list:
                return
                
            examples_data = []
            
            # 如果有完整的範例數據，使用它
            if hasattr(self, 'examples_data') and self.examples_data:
                examples_data = self.examples_data
            else:
                # 否則從列表中創建基本數據
                for i in range(self.examples_list.count()):
                    example_data = {
                        'title': self.examples_list.item(i).text(),
                        'type': '',
                        'content': '',
                        'tags': []
                    }
                    examples_data.append(example_data)
            
            examples_path = os.path.join('brands', brand_id, 'examples.yaml')
            with open(examples_path, 'w', encoding='utf-8') as f:
                yaml.dump(examples_data, f, default_flow_style=False, allow_unicode=True)
                
        except Exception as e:
            print(f"保存範例文本時出錯: {e}")
    
    def load_categories_from_yaml(self, brand_id):
        """從 categories.yaml 加載類別和子分類（完全複製原版實現）"""
        if not brand_id:
            return
            
        categories_path = os.path.join("brands", brand_id, "categories.yaml")
        if not os.path.exists(categories_path):
            print(f"找不到類別檔案: {categories_path}")
            return
            
        try:
            with open(categories_path, 'r', encoding='utf-8') as f:
                categories_data = yaml.safe_load(f) or {}
                
            # 清空原有的類別表格
            if self.categories_table:
                self.categories_table.setRowCount(0)
                
                # 填充類別和子分類
                category_count = 0
                for category_name, category_data in categories_data.items():
                    row = self.categories_table.rowCount()
                    self.categories_table.insertRow(row)
                    
                    # 設置類別名稱
                    name_item = QTableWidgetItem(category_name)
                    self.categories_table.setItem(row, 0, name_item)
                    
                    # 處理子分類
                    subcategories = []
                    if isinstance(category_data, dict) and '子分類' in category_data:
                        subcategories = category_data['子分類']
                    
                    # 設置子分類（將列表轉換為逗號分隔的字串）
                    subcategories_text = ", ".join(subcategories) if subcategories else ""
                    subcategories_item = QTableWidgetItem(subcategories_text)
                    self.categories_table.setItem(row, 1, subcategories_item)
                    category_count += 1
                
                print(f"✓ 載入內容類別：{category_count} 個類別")
                
        except Exception as e:
            print(f"載入類別時出錯: {e}")
    
    def load_writing_styles_from_yaml(self, brand_id):
        """從 writing_styles.yaml 加載寫作風格（修復支持列表格式）"""
        if not brand_id:
            return
            
        styles_path = os.path.join("brands", brand_id, "writing_styles.yaml")
        if not os.path.exists(styles_path):
            print(f"找不到寫作風格檔案: {styles_path}")
            return
            
        try:
            with open(styles_path, 'r', encoding='utf-8') as f:
                styles_data = yaml.safe_load(f) or {}
            
            # 清空原有的風格表格
            if self.styles_table:
                self.styles_table.setRowCount(0)
                
                # 處理不同的數據格式
                if isinstance(styles_data, list):
                    # 列表格式：[{style_id: xx, name: xx, description: xx}, ...]
                    for style_item in styles_data:
                        if isinstance(style_item, dict):
                            row = self.styles_table.rowCount()
                            self.styles_table.insertRow(row)
                            
                            # 獲取風格數據
                            style_id = style_item.get('style_id', f'style_{row+1}')
                            name = style_item.get('name', style_id)
                            description = style_item.get('description', '')
                            
                            # 設置表格項目
                            id_item = QTableWidgetItem(style_id)
                            self.styles_table.setItem(row, 0, id_item)
                            
                            name_item = QTableWidgetItem(name)
                            self.styles_table.setItem(row, 1, name_item)
                            
                            desc_item = QTableWidgetItem(description)
                            self.styles_table.setItem(row, 2, desc_item)
                
                elif isinstance(styles_data, dict):
                    # 字典格式：{style_id: {name: xx, description: xx}, ...}
                    for style_id, style_data in styles_data.items():
                        row = self.styles_table.rowCount()
                        self.styles_table.insertRow(row)
                        
                        # 設置風格ID
                        id_item = QTableWidgetItem(style_id)
                        self.styles_table.setItem(row, 0, id_item)
                        
                        # 設置風格名稱
                        name = style_data.get('name', style_id) if isinstance(style_data, dict) else str(style_data)
                        name_item = QTableWidgetItem(name)
                        self.styles_table.setItem(row, 1, name_item)
                        
                        # 設置風格描述
                        desc = style_data.get('description', '') if isinstance(style_data, dict) else ''
                        desc_item = QTableWidgetItem(desc)
                        self.styles_table.setItem(row, 2, desc_item)
                
                print(f"✓ 載入寫作風格：{self.styles_table.rowCount()} 個風格")
                
        except Exception as e:
            print(f"載入寫作風格時出錯: {e}")
            import traceback
            traceback.print_exc()
    
    def import_accounts_from_brand(self, brand_id):
        """從 accounts.txt 載入參考帳號（完全複製原版實現）"""
        if not brand_id:
            return
            
        accounts_path = os.path.join("brands", brand_id, "accounts.txt")
        if not os.path.exists(accounts_path):
            print(f"找不到帳號檔案: {accounts_path}")
            return
            
        try:
            with open(accounts_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 過濾空行和註釋行（以#開頭）
            accounts = []
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    accounts.append(line)
            
            if self.accounts_list is not None:
                self.accounts_list.clear()
                for account in accounts:
                    self.accounts_list.addItem(account)
                print(f"✓ 載入參考帳號：{len(accounts)} 個帳號")
                    
        except Exception as e:
            print(f"載入參考帳號時出錯: {e}")
    
    def load_topics_pool_from_txt(self, brand_id):
        """從 topics_pool.txt 載入主題庫（完全複製原版實現）"""
        if not brand_id:
            return
            
        topics_path = os.path.join("brands", brand_id, "topics_pool.txt")
        if not os.path.exists(topics_path):
            print(f"找不到主題庫檔案: {topics_path}")
            return
            
        try:
            with open(topics_path, 'r', encoding='utf-8') as f:
                topics = [line.strip() for line in f.readlines() if line.strip()]
            
            if self.topics_pool_list is not None:
                self.topics_pool_list.clear()
                for topic in topics:
                    self.topics_pool_list.addItem(topic)
                print(f"✓ 載入主題庫：{len(topics)} 個主題")
                    
        except Exception as e:
            print(f"載入主題庫時出錯: {e}")
    
    def load_examples_from_yaml(self, brand_id):
        """從 examples.yaml 載入範例文本"""
        if not brand_id:
            return
            
        examples_path = os.path.join("brands", brand_id, "examples.yaml")
        if not os.path.exists(examples_path):
            print(f"找不到範例檔案: {examples_path}")
            return
            
        try:
            with open(examples_path, 'r', encoding='utf-8') as f:
                examples_data = yaml.safe_load(f) or []
            
            if self.examples_list is not None:
                self.examples_list.clear()
                
                # 初始化範例數據結構
                self.examples_data = []
                
                for example_data in examples_data:
                    if isinstance(example_data, dict):
                        title = example_data.get('title', '未命名範例')
                        content_type = example_data.get('type', '')
                        
                        # 創建顯示文本
                        display_text = title
                        if content_type:
                            display_text += f" ({content_type})"
                        
                        self.examples_list.addItem(display_text)
                        self.examples_data.append(example_data)
                
                print(f"✓ 載入範例文本：{len(examples_data)} 個範例")
                    
        except Exception as e:
            print(f"載入範例文本時出錯: {e}")
    
    def keyPressEvent(self, event):
        """處理鍵盤事件 - 左右鍵控制主標籤頁和子分頁切換"""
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
        
        # 單純左右鍵：切換品牌管理子分頁
        elif event.key() in (Qt.Key_Left, Qt.Key_Right):
            if hasattr(self, 'brand_details') and self.brand_details:
                current_index = self.brand_details.currentIndex()
                total_tabs = self.brand_details.count()
                
                if event.key() == Qt.Key_Left:
                    # 左鍵：切換到上一個子分頁
                    new_index = (current_index - 1) % total_tabs
                    self.brand_details.setCurrentIndex(new_index)
                    event.accept()
                    return
                elif event.key() == Qt.Key_Right:
                    # 右鍵：切換到下一個子分頁
                    new_index = (current_index + 1) % total_tabs
                    self.brand_details.setCurrentIndex(new_index)
                    event.accept()
                    return
        
        # 如果沒有處理，傳遞給父類
        super().keyPressEvent(event)
    
    def create_brand_files(self, brand_id, name, description):
        """創建品牌相關文件的輔助方法"""
        # 創建brands目錄（如果不存在）
        if not os.path.exists('brands'):
            os.makedirs('brands')
            
        # 創建品牌目錄
        brand_dir = os.path.join('brands', brand_id)
        if not os.path.exists(brand_dir):
            os.makedirs(brand_dir)
            
        # 創建空白品牌配置
        blank_config = {
            "id": brand_id,
            "name": name,
            "description": description,
            "language_essence": {
                "intention": [],
                "rhythm_preference": []
            },
            "core_drives": [],
            "emotion_function": [],  # 使用新格式
            "speak_as": [],
            "when_this_language_is_needed": [],
            "flexibility": {
                "allows": [],
                "redlines": []
            }
        }
            
        # 寫入配置文件
        config_path = os.path.join(brand_dir, 'brand_config.yaml')
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(blank_config, f, default_flow_style=False, allow_unicode=True)
        
        # 創建空的輔助文件
        # 創建空的類別文件
        categories_path = os.path.join(brand_dir, 'categories.yaml')
        with open(categories_path, 'w', encoding='utf-8') as f:
            yaml.dump({}, f, default_flow_style=False, allow_unicode=True)
        
        # 創建空的寫作風格文件
        styles_path = os.path.join(brand_dir, 'writing_styles.yaml')
        with open(styles_path, 'w', encoding='utf-8') as f:
            yaml.dump({}, f, default_flow_style=False, allow_unicode=True)
        
        # 創建空的帳號文件
        accounts_path = os.path.join(brand_dir, 'accounts.txt')
        with open(accounts_path, 'w', encoding='utf-8') as f:
            f.write("")
        
        # 創建空的主題庫文件
        topics_path = os.path.join(brand_dir, 'topics_pool.txt')
        with open(topics_path, 'w', encoding='utf-8') as f:
            f.write("")
        
        # 創建空的範例文件
        examples_path = os.path.join(brand_dir, 'examples.yaml')
        with open(examples_path, 'w', encoding='utf-8') as f:
            yaml.dump([], f, default_flow_style=False, allow_unicode=True)
    
    def get_common_styles(self):
        """獲取通用樣式"""
        return {
            'section': """
                QWidget {
                    background-color: #F8F9FA;
                    border-radius: 8px;
                    border: 1px solid #E8E8E8;
                }
            """,
            'title': """
                QLabel {
                    font-size: 16px;
                    font-weight: 600;
                    color: #2C3E50;
                    background-color: transparent;
                    border: none;
                    margin-bottom: 8px;
                }
            """,
            'subtitle': """
                QLabel {
                    font-size: 13px;
                    color: #7F8C8D;
                    background-color: transparent;
                    border: none;
                    margin-bottom: 12px;
                }
            """,
            'list': """
                QListWidget {
                    border: 1px solid #E0E0E0;
                    border-radius: 6px;
                    background-color: #FFFFFF;
                    color: #2C3E50;
                    font-size: 14px;
                    padding: 8px;
                    alternate-background-color: #F8F9FA;
                    selection-background-color: #E3F2FD;
                    selection-color: #1976D2;
                }
                QListWidget::item {
                    padding: 8px 12px;
                    margin: 2px 0;
                    border-radius: 4px;
                    border: none;
                }
                QListWidget::item:hover {
                    background-color: #F5F5F5;
                }
                QListWidget::item:selected {
                    background-color: #E3F2FD;
                    color: #1976D2;
                }
            """,
            'button': """
                QPushButton {
                    background-color: #1E6E5F;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                    font-weight: 500;
                    padding: 8px 16px;
                    min-height: 20px;
                }
                QPushButton:hover {
                    background-color: #4BAEA0;
                }
                QPushButton:pressed {
                    background-color: #0F4A3C;
                }
            """,
            'secondary_button': """
                QPushButton {
                    background-color: transparent;
                    color: #E74C3C;
                    border: 1px solid #E74C3C;
                    border-radius: 6px;
                    font-size: 13px;
                    font-weight: 500;
                    padding: 8px 16px;
                    min-height: 20px;
                }
                QPushButton:hover {
                    background-color: #FCF3F3;
                    border-color: #C0392B;
                }
                QPushButton:pressed {
                    background-color: #F8E6E6;
                    border-color: #A93226;
                }
            """,
            'tab_content': """
                QWidget {
                    background-color: #FFFFFF;
                    border: none;
                }
            """
        }
    
    def fix_brand_config_fields(self, brand_id):
        """修復品牌配置文件中缺失的欄位"""
        try:
            config_path = os.path.join('brands', brand_id, 'brand_config.yaml')
            if not os.path.exists(config_path):
                return
            
            # 讀取現有配置
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}
            
            # 檢查並添加缺失的欄位
            fields_added = False
            
            if 'emotion_function' not in config_data:
                config_data['emotion_function'] = []
                fields_added = True
                print(f"為品牌 {brand_id} 添加 emotion_function 欄位")
            
            if 'speak_as' not in config_data:
                config_data['speak_as'] = []
                fields_added = True
                print(f"為品牌 {brand_id} 添加 speak_as 欄位")
            
            # 如果添加了欄位，重新保存配置
            if fields_added:
                with open(config_path, 'w', encoding='utf-8') as f:
                    yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
                print(f"品牌 {brand_id} 配置文件已修復")
                
        except Exception as e:
            print(f"修復品牌 {brand_id} 配置文件時出錯: {e}")
    
    def get_dialog_button_style(self):
        """獲取統一的對話框按鈕樣式"""
        return """
            QDialogButtonBox QPushButton {
                min-width: 80px;
                min-height: 32px;
                padding: 8px 16px;
                font-size: 14px;
                font-weight: 500;
                border-radius: 6px;
                border: none;
            }
            QDialogButtonBox QPushButton[text="Cancel"], 
            QDialogButtonBox QPushButton[text="取消"] {
                background-color: #7F8C8D;
                color: white;
            }
            QDialogButtonBox QPushButton[text="Cancel"]:hover,
            QDialogButtonBox QPushButton[text="取消"]:hover {
                background-color: #95A5A6;
            }
            QDialogButtonBox QPushButton[text="OK"],
            QDialogButtonBox QPushButton[text="確定"] {
                background-color: #1E6E5F;
                color: white;
            }
            QDialogButtonBox QPushButton[text="OK"]:hover,
            QDialogButtonBox QPushButton[text="確定"]:hover {
                background-color: #4BAEA0;
            }
        """
    
    def show_input_dialog(self, title, label, default_text=""):
        """顯示自定義的輸入對話框，確保樣式一致"""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setModal(True)
        dialog.setFixedSize(400, 200)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #FFFFFF;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # 標籤
        label_widget = QLabel(label)
        label_widget.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #2C3E50;
                margin-bottom: 8px;
            }
        """)
        
        # 輸入框
        input_field = QLineEdit()
        input_field.setText(default_text)
        input_field.setStyleSheet("""
            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """)
        
        # 按鈕
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.setStyleSheet(self.get_dialog_button_style())
        
        def accept_input():
            dialog.accept()
        
        button_box.accepted.connect(accept_input)
        button_box.rejected.connect(dialog.reject)
        
        layout.addWidget(label_widget)
        layout.addWidget(input_field)
        layout.addWidget(button_box)
        
        # 聚焦到輸入框
        input_field.setFocus()
        input_field.selectAll()
        
        if dialog.exec_() == QDialog.Accepted:
            return input_field.text(), True
        else:
            return "", False

    def show_message_box(self, title, message, msg_type="info"):
        """顯示統一樣式的消息對話框"""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setModal(True)
        dialog.setFixedSize(400, 200)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #FFFFFF;
                border-radius: 8px;
                border: 1px solid #E8E8E8;
            }
        """)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # 圖標和標題
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        
        # 根據消息類型設置圖標顏色
        if msg_type == "success":
            icon_color = "#27AE60"
            icon_text = "✓"
        elif msg_type == "warning":
            icon_color = "#F39C12"
            icon_text = "⚠"
        elif msg_type == "error":
            icon_color = "#E74C3C"
            icon_text = "✗"
        else:
            icon_color = "#3498DB"
            icon_text = "ℹ"
        
        icon_label = QLabel(icon_text)
        icon_label.setStyleSheet(f"""
            QLabel {{
                font-size: 24px;
                font-weight: bold;
                color: {icon_color};
                background-color: transparent;
            }}
        """)
        icon_label.setFixedSize(32, 32)
        icon_label.setAlignment(Qt.AlignCenter)
        
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 600;
                color: #2C3E50;
                background-color: transparent;
            }
        """)
        
        header_layout.addWidget(icon_label)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # 消息內容
        message_label = QLabel(message)
        message_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #5F6368;
                background-color: transparent;
                line-height: 1.4;
            }
        """)
        message_label.setWordWrap(True)
        
        # 確定按鈕
        ok_button = QPushButton("確定")
        ok_button.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                padding: 8px 24px;
                min-height: 32px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        ok_button.clicked.connect(dialog.accept)
        
        # 按鈕布局
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(ok_button)
        
        layout.addLayout(header_layout)
        layout.addWidget(message_label)
        layout.addStretch()
        layout.addLayout(button_layout)
        
        # 聚焦到確定按鈕
        ok_button.setFocus()
        
        dialog.exec_()
