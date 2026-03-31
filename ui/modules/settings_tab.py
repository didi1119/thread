#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
設置標籤頁 - 系統配置和API Key管理
"""

import os
import sys
import yaml
from pathlib import Path
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QLineEdit, QPushButton, QGroupBox, QGridLayout,
                            QMessageBox, QFrame, QTextEdit, QCheckBox,
                            QSpinBox, QComboBox, QFormLayout, QScrollArea)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QIcon

class SettingsTab(QWidget):
    """設定標籤頁類"""
    
    # 信號 - 當設定發生變化時發出
    settings_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.env_file_path = self.find_env_file()
        self.config_file_path = self.find_config_file()
        self.settings_data = {}
        
        self.init_ui()
        self.load_settings()
    
    def find_env_file(self):
        """尋找.env文件的路徑"""
        # 從當前目錄開始往上查找.env文件
        current_path = Path.cwd()
        
        # 檢查當前目錄和父目錄
        for path in [current_path] + list(current_path.parents)[:3]:
            env_path = path / '.env'
            if env_path.exists():
                return env_path
        
        # 如果沒找到，返回當前目錄的.env路徑（可能不存在）
        return current_path / '.env'
    
    def find_config_file(self):
        """尋找config.yaml文件的路徑"""
        current_path = Path.cwd()
        
        # 檢查當前目錄和父目錄
        for path in [current_path] + list(current_path.parents)[:3]:
            config_path = path / 'config.yaml'
            if config_path.exists():
                return config_path
        
        # 如果沒找到，返回當前目錄的config.yaml路徑
        return current_path / 'config.yaml'
    
    def init_ui(self):
        """初始化UI - Apple 高級簡約風格，優化空間利用"""
        # 創建滾動區域以避免內容被切到
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: #f5f5f7;
                width: 8px;
                border-radius: 4px;
                margin: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #d2d2d7;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #b0b0b5;
            }
        """)
        
        # 主佈局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll_area)
        
        # 滾動內容
        scroll_widget = QWidget()
        scroll_area.setWidget(scroll_widget)
        
        layout = QVBoxLayout(scroll_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(28, 24, 28, 28)
        
        # 標題 - 簡化版
        title_label = QLabel("系統設定")
        title_label.setFont(QFont("SF Pro Display", 24, QFont.Bold))
        title_label.setStyleSheet("""
            color: #1d1d1f;
            margin-bottom: 4px;
            letter-spacing: -0.3px;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 副標題
        subtitle_label = QLabel("管理您的 AI 設定和系統偏好")
        subtitle_label.setFont(QFont("SF Pro Text", 15))
        subtitle_label.setStyleSheet("""
            color: #86868b;
            margin-bottom: 16px;
        """)
        subtitle_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle_label)
        
        # 主要內容區域 - 使用卡片式佈局
        content_layout = QHBoxLayout()
        content_layout.setSpacing(24)
        
        # 左側列
        left_column = QVBoxLayout()
        left_column.setSpacing(18)
        
        # API 設定組
        self.create_api_settings_group(left_column)
        
        # 系統設定組
        self.create_system_settings_group(left_column)
        
        # 右側列
        right_column = QVBoxLayout()
        right_column.setSpacing(18)
        
        # AI 模型設定組
        self.create_model_settings_group(right_column)
        
        # 設定檔狀態
        self.create_config_status(right_column)
        
        content_layout.addLayout(left_column, 1)
        content_layout.addLayout(right_column, 1)
        
        layout.addLayout(content_layout)
        
        # 添加間距
        layout.addSpacing(24)
        
        # 操作按鈕（底部）
        self.create_action_buttons(layout)
        
        # 底部間距
        layout.addSpacing(20)
    
    def create_api_settings_group(self, parent_layout):
        """創建API設定組（僅管理API Key）"""
        group = QGroupBox("API 設定")
        group.setFont(QFont("SF Pro Text", 20, QFont.Bold))
        group.setStyleSheet("""
            QGroupBox {
                font-weight: 600;
                border: none;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 20px;
                background-color: #f5f5f7;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 20px;
                top: 8px;
                padding: 0 8px;
                color: #1d1d1f;
                background-color: transparent;
            }
        """)
        layout = QFormLayout(group)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 28, 24, 24)
        
        # AI 提供商選擇
        combo_style = """
            QComboBox {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                padding: 12px 16px;
                font-size: 15px;
                font-family: "SF Pro Text";
                background-color: transparent;
                min-height: 20px;
                color: #1d1d1f;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QComboBox:hover {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: transparent;
                width: 24px;
                border-radius: 0 8px 8px 0;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #86868b;
                margin-right: 8px;
            }
        """
        
        self.ai_provider_combo = QComboBox()
        self.ai_provider_combo.addItems(["OpenAI", "Gemini"])
        self.ai_provider_combo.setCurrentText("OpenAI")  # 預設值
        self.ai_provider_combo.setStyleSheet(combo_style)
        self.ai_provider_combo.currentTextChanged.connect(self.on_ai_provider_changed)
        
        # 創建AI提供商標籤
        ai_provider_label = QLabel("AI 提供商:")
        ai_provider_label.setFont(QFont("SF Pro Text", 15, QFont.Bold))
        ai_provider_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(ai_provider_label, self.ai_provider_combo)
        
        # OpenAI API Key
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.Password)
        self.openai_key_input.setPlaceholderText("請輸入 OpenAI API Key")
        self.openai_key_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                padding: 12px 16px;
                font-size: 14px;
                font-family: "SF Pro Text";
                background-color: transparent;
                color: #1d1d1f;
                min-height: 20px;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QLineEdit:hover {
                border-color: #1E6E5F;
            }
        """)
        
        # 顯示/隱藏密碼按鈕
        openai_layout = QHBoxLayout()
        openai_layout.addWidget(self.openai_key_input)
        
        self.openai_show_btn = QPushButton("👁")
        self.openai_show_btn.setMaximumWidth(44)
        self.openai_show_btn.setCheckable(True)
        self.openai_show_btn.clicked.connect(self.toggle_openai_visibility)
        self.openai_show_btn.setStyleSheet("""
            QPushButton {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                background-color: transparent;
                font-size: 18px;
                color: #86868b;
                min-height: 20px;
            }
            QPushButton:hover {
                background-color: #e5e5ea;
                border-color: #1E6E5F;
            }
            QPushButton:checked {
                background-color: #1E6E5F;
                border-color: #1E6E5F;
                color: white;
            }
        """)
        openai_layout.addWidget(self.openai_show_btn)
        
        openai_widget = QWidget()
        openai_widget.setStyleSheet("background-color: transparent;")
        openai_widget.setLayout(openai_layout)
        
        # 創建OpenAI API Key標籤
        openai_label = QLabel("OpenAI API Key:")
        openai_label.setFont(QFont("SF Pro Text", 15, QFont.Bold))
        openai_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(openai_label, openai_widget)
        
        # Gemini API Key
        self.gemini_key_input = QLineEdit()
        self.gemini_key_input.setEchoMode(QLineEdit.Password)
        self.gemini_key_input.setPlaceholderText("請輸入 Google Gemini API Key")
        self.gemini_key_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                padding: 12px 16px;
                font-size: 14px;
                font-family: "SF Pro Text";
                background-color: transparent;
                color: #1d1d1f;
                min-height: 20px;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QLineEdit:hover {
                border-color: #1E6E5F;
            }
        """)
        
        # 顯示/隱藏密碼按鈕
        gemini_layout = QHBoxLayout()
        gemini_layout.addWidget(self.gemini_key_input)
        
        self.gemini_show_btn = QPushButton("👁")
        self.gemini_show_btn.setMaximumWidth(44)
        self.gemini_show_btn.setCheckable(True)
        self.gemini_show_btn.clicked.connect(self.toggle_gemini_visibility)
        self.gemini_show_btn.setStyleSheet("""
            QPushButton {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                background-color: transparent;
                font-size: 18px;
                color: #86868b;
                min-height: 20px;
            }
            QPushButton:hover {
                background-color: #e5e5ea;
                border-color: #1E6E5F;
            }
            QPushButton:checked {
                background-color: #1E6E5F;
                border-color: #1E6E5F;
                color: white;
            }
        """)
        gemini_layout.addWidget(self.gemini_show_btn)
        
        gemini_widget = QWidget()
        gemini_widget.setStyleSheet("background-color: transparent;")
        gemini_widget.setLayout(gemini_layout)
        
        # 創建Gemini API Key標籤
        gemini_label = QLabel("Google Gemini API Key:")
        gemini_label.setFont(QFont("SF Pro Text", 15, QFont.Bold))
        gemini_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(gemini_label, gemini_widget)
        
        # API 測試按鈕
        test_btn = QPushButton("測試 API 連接")
        test_btn.clicked.connect(self.test_api_connection)
        test_btn.setMinimumHeight(44)
        test_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 600;
                font-size: 17px;
                font-family: "SF Pro Text";
                padding: 12px 24px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        layout.addRow("", test_btn)
        
        parent_layout.addWidget(group)
    
    def create_model_settings_group(self, parent_layout):
        """創建AI模型設定組（管理config.yaml中的模型設定）"""
        group = QGroupBox("AI 模型設定")
        group.setFont(QFont("SF Pro Text", 20, QFont.Bold))
        group.setStyleSheet("""
            QGroupBox {
                font-weight: 600;
                border: none;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 20px;
                background-color: #f5f5f7;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 20px;
                top: 8px;
                padding: 0 8px;
                color: #1d1d1f;
                background-color: transparent;
            }
        """)
        layout = QFormLayout(group)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 28, 24, 24)
        
        # 從配置中獲取可用模型選項
        try:
            from core.config import ConfigManager
            config = ConfigManager()
            # 預設使用 OpenAI 模型選項
            model_options = config.get_available_models("openai")
        except Exception as e:
            print(f"載入模型選項時出錯: {e}")
            # 備用選項
            model_options = ["gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano"]
        
        combo_style = """
            QComboBox {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                padding: 12px 16px;
                font-size: 15px;
                font-family: "SF Pro Text";
                background-color: transparent;
                min-height: 20px;
                color: #1d1d1f;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QComboBox:hover {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: transparent;
                width: 24px;
                border-radius: 0 8px 8px 0;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #86868b;
                margin-right: 8px;
            }
        """
        
        # 品牌分析模型
        self.brand_analysis_model = QComboBox()
        self.brand_analysis_model.addItems(model_options)
        self.brand_analysis_model.setCurrentText("gpt-4.1-nano")  # 設定預設值
        self.brand_analysis_model.setStyleSheet(combo_style)
        
        # 創建品牌分析模型標籤
        brand_analysis_label = QLabel("品牌分析模型:")
        brand_analysis_label.setFont(QFont("SF Pro Text", 15, QFont.Bold))
        brand_analysis_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(brand_analysis_label, self.brand_analysis_model)
        
        # 內容生成模型
        self.content_generation_model = QComboBox()
        self.content_generation_model.addItems(model_options)
        self.content_generation_model.setCurrentText("gpt-4.1")  # 設定預設值
        self.content_generation_model.setStyleSheet(combo_style)
        
        # 創建內容生成模型標籤
        content_generation_label = QLabel("內容生成模型:")
        content_generation_label.setFont(QFont("SF Pro Text", 15, QFont.Bold))
        content_generation_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(content_generation_label, self.content_generation_model)
        
        parent_layout.addWidget(group)
    
    def create_system_settings_group(self, parent_layout):
        """創建系統設定組（簡化版）"""
        group = QGroupBox("系統設定")
        group.setFont(QFont("SF Pro Text", 20, QFont.Bold))
        group.setStyleSheet("""
            QGroupBox {
                font-weight: 600;
                border: none;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 20px;
                background-color: #f5f5f7;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 20px;
                top: 8px;
                padding: 0 8px;
                color: #1d1d1f;
                background-color: transparent;
            }
        """)
        layout = QFormLayout(group)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 28, 24, 24)
        
        # 資料庫路徑
        self.database_path = QLineEdit()
        self.database_path.setPlaceholderText("資料庫文件路徑")
        self.database_path.setText("threads_viral_db.sqlite")  # 設定預設值
        self.database_path.setStyleSheet("""
            QLineEdit {
                border: 1px solid #d2d2d7;
                border-radius: 8px;
                padding: 12px 16px;
                font-size: 15px;
                font-family: "SF Pro Text";
                background-color: transparent;
                color: #1d1d1f;
                min-height: 20px;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
                outline: none;
            }
            QLineEdit:hover {
                border-color: #1E6E5F;
            }
        """)
        
        # 創建資料庫路徑標籤
        database_path_label = QLabel("資料庫路徑:")
        database_path_label.setFont(QFont("SF Pro Text", 17, QFont.Bold))
        database_path_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        layout.addRow(database_path_label, self.database_path)
        
        # 自動保存設定
        self.auto_save = QCheckBox("自動保存設定變更")
        self.auto_save.setChecked(True)
        self.auto_save.setStyleSheet("""
            QCheckBox {
                font-size: 14px;
                font-family: "SF Pro Text";
                color: #1d1d1f;
                background-color: transparent;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:checked {
                background-color: #1E6E5F;
                border: 2px solid #1E6E5F;
                border-radius: 3px;
            }
            QCheckBox::indicator:unchecked {
                background-color: transparent;
                border: 1px solid #d2d2d7;
                border-radius: 3px;
            }
        """)
        layout.addRow("", self.auto_save)
        
        parent_layout.addWidget(group)
    
    def create_action_buttons(self, parent_layout):
        """創建操作按鈕 - Apple 風格"""
        button_container = QWidget()
        button_container.setStyleSheet("""
            QWidget {
                background-color: #f5f5f7;
                border-radius: 12px;
                border: 1px solid #e5e5ea;
            }
        """)
        
        button_layout = QHBoxLayout(button_container)
        button_layout.setSpacing(16)
        button_layout.setContentsMargins(24, 20, 24, 20)
        
        button_style = """
            QPushButton {
                border: none;
                border-radius: 8px;
                font-weight: 600;
                font-size: 17px;
                font-family: "SF Pro Text";
                padding: 12px 24px;
                min-height: 20px;
                min-width: 120px;
            }
        """
        
        # 保存設定按鈕 - 主要操作（使用 analysis_tab 配色）
        save_btn = QPushButton("保存設定")
        save_btn.clicked.connect(self.save_settings)
        save_btn.setStyleSheet(button_style + """
            QPushButton {
                background-color: #1E6E5F;
                color: white;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        
        # 重新載入按鈕 - 次要操作
        reload_btn = QPushButton("重新載入")
        reload_btn.clicked.connect(self.load_settings)
        reload_btn.setStyleSheet(button_style + """
            QPushButton {
                background-color: #f5f5f7;
                color: #1E6E5F;
                border: 1px solid #d2d2d7;
            }
            QPushButton:hover {
                background-color: #e5e5ea;
                border-color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #d2d2d7;
            }
        """)
        
        # 重置設定按鈕 - 危險操作
        reset_btn = QPushButton("重置")
        reset_btn.clicked.connect(self.reset_settings)
        reset_btn.setStyleSheet(button_style + """
            QPushButton {
                background-color: #ea4335;
                color: white;
            }
            QPushButton:hover {
                background-color: #f28b82;
            }
            QPushButton:pressed {
                background-color: #d33b2c;
            }
        """)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(reload_btn)
        button_layout.addWidget(reset_btn)
        button_layout.addStretch()
        
        parent_layout.addWidget(button_container)
    
    def create_config_status(self, parent_layout):
        """創建設定檔狀態顯示（簡化版）"""
        group = QGroupBox("設定檔狀態")
        group.setFont(QFont("SF Pro Text", 20, QFont.Bold))
        group.setStyleSheet("""
            QGroupBox {
                font-weight: 600;
                border: none;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 20px;
                background-color: #f5f5f7;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 20px;
                top: 8px;
                padding: 0 8px;
                color: #1d1d1f;
                background-color: transparent;
            }
        """)
        layout = QVBoxLayout(group)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 28, 24, 24)
        
        # .env 文件狀態
        env_container = QHBoxLayout()
        env_label = QLabel(".env 文件:")
        env_label.setFont(QFont("SF Pro Text", 14, QFont.Bold))
        env_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        env_label.setMinimumWidth(140)
        env_container.addWidget(env_label)
        
        self.env_status_label = QLabel()
        self.env_status_label.setFont(QFont("SF Pro Text", 13))
        self.env_status_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        env_container.addWidget(self.env_status_label)
        env_container.addStretch()
        
        env_widget = QWidget()
        env_widget.setStyleSheet("background-color: transparent;")
        env_widget.setLayout(env_container)
        layout.addWidget(env_widget)
        
        # config.yaml 文件狀態
        config_container = QHBoxLayout()
        config_label = QLabel("config.yaml:")
        config_label.setFont(QFont("SF Pro Text", 14, QFont.Bold))
        config_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        config_label.setMinimumWidth(140)
        config_container.addWidget(config_label)
        
        self.config_status_label = QLabel()
        self.config_status_label.setFont(QFont("SF Pro Text", 13))
        self.config_status_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        config_container.addWidget(self.config_status_label)
        config_container.addStretch()
        
        config_widget = QWidget()
        config_widget.setStyleSheet("background-color: transparent;")
        config_widget.setLayout(config_container)
        layout.addWidget(config_widget)
        
        # 當前 AI 提供商狀態
        ai_container = QHBoxLayout()
        ai_label = QLabel("當前 AI 提供商:")
        ai_label.setFont(QFont("SF Pro Text", 14, QFont.Bold))
        ai_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        ai_label.setMinimumWidth(140)
        ai_container.addWidget(ai_label)
        
        self.ai_status_label = QLabel()
        self.ai_status_label.setFont(QFont("SF Pro Text", 13))
        self.ai_status_label.setStyleSheet("color: #1d1d1f; background-color: transparent;")
        ai_container.addWidget(self.ai_status_label)
        ai_container.addStretch()
        
        ai_widget = QWidget()
        ai_widget.setStyleSheet("background-color: transparent;")
        ai_widget.setLayout(ai_container)
        layout.addWidget(ai_widget)
        
        self.update_config_status()
        
        parent_layout.addWidget(group)
    
    def toggle_openai_visibility(self):
        """切換OpenAI API Key的可見性"""
        if self.openai_show_btn.isChecked():
            self.openai_key_input.setEchoMode(QLineEdit.Normal)
            self.openai_show_btn.setText("🙈")
        else:
            self.openai_key_input.setEchoMode(QLineEdit.Password)
            self.openai_show_btn.setText("👁")
    
    def toggle_gemini_visibility(self):
        """切換Gemini API Key的可見性"""
        if self.gemini_show_btn.isChecked():
            self.gemini_key_input.setEchoMode(QLineEdit.Normal)
            self.gemini_show_btn.setText("🙈")
        else:
            self.gemini_key_input.setEchoMode(QLineEdit.Password)
            self.gemini_show_btn.setText("👁")
    
    def on_ai_provider_changed(self, provider_text):
        """當 AI 提供商發生變化時更新模型選項"""
        try:
            from core.config import ConfigManager
            config = ConfigManager()
            
            # 從配置中獲取可用模型列表
            available_models = config.get_available_models(provider_text.lower())
            
            if provider_text == "OpenAI":
                # 更新為 OpenAI 模型
                self.brand_analysis_model.clear()
                self.brand_analysis_model.addItems(available_models)
                self.brand_analysis_model.setCurrentText(config.get_brand_analysis_model())
                
                self.content_generation_model.clear()
                self.content_generation_model.addItems(available_models)
                self.content_generation_model.setCurrentText(config.get_content_generation_model())
                
            elif provider_text == "Gemini":
                # 更新為 Gemini 模型
                self.brand_analysis_model.clear()
                self.brand_analysis_model.addItems(available_models)
                self.brand_analysis_model.setCurrentText(config.get_gemini_brand_analysis_model())
                
                self.content_generation_model.clear()
                self.content_generation_model.addItems(available_models)
                self.content_generation_model.setCurrentText(config.get_gemini_content_generation_model())
                
        except Exception as e:
            print(f"更新模型選項時出錯: {e}")
            # 備用方案
            if provider_text == "OpenAI":
                models = ["gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano"]
                default_analysis = "gpt-4.1-nano"
                default_generation = "gpt-4.1"
            else:
                models = ["gemini-2.5-flash-preview-05-20", "gemini-2.5-pro-preview-06-05"]
                default_analysis = "gemini-2.5-flash-preview-05-20"
                default_generation = "gemini-2.5-flash-preview-05-20"
            
            self.brand_analysis_model.clear()
            self.brand_analysis_model.addItems(models)
            self.brand_analysis_model.setCurrentText(default_analysis)
            
            self.content_generation_model.clear()
            self.content_generation_model.addItems(models)
            self.content_generation_model.setCurrentText(default_generation)
    
    def load_settings(self):
        """載入設定（從.env和config.yaml）"""
        try:
            # 讀取.env文件（API Key）
            env_settings = self.read_env_file()
            if 'OPENAI_API_KEY' in env_settings:
                self.openai_key_input.setText(env_settings['OPENAI_API_KEY'])
            if 'GOOGLE_API_KEY' in env_settings:
                self.gemini_key_input.setText(env_settings['GOOGLE_API_KEY'])
            if 'AI_PROVIDER' in env_settings:
                provider = env_settings['AI_PROVIDER'].title()  # openai -> OpenAI
                if provider in ["Openai", "Gemini"]:
                    self.ai_provider_combo.setCurrentText(provider.title())
            
            # 讀取config.yaml文件（模型和其他設定）
            config_settings = self.read_config_file()
            
            if config_settings:
                # AI 提供商設定
                if 'ai_provider' in config_settings:
                    provider = config_settings['ai_provider'].title()
                    if provider in ["Openai", "Gemini"]:
                        self.ai_provider_combo.setCurrentText(provider.title())
                
                # 根據當前選擇的 AI 提供商載入對應的模型設定
                current_provider = self.ai_provider_combo.currentText()
                
                if current_provider == "OpenAI":
                    # OpenAI 模型設定
                    openai_config = config_settings.get('openai', {})
                    if 'brand_analysis_model' in openai_config:
                        model = openai_config['brand_analysis_model']
                        index = self.brand_analysis_model.findText(model)
                        if index >= 0:
                            self.brand_analysis_model.setCurrentIndex(index)
                    
                    if 'content_generation_model' in openai_config:
                        model = openai_config['content_generation_model']
                        index = self.content_generation_model.findText(model)
                        if index >= 0:
                            self.content_generation_model.setCurrentIndex(index)
                
                elif current_provider == "Gemini":
                    # Gemini 模型設定
                    gemini_config = config_settings.get('gemini', {})
                    if 'brand_analysis_model' in gemini_config:
                        model = gemini_config['brand_analysis_model']
                        index = self.brand_analysis_model.findText(model)
                        if index >= 0:
                            self.brand_analysis_model.setCurrentIndex(index)
                    
                    if 'content_generation_model' in gemini_config:
                        model = gemini_config['content_generation_model']
                        index = self.content_generation_model.findText(model)
                        if index >= 0:
                            self.content_generation_model.setCurrentIndex(index)
                
                # 系統設定
                if 'database_path' in config_settings:
                    self.database_path.setText(config_settings['database_path'])
            
            self.update_config_status()
            print("✅ 設定載入成功")
            
        except Exception as e:
            print(f"❌ 載入設定失敗: {e}")
            QMessageBox.warning(self, "載入失敗", f"無法載入設定：{e}")
    
    def read_env_file(self):
        """讀取.env文件"""
        settings = {}
        
        if not self.env_file_path.exists():
            return settings
        
        try:
            with open(self.env_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            key, value = line.split('=', 1)
                            settings[key.strip()] = value.strip()
            
        except Exception as e:
            print(f"讀取.env文件失敗: {e}")
        
        return settings
    
    def read_config_file(self):
        """讀取config.yaml文件"""
        if not self.config_file_path.exists():
            return {}
        
        try:
            with open(self.config_file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"讀取config.yaml文件失敗: {e}")
            return {}
    
    def save_settings(self):
        """保存設定（分別保存到.env和config.yaml）"""
        try:
            # 保存API Key到.env文件
            env_settings = {
                'AI_PROVIDER': self.ai_provider_combo.currentText().lower(),
                'OPENAI_API_KEY': self.openai_key_input.text().strip(),
                'GOOGLE_API_KEY': self.gemini_key_input.text().strip()
            }
            self.write_env_file(env_settings)
            
            # 保存其他設定到config.yaml
            self.save_config_file()
            
            # 更新環境變數
            for key, value in env_settings.items():
                if value:
                    os.environ[key] = value
            
            self.update_config_status()
            
            # 刷新 AI 客戶端以使用新設定
            try:
                from ai.ai_client_manager import ai_manager
                ai_manager.refresh_clients()
                print("🔄 AI 客戶端已刷新")
            except Exception as e:
                print(f"⚠️ 刷新 AI 客戶端時出現警告: {e}")
            
            self.settings_changed.emit()
            
            QMessageBox.information(self, "保存成功", "設定已成功保存")
            print("✅ 設定保存成功")
            
        except Exception as e:
            print(f"❌ 保存設定失敗: {e}")
            QMessageBox.critical(self, "保存失敗", f"無法保存設定：{e}")
    
    def write_env_file(self, settings):
        """寫入.env文件"""
        lines = [
            "# Thread 內容創作系統環境變數設定文件",
            "# AI API 設定",
            f"AI_PROVIDER={settings.get('AI_PROVIDER', 'openai')}",
            "",
            "# OpenAI API 設定",
            f"OPENAI_API_KEY={settings.get('OPENAI_API_KEY', '')}",
            "",
            "# Google Gemini API 設定", 
            f"GOOGLE_API_KEY={settings.get('GOOGLE_API_KEY', '')}"
        ]
        
        # 寫入文件
        with open(self.env_file_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def save_config_file(self):
        """保存設定到config.yaml文件"""
        try:
            # 讀取現有配置
            config = self.read_config_file()
            
            # 更新 AI 提供商設定
            config['ai_provider'] = self.ai_provider_combo.currentText().lower()
            
            # 根據選擇的 AI 提供商更新對應的模型設定
            current_provider = self.ai_provider_combo.currentText()
            
            if current_provider == "OpenAI":
                # 更新 OpenAI 模型設定
                if 'openai' not in config:
                    config['openai'] = {}
                config['openai']['brand_analysis_model'] = self.brand_analysis_model.currentText()
                config['openai']['content_generation_model'] = self.content_generation_model.currentText()
            
            elif current_provider == "Gemini":
                # 更新 Gemini 模型設定
                if 'gemini' not in config:
                    config['gemini'] = {}
                config['gemini']['brand_analysis_model'] = self.brand_analysis_model.currentText()
                config['gemini']['content_generation_model'] = self.content_generation_model.currentText()
            
            # 更新系統設定
            config['database_path'] = self.database_path.text().strip() or 'threads_viral_db.sqlite'
            
            # 寫入文件
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            
        except Exception as e:
            print(f"保存config.yaml失敗: {e}")
            raise
    
    def reset_settings(self):
        """重置設定為預設值"""
        reply = QMessageBox.question(
            self, "確認重置", 
            "確定要重置所有設定為預設值嗎？這將清空當前的所有設定。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 重置為預設值
            self.ai_provider_combo.setCurrentText("OpenAI")
            self.openai_key_input.clear()
            self.gemini_key_input.clear()
            self.brand_analysis_model.setCurrentText("gpt-4.1-nano")
            self.content_generation_model.setCurrentText("gpt-4.1")
            self.database_path.setText("threads_viral_db.sqlite")
            self.auto_save.setChecked(True)
            
            # 確保模型選項與提供商匹配
            self.on_ai_provider_changed("OpenAI")
            
            print("🔄 設定已重置為預設值")
    
    def test_api_connection(self):
        """測試API連接"""
        current_provider = self.ai_provider_combo.currentText()
        
        # 檢查對應的 API Key
        if current_provider == "OpenAI":
            api_key = self.openai_key_input.text().strip()
            if not api_key:
                QMessageBox.warning(self, "API Key缺失", "請先輸入 OpenAI API Key")
                return
        elif current_provider == "Gemini":
            api_key = self.gemini_key_input.text().strip()
            if not api_key:
                QMessageBox.warning(self, "API Key缺失", "請先輸入 Google Gemini API Key")
                return
        
        try:
            # 先保存當前設定以便測試
            self.save_settings()
            
            # 使用 AI 客戶端管理器進行測試
            from ai.ai_client_manager import ai_manager
            
            # 刷新客戶端以使用最新設定
            ai_manager.refresh_clients()
            
            # 進行 API 連接測試
            test_result = ai_manager.test_api_connection()
            
            if test_result['success']:
                QMessageBox.information(
                    self, "測試成功", 
                    f"✅ {test_result['message']}\n\n"
                    f"提供商: {test_result['provider'].title()}\n"
                    f"使用模型: {test_result.get('model', 'N/A')}\n"
                    f"回應: {test_result.get('response', 'N/A')[:50]}..."
                )
                print(f"🧪 {current_provider} API 測試成功")
            else:
                QMessageBox.critical(
                    self, "測試失敗", 
                    f"❌ {test_result['message']}\n\n錯誤詳情: {test_result.get('error', 'N/A')}"
                )
                print(f"❌ {current_provider} API 測試失敗: {test_result.get('error', 'N/A')}")
            
        except Exception as e:
            QMessageBox.critical(self, "測試失敗", f"API 連接測試失敗：{e}")
            print(f"❌ API 測試失敗: {e}")
    
    def update_config_status(self):
        """更新設定檔狀態"""
        # .env 文件狀態
        if self.env_file_path.exists():
            file_size = self.env_file_path.stat().st_size
            self.env_status_label.setText(f"✅ 文件存在 ({file_size} bytes)")
            self.env_status_label.setStyleSheet("color: #27AE60; font-weight: bold;")
        else:
            self.env_status_label.setText("❌ 文件不存在 (將在保存時創建)")
            self.env_status_label.setStyleSheet("color: #E74C3C; font-weight: bold;")
        
        # config.yaml 文件狀態
        if self.config_file_path.exists():
            file_size = self.config_file_path.stat().st_size
            self.config_status_label.setText(f"✅ 文件存在 ({file_size} bytes)")
            self.config_status_label.setStyleSheet("color: #27AE60; font-weight: bold;")
        else:
            self.config_status_label.setText("❌ 文件不存在 (將在保存時創建)")
            self.config_status_label.setStyleSheet("color: #E74C3C; font-weight: bold;")
        
        # 當前 AI 提供商狀態
        try:
            from ai.ai_client_manager import ai_manager
            current_provider = ai_manager.get_current_provider()
            provider_display = current_provider.title()
            
            # 檢查對應的 API Key 是否已設定
            if current_provider == "openai" and self.openai_key_input.text().strip():
                self.ai_status_label.setText(f"🤖 {provider_display} (已設定 API Key)")
                self.ai_status_label.setStyleSheet("color: #27AE60; font-weight: bold;")
            elif current_provider == "gemini" and self.gemini_key_input.text().strip():
                self.ai_status_label.setText(f"🤖 {provider_display} (已設定 API Key)")
                self.ai_status_label.setStyleSheet("color: #27AE60; font-weight: bold;")
            else:
                self.ai_status_label.setText(f"🤖 {provider_display} (未設定 API Key)")
                self.ai_status_label.setStyleSheet("color: #E74C3C; font-weight: bold;")
                
        except Exception as e:
            self.ai_status_label.setText(f"❌ 無法取得 AI 提供商狀態")
            self.ai_status_label.setStyleSheet("color: #E74C3C; font-weight: bold;")
    
    def get_current_settings(self):
        """獲取當前設定（供其他模組使用）"""
        return {
            'ai_provider': self.ai_provider_combo.currentText().lower(),
            'openai_api_key': self.openai_key_input.text().strip(),
            'google_api_key': self.gemini_key_input.text().strip(),
            'brand_analysis_model': self.brand_analysis_model.currentText(),
            'content_generation_model': self.content_generation_model.currentText(),
            'database_path': self.database_path.text().strip(),
            'auto_save': self.auto_save.isChecked()
        } 