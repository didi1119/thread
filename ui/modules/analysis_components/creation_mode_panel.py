# 常數配置
DEFAULT_CREATION_WIDTH = 400

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QTextEdit, QLabel, QComboBox, QCheckBox, QSplitter,
                            QScrollArea, QFrame, QLineEdit, QSpinBox, QGroupBox,
                            QTabWidget, QListWidget, QListWidgetItem, QMessageBox,
                            QProgressBar, QDialog, QDialogButtonBox, QFormLayout,
                            QRadioButton, QButtonGroup, QApplication, QSizePolicy)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QPoint
from PyQt5.QtGui import QFont, QPixmap, QIcon
import json
import datetime
import traceback
import asyncio
from typing import Dict, Any

from ai.creation_prompt_manager import get_creation_prompt_manager


class AIGenerationThread(QThread):
    """AI生成內容的執行緒"""
    finished = pyqtSignal(dict)  # 生成完成信號 (結果字典)
    error = pyqtSignal(str)      # 錯誤信號
    progress = pyqtSignal(str)   # 進度信號
    
    def __init__(self, original_content, style, tone, length, 
                 use_brand_tone=False, brand_info=None, additional_requirements="", generation_count=1):
        super().__init__()
        self.original_content = original_content
        self.style = style
        self.tone = tone
        self.length = length
        self.use_brand_tone = use_brand_tone
        self.brand_info = brand_info
        self.additional_requirements = additional_requirements
        self.generation_count = generation_count
        
    def run(self):
        """執行AI內容生成 - 支援一次性批量生成"""
        try:
            self.progress.emit("🔄 初始化AI管理器...")
            
            # 使用AI管理器生成內容
            manager = get_creation_prompt_manager()
            
            self.progress.emit(f"🔄 正在拆解重構 {self.generation_count} 篇內容...")
            
            # 生成提示詞
            messages = manager.generate_content_prompt(
                original_content=self.original_content,
                style=self.style,
                tone=self.tone,
                length=self.length,
                use_brand_tone=self.use_brand_tone,
                brand_info=self.brand_info,
                additional_requirements=self.additional_requirements,
                generation_count=self.generation_count
            )
            
            # 調用AI客戶端
            if manager.client:
                response = manager.client.chat_completion(
                    messages=messages,
                    is_content_generation=True,  # 標記為內容生成任務
                    temperature=0.7,
                    max_tokens=500 * self.generation_count  # 根據生成數量調整max_tokens
                )
                
                content = response["content"].strip()
                
                # 如果生成數量大於1，嘗試分割內容
                if self.generation_count > 1:
                    # 優先使用明確的分隔線標記
                    if "---分隔線---" in content:
                        parts = content.split("---分隔線---")
                        generated_contents = []
                        for part in parts:
                            cleaned_part = part.strip()
                            if cleaned_part and len(cleaned_part) > 10:  # 過濾掉太短的內容
                                generated_contents.append(cleaned_part)
                        
                        # 確保不超過要求的數量
                        if len(generated_contents) > self.generation_count:
                            generated_contents = generated_contents[:self.generation_count]
                    else:
                        # 回退到其他分隔符
                        import re
                        
                        # 可能的分隔符：數字標號、連字符、空行等
                        split_patterns = [
                            r'\n\d+[.)]\s*',  # 1. 2. 3. 或 1) 2) 3)
                            r'\n[-*]\s*',     # - 或 *
                            r'\n\n+',         # 雙換行或更多
                            r'\n---+\n',      # 分隔線
                            r'\n第[一二三四五]篇[：:]\s*'  # 中文標號
                        ]
                        
                        generated_contents = []
                        content_split = False
                        
                        for pattern in split_patterns:
                            parts = re.split(pattern, content)
                            if len(parts) >= self.generation_count:
                                # 清理每個部分
                                generated_contents = []
                                for part in parts:
                                    cleaned_part = part.strip()
                                    if cleaned_part and len(cleaned_part) > 10:  # 過濾掉太短的內容
                                        generated_contents.append(cleaned_part)
                                    if len(generated_contents) >= self.generation_count:
                                        break
                                
                                if len(generated_contents) >= self.generation_count:
                                    generated_contents = generated_contents[:self.generation_count]
                                    content_split = True
                                    break
                        
                        # 如果所有分割方法都失敗，就當作單篇內容處理
                        if not content_split or not generated_contents:
                            generated_contents = [content]
                else:
                    generated_contents = [content]
                
            else:
                raise Exception("AI客戶端未初始化")
            
            if not generated_contents:
                raise Exception("沒有成功生成任何內容")
            
            # 構建結果
            result = {
                "success": True,
                "contents": generated_contents,
                "metadata": {
                    "style": self.style,
                    "tone": self.tone,
                    "length": self.length,
                    "use_brand_tone": self.use_brand_tone,
                    "brand_info": self.brand_info,
                    "additional_requirements": self.additional_requirements,
                    "generation_count": len(generated_contents),
                    "original_generation_count": self.generation_count,
                    "created_at": datetime.datetime.now().isoformat()
                }
            }
            
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(f"AI拆解重構時出錯: {str(e)}")


class CreationModePanel(QWidget):
    """二創模式面板 - 右側滑出區域"""
    
    # 信號定義
    save_draft = pyqtSignal(str, dict)      # 儲存草稿信號 (內容, 元數據)
    save_to_database = pyqtSignal(str, dict) # 存入資料庫信號
    content_generated = pyqtSignal(str)      # 內容生成完成信號
    
    def __init__(self, parent=None, db_manager=None, brand_manager=None):
        super().__init__(parent)
        self.parent_tab = parent
        self.db_manager = db_manager
        self.brand_manager = brand_manager
        
        # 數據存儲
        self.current_post_data = {}
        self.drafts_storage = {}  # 儲存草稿
        self.generated_contents = []  # 儲存生成的內容卡片數據
        
        # AI生成執行緒
        self.ai_thread = None
        
        # 載入AI管理器
        try:
            from ai.creation_prompt_manager import get_creation_prompt_manager
            self.creation_manager = get_creation_prompt_manager()
        except Exception as e:
            print(f"無法載入AI管理器: {e}")
            self.creation_manager = None
        
        # UI組件（延遲初始化）
        self.style_selector = None
        self.tone_selector = None
        self.length_selector = None
        self.brand_tone_checkbox = None
        self.supplement_input = None
        self.content_editor = None
        self.word_count_label = None
        self.generate_btn = None
        self.progress_label = None
        self.content_cards_layout = None  # 新增：內容卡片佈局
        self.content_scroll_area = None  # 新增：內容卡片滾動區域
        self.generation_count_spin = None  # 新增：生成數量選擇器
        self.main_scroll_area = None  # 新增：主滾動區域引用
        
        self.setup_ui()
        self.load_saved_settings()
        
    def setup_ui(self):
        """設置UI界面 - Apple風格極簡設計"""
        self.setFixedWidth(DEFAULT_CREATION_WIDTH)
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                border-left: 1px solid #e8eaed;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 頂部標題區域
        header = self.create_header_section()
        layout.addWidget(header)
        
        # 主要內容區域（可滾動）
        self.main_scroll_area = QScrollArea()  # 保存滾動區域引用
        self.main_scroll_area.setWidgetResizable(True)
        self.main_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.main_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.main_scroll_area.setStyleSheet("""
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
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # AI生成設定區域
        ai_settings = self.create_ai_settings_section()
        content_layout.addWidget(ai_settings)
        
        # 編輯器區域
        self.editor_section = self.create_editor_section()  # 保存編輯器區域引用
        content_layout.addWidget(self.editor_section)
        
        # 底部操作區域
        actions_section = self.create_actions_section()
        content_layout.addWidget(actions_section)
        
        # 草稿管理區域
        drafts_section = self.create_drafts_section()
        content_layout.addWidget(drafts_section)
        
        self.main_scroll_area.setWidget(content_widget)
        layout.addWidget(self.main_scroll_area, 1)
        
    def create_header_section(self):
        """創建頂部標題區域"""
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 標題
        title = QLabel("✨ 內容重寫")
        title.setStyleSheet("""
            QLabel {
                color: #1E6E5F;
                font-size: 18px;
                font-weight: 600;
                margin: 0;
            }
        """)
        layout.addWidget(title)
        
        layout.addStretch()
        
        # 關閉按鈕
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setStyleSheet("""
            QPushButton {
                border: none;
                border-radius: 16px;
                background-color: #f8f9fa;
                color: #5f6368;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ea4335;
                color: white;
            }
        """)
        close_btn.clicked.connect(self.close_creation_mode)
        layout.addWidget(close_btn)
        
        return header
        
    def create_ai_settings_section(self):
        """創建AI設定區域"""
        group = QGroupBox("🤖 AI 生成設定")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: 600;
                color: #3c4043;
                border: 1px solid #e8eaed;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
                background-color: white;
            }
        """)
        
        layout = QVBoxLayout(group)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 20, 16, 16)
        
        # 獲取可用的創作風格、語氣和長度
        manager = get_creation_prompt_manager()
        
        # 創作提示選擇
        style_layout = QVBoxLayout()
        style_label = QLabel("創作提示")
        style_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; margin-bottom: 4px;")
        style_layout.addWidget(style_label)
        
        self.style_selector = QComboBox()
        styles = manager.get_available_styles()
        for style in styles:
            description = manager.get_style_description(style)
            self.style_selector.addItem(f"{style} - {description}", style)
        self.style_selector.setStyleSheet(self.get_combo_style())
        # 連接風格改變信號
        self.style_selector.currentTextChanged.connect(self.on_style_changed)
        style_layout.addWidget(self.style_selector)
        layout.addLayout(style_layout)
        
        # 語氣選擇
        tone_layout = QVBoxLayout()
        tone_label = QLabel("語氣風格")
        tone_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; margin-bottom: 4px;")
        tone_layout.addWidget(tone_label)
        
        self.tone_selector = QComboBox()
        tones = manager.get_available_tones()
        for tone in tones:
            description = manager.get_tone_description(tone)
            self.tone_selector.addItem(f"{tone} - {description}", tone)
        # 設置預設為"不限"
        for i in range(self.tone_selector.count()):
            if "不限" in self.tone_selector.itemText(i):
                self.tone_selector.setCurrentIndex(i)
                break
        self.tone_selector.setStyleSheet(self.get_combo_style())
        tone_layout.addWidget(self.tone_selector)
        layout.addLayout(tone_layout)
        
        # 內容長度選擇
        length_layout = QVBoxLayout()
        length_label = QLabel("內容長度")
        length_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; margin-bottom: 4px;")
        length_layout.addWidget(length_label)
        
        self.length_selector = QComboBox()
        lengths = manager.get_available_lengths()
        for length in lengths:
            description = manager.get_length_description(length)
            self.length_selector.addItem(f"{length} - {description}", length)
        # 設置預設為"不限"
        for i in range(self.length_selector.count()):
            if "不限" in self.length_selector.itemText(i):
                self.length_selector.setCurrentIndex(i)
                break
        self.length_selector.setStyleSheet(self.get_combo_style())
        length_layout.addWidget(self.length_selector)
        layout.addLayout(length_layout)
        
        # 品牌調性選項
        self.brand_tone_checkbox = QCheckBox("使用品牌調性")
        self.brand_tone_checkbox.setStyleSheet("""
            QCheckBox {
                color: #5f6368;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 2px solid #dadce0;
            }
            QCheckBox::indicator:checked {
                background-color: #1a73e8;
                border-color: #1a73e8;
            }
        """)
        layout.addWidget(self.brand_tone_checkbox)
        
        # 補充指令
        supplement_layout = QVBoxLayout()
        supplement_label = QLabel("補充指令")
        supplement_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; margin-bottom: 4px;")
        supplement_layout.addWidget(supplement_label)
        
        self.supplement_input = QTextEdit()
        self.supplement_input.setPlaceholderText("可輸入特殊要求或風格調整...")
        self.supplement_input.setMinimumHeight(40)  # 最小高度
        self.supplement_input.setMaximumHeight(120)  # 最大高度
        
        # 設置自適應高度
        def auto_resize_supplement():
            # 計算內容需要的高度
            doc = self.supplement_input.document()
            height = doc.size().height() + 20  # 加上padding
            height = max(40, min(120, int(height)))  # 限制在40-120px之間
            self.supplement_input.setFixedHeight(height)
        
        self.supplement_input.textChanged.connect(auto_resize_supplement)
        
        self.supplement_input.setStyleSheet("""
            QTextEdit {
                border: 1px solid #dadce0;
                border-radius: 4px;
                padding: 8px 12px;
                font-size: 13px;
                color: #3c4043;
                line-height: 1.4;
            }
            QTextEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
        """)
        supplement_layout.addWidget(self.supplement_input)
        layout.addLayout(supplement_layout)
        
        # 生成數量選擇
        count_layout = QHBoxLayout()
        count_label = QLabel("生成數量:")
        count_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500;")
        count_layout.addWidget(count_label)
        
        self.generation_count_spin = QSpinBox()
        self.generation_count_spin.setRange(1, 15)  # 更新為1-15篇
        self.generation_count_spin.setValue(10)  # 預設10篇
        self.generation_count_spin.setFixedWidth(80)
        self.generation_count_spin.setStyleSheet("""
            QSpinBox {
                padding: 4px 8px;
                border: 1px solid #dadce0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
            }
            QSpinBox:focus {
                border-color: #1a73e8;
            }
        """)
        count_layout.addWidget(self.generation_count_spin)
        count_layout.addStretch()
        layout.addLayout(count_layout)
        
        # 按鈕區域
        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)
        
        # 顯示提示詞按鈕
        show_prompt_btn = QPushButton("📋 顯示提示詞")
        show_prompt_btn.setStyleSheet(self.get_small_button_style())
        show_prompt_btn.clicked.connect(self.show_generation_prompt)
        button_layout.addWidget(show_prompt_btn)
        
        # 生成按鈕 - 動態更新文字
        self.generate_btn = QPushButton("🤖 AI 生成內容")
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a73e8;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
            QPushButton:pressed {
                background-color: #0d47a1;
            }
            QPushButton:disabled {
                background-color: #dadce0;
                color: #5f6368;
            }
        """)
        self.generate_btn.clicked.connect(self.generate_ai_content)
        button_layout.addWidget(self.generate_btn)
        
        layout.addLayout(button_layout)
        
        # 進度標籤
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("""
            QLabel {
                color: #1a73e8;
                font-size: 12px;
                font-style: italic;
                padding: 4px 0;
            }
        """)
        self.progress_label.setVisible(False)
        layout.addWidget(self.progress_label)
        
        return group
        
    def create_editor_section(self):
        """創建內容編輯區域 - 修改以支持多卡片"""
        group = QGroupBox("✏️ 內容編輯")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: 600;
                color: #3c4043;
                border: 1px solid #e8eaed;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
                background-color: white;
            }
        """)
        
        layout = QVBoxLayout(group)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 20, 16, 16)
        
        # 編輯器工具列
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(8)
        
        # 貼入原文按鈕
        paste_btn = QPushButton("📄 貼入原文")
        paste_btn.setStyleSheet(self.get_small_button_style())
        paste_btn.clicked.connect(self.paste_original_content)
        toolbar_layout.addWidget(paste_btn)
        
        # 清空編輯器按鈕
        clear_btn = QPushButton("🗑️ 清空")
        clear_btn.setStyleSheet(self.get_small_button_style())
        clear_btn.clicked.connect(self.clear_editor)
        toolbar_layout.addWidget(clear_btn)
        
        # 複製按鈕
        copy_btn = QPushButton("📄 複製")
        copy_btn.setStyleSheet(self.get_small_button_style())
        copy_btn.clicked.connect(self.copy_content_to_clipboard)
        toolbar_layout.addWidget(copy_btn)
        
        toolbar_layout.addStretch()
        
        # 字數統計
        self.word_count_label = QLabel("0 字")
        self.word_count_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 12px;
                font-weight: 500;
                padding: 4px 8px;
                background-color: #f8f9fa;
                border-radius: 4px;
            }
        """)
        toolbar_layout.addWidget(self.word_count_label)
        
        layout.addLayout(toolbar_layout)
        
        # 文本編輯器 - 高度自適應
        self.content_editor = QTextEdit()
        self.content_editor.setMinimumHeight(120)  # 設置最小高度
        self.content_editor.setPlaceholderText("請輸入或生成內容...")
        self.content_editor.setStyleSheet("""
            QTextEdit {
                border: 1px solid #dadce0;
                border-radius: 4px;
                padding: 12px;
                font-size: 14px;
                line-height: 1.5;
                color: #3c4043;
                background-color: white;
            }
            QTextEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
        """)
        self.content_editor.textChanged.connect(self.update_word_count)
        self.content_editor.textChanged.connect(self.adjust_editor_height)
        layout.addWidget(self.content_editor)
        
        # 生成內容卡片區域
        self.create_content_cards_section(layout)
        
        return group
        
    def create_content_cards_section(self, parent_layout):
        """創建生成內容卡片區域"""
        # 卡片區域標題
        cards_header_layout = QHBoxLayout()
        cards_label = QLabel("📄 生成內容")
        cards_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 600;
                margin: 8px 0 4px 0;
            }
        """)
        cards_header_layout.addWidget(cards_label)
        
        cards_header_layout.addStretch()
        
        # 內容數量統計
        self.content_count_label = QLabel("0 篇")
        self.content_count_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 12px;
                background-color: #f8f9fa;
                padding: 4px 8px;
                border-radius: 3px;
                font-weight: 500;
            }
        """)
        cards_header_layout.addWidget(self.content_count_label)
        
        parent_layout.addLayout(cards_header_layout)
        
        # 內容卡片容器 - 移除滾動區域，直接使用佈局
        self.content_container = QWidget()
        self.content_cards_layout = QVBoxLayout(self.content_container)
        self.content_cards_layout.setSpacing(12)  # 增加卡片間距
        self.content_cards_layout.setContentsMargins(4, 4, 4, 4)
        self.content_cards_layout.addStretch()
        
        # 設置容器樣式
        self.content_container.setStyleSheet("""
            QWidget {
                background-color: #fafafa;
                border: 1px solid #dadce0;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        
        parent_layout.addWidget(self.content_container)
        
        # 不再設置固定高度，讓內容自適應

    def create_actions_section(self):
        """創建底部操作區域 - 修改標記為四選一，包含我的最愛"""
        group = QGroupBox("💾 內容管理")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: 600;
                color: #3c4043;
                border: 1px solid #e8eaed;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
                background-color: white;
            }
        """)
        
        layout = QVBoxLayout(group)
        layout.setSpacing(16)
        layout.setContentsMargins(16, 20, 16, 16)
        
        # 內容標記 - 改為四選一模式（新增我的最愛）
        mark_layout = QVBoxLayout()
        mark_label = QLabel("內容標記")
        mark_label.setStyleSheet("color: #5f6368; font-size: 13px; font-weight: 500; margin-bottom: 8px;")
        mark_layout.addWidget(mark_label)
        
        # 創建單選按鈕組
        self.mark_button_group = QButtonGroup()
        
        mark_options_layout = QVBoxLayout()  # 改為垂直佈局避免文字被切掉
        mark_options_layout.setSpacing(8)
        
        # 可發文選項
        self.publishable_radio = QRadioButton("可發文")
        self.publishable_radio.setMinimumWidth(120)  # 設置最小寬度
        self.publishable_radio.setStyleSheet("""
            QRadioButton {
                color: #5f6368;
                font-size: 13px;
                spacing: 8px;
                padding: 4px 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
                border: 2px solid #dadce0;
            }
            QRadioButton::indicator:checked {
                background-color: #34a853;
                border-color: #34a853;
            }
            QRadioButton::indicator:checked:after {
                content: '';
                width: 6px;
                height: 6px;
                border-radius: 3px;
                background-color: white;
                position: absolute;
                top: 3px;
                left: 3px;
            }
        """)
        self.mark_button_group.addButton(self.publishable_radio, 1)
        mark_options_layout.addWidget(self.publishable_radio)
        
        # 待審核選項
        self.review_radio = QRadioButton("待審核")
        self.review_radio.setMinimumWidth(120)  # 設置最小寬度
        self.review_radio.setStyleSheet("""
            QRadioButton {
                color: #5f6368;
                font-size: 13px;
                spacing: 8px;
                padding: 4px 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
                border: 2px solid #dadce0;
            }
            QRadioButton::indicator:checked {
                background-color: #fbbc04;
                border-color: #fbbc04;
            }
            QRadioButton::indicator:checked:after {
                content: '';
                width: 6px;
                height: 6px;
                border-radius: 3px;
                background-color: white;
                position: absolute;
                top: 3px;
                left: 3px;
            }
        """)
        self.mark_button_group.addButton(self.review_radio, 2)
        mark_options_layout.addWidget(self.review_radio)
        
        # 草稿選項
        self.draft_radio = QRadioButton("草稿")
        self.draft_radio.setMinimumWidth(120)  # 設置最小寬度
        self.draft_radio.setStyleSheet("""
            QRadioButton {
                color: #5f6368;
                font-size: 13px;
                spacing: 8px;
                padding: 4px 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
                border: 2px solid #dadce0;
            }
            QRadioButton::indicator:checked {
                background-color: #ff9800;
                border-color: #ff9800;
            }
            QRadioButton::indicator:checked:after {
                content: '';
                width: 6px;
                height: 6px;
                border-radius: 3px;
                background-color: white;
                position: absolute;
                top: 3px;
                left: 3px;
            }
        """)
        self.mark_button_group.addButton(self.draft_radio, 3)
        mark_options_layout.addWidget(self.draft_radio)
        
        # 我的最愛選項 - 新增
        self.favorite_radio = QRadioButton("我的最愛")
        self.favorite_radio.setMinimumWidth(120)  # 設置最小寬度
        self.favorite_radio.setStyleSheet("""
            QRadioButton {
                color: #5f6368;
                font-size: 13px;
                spacing: 8px;
                padding: 4px 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
                border: 2px solid #dadce0;
            }
            QRadioButton::indicator:checked {
                background-color: #e91e63;
                border-color: #e91e63;
            }
            QRadioButton::indicator:checked:after {
                content: '';
                width: 6px;
                height: 6px;
                border-radius: 3px;
                background-color: white;
                position: absolute;
                top: 3px;
                left: 3px;
            }
        """)
        self.mark_button_group.addButton(self.favorite_radio, 4)
        mark_options_layout.addWidget(self.favorite_radio)
        
        # 預設選擇草稿
        self.draft_radio.setChecked(True)
        
        mark_layout.addLayout(mark_options_layout)
        layout.addLayout(mark_layout)
        
        # 操作按鈕
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        # 儲存草稿按鈕
        save_draft_btn = QPushButton("💾 儲存草稿")
        save_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #dadce0;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                color: #5f6368;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #1a73e8;
                color: #1a73e8;
            }
        """)
        save_draft_btn.clicked.connect(self.save_as_draft)
        button_layout.addWidget(save_draft_btn)
        
        # 送入資料庫按鈕
        save_db_btn = QPushButton("🗄️ 送入資料庫")
        save_db_btn.setStyleSheet("""
            QPushButton {
                background-color: #34a853;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #137333;
            }
            QPushButton:pressed {
                background-color: #0d652d;
            }
        """)
        save_db_btn.clicked.connect(self.save_to_db)
        button_layout.addWidget(save_db_btn)
        
        layout.addLayout(button_layout)
        
        return group
        
    def create_drafts_section(self):
        """創建草稿管理區域"""
        section = QGroupBox("草稿管理")
        section.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: 600;
                color: #3c4043;
                border: 1px solid #e8eaed;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px 0 8px;
                background-color: white;
            }
        """)
        
        layout = QVBoxLayout(section)
        layout.setSpacing(8)
        
        # 草稿列表
        self.drafts_list = QListWidget()
        self.drafts_list.setMaximumHeight(120)
        self.drafts_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #e8eaed;
                border-radius: 6px;
                background-color: #fafafa;
                font-size: 12px;
                alternate-background-color: white;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f1f3f4;
            }
            QListWidget::item:selected {
                background-color: #1E6E5F;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #f1f3f4;
            }
        """)
        self.drafts_list.itemDoubleClicked.connect(self.load_draft)
        layout.addWidget(self.drafts_list)
        
        # 草稿操作按鈕
        drafts_buttons = QHBoxLayout()
        
        load_draft_btn = QPushButton("載入")
        load_draft_btn.setStyleSheet(self.get_small_button_style())
        load_draft_btn.clicked.connect(self.load_selected_draft)
        drafts_buttons.addWidget(load_draft_btn)
        
        delete_draft_btn = QPushButton("刪除")
        delete_draft_btn.setStyleSheet(self.get_small_button_style())
        delete_draft_btn.clicked.connect(self.delete_selected_draft)
        drafts_buttons.addWidget(delete_draft_btn)
        
        drafts_buttons.addStretch()
        
        layout.addLayout(drafts_buttons)
        
        return section
        
    def get_combo_style(self):
        """獲取下拉選單樣式"""
        return """
            QComboBox {
                padding: 6px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 6px;
                font-size: 12px;
                background-color: white;
                min-width: 80px;
            }
            QComboBox:focus {
                border-color: #1E6E5F;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #F8F9FA;
                width: 20px;
                border-radius: 3px;
            }
        """
        
    def get_small_button_style(self):
        """獲取小按鈕樣式"""
        return """
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                padding: 6px 12px;
                font-size: 11px;
                font-weight: 500;
                color: #5f6368;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """
        
    def load_post_content(self, post_data):
        """載入爆文內容到二創區域"""
        self.current_post_data = post_data
        
        # 檢查是否已有該爆文的草稿
        post_key = f"{post_data.get('username', '')}_{post_data.get('like_count', 0)}"
        if post_key in self.drafts_storage:
            # 如果有草稿，詢問是否載入
            reply = QMessageBox.question(
                self, "發現草稿", 
                f"發現此爆文的草稿，是否載入？\n\n草稿預覽：{self.drafts_storage[post_key]['content'][:50]}...",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.load_draft_data(self.drafts_storage[post_key])
        
        self.update_drafts_list()
        
    def generate_ai_content(self):
        """AI生成內容 - 支援批量生成"""
        if not self.current_post_data:
            QMessageBox.warning(self, "警告", "請先選擇一篇爆文")
            return
            
        # 獲取設定
        try:
            original_content = self.current_post_data.get('text', '')
            style = self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0]
            tone = self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0]
            length = self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0]
            use_brand_tone = self.brand_tone_checkbox.isChecked()
            additional_requirements = self.supplement_input.toPlainText().strip()
            generation_count = self.generation_count_spin.value()
            
            if not original_content:
                QMessageBox.warning(self, "警告", "爆文內容為空")
                return
            
            # 獲取品牌資訊
            brand_info = None
            if use_brand_tone and hasattr(self, 'brand_manager') and self.brand_manager:
                try:
                    current_brand = self.parent().brand_selector.currentData()
                    if current_brand and current_brand != "none":
                        brand_data = self.brand_manager.get_brand_data(current_brand)
                        if brand_data:
                            brand_info = f"品牌名稱：{brand_data.get('display_name', '')}\n品牌調性：{brand_data.get('tone_description', '')}"
                except:
                    brand_info = "請參考品牌調性特色進行創作"
            
            # 停用按鈕避免重複點擊
            self.generate_btn.setEnabled(False)
            
            # 根據風格設置不同的按鈕文字和進度提示
            if style == "拆解重構":
                self.generate_btn.setText("🔄 拆解重構中...")
                progress_text = f"🔄 正在拆解重構 {generation_count} 篇內容..."
            elif style == "十式重構包":
                self.generate_btn.setText("🎯 重構包生成中...")
                progress_text = "🎯 正在生成十式重構包（10種風格）..."
            else:
                self.generate_btn.setText("🤖 生成中...")
                progress_text = f"🤖 正在生成 {generation_count} 篇內容..."
            
            # 顯示進度
            self.progress_label.setText(progress_text)
            self.progress_label.setVisible(True)
            
            # 創建並啟動AI生成執行緒
            self.ai_thread = AIGenerationThread(
                original_content=original_content,
                style=style,
                tone=tone,
                length=length,
                use_brand_tone=use_brand_tone,
                brand_info=brand_info,
                additional_requirements=additional_requirements,
                generation_count=generation_count
            )
            
            # 連接信號
            self.ai_thread.finished.connect(self.on_ai_generation_finished)
            self.ai_thread.error.connect(self.on_ai_generation_error)
            self.ai_thread.progress.connect(self.on_ai_generation_progress)
            
            # 啟動執行緒
            self.ai_thread.start()
            
        except Exception as e:
            self.generate_btn.setEnabled(True)
            # 恢復按鈕文字
            current_style = self.style_selector.currentData()
            if current_style == "拆解重構":
                self.generate_btn.setText("🔄 拆解重構內容")
            elif current_style == "十式重構包":
                self.generate_btn.setText("🎯 生成十式重構包")
            else:
                self.generate_btn.setText("🤖 AI 生成內容")
            self.progress_label.setVisible(False)
            QMessageBox.critical(self, "錯誤", f"啟動AI生成時出錯：{str(e)}")

    def on_ai_generation_finished(self, result):
        """AI拆解重構完成 - 修改以支持多篇內容"""
        try:
            # 恢復按鈕狀態
            self.generate_btn.setEnabled(True)
            current_style = self.style_selector.currentData()
            if current_style == "拆解重構":
                self.generate_btn.setText("🔄 拆解重構內容")
            elif current_style == "十式重構包":
                self.generate_btn.setText("🎯 生成十式重構包")
            else:
                self.generate_btn.setText("🤖 AI 生成內容")
            self.progress_label.setVisible(False)
            
            if result.get('success', False):
                generated_contents = result.get('contents', [])
                if generated_contents:
                    # 添加到生成內容列表（最新的在最前面）
                    for content in reversed(generated_contents):
                        content_data = {
                            'content': content.strip(),
                            'timestamp': datetime.datetime.now().strftime("%H:%M:%S"),
                            'style': self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0],
                            'original_post': self.current_post_data
                        }
                        self.generated_contents.insert(0, content_data)  # 插入到最前面
                    
                    # 刷新內容卡片顯示
                    self.refresh_content_cards()
                    
                    # 更新內容計數
                    self.update_content_count()
                    
                    # 將第一篇內容加載到編輯器
                    if generated_contents:
                        first_content = generated_contents[0].strip()
                        self.content_editor.setPlainText(first_content)
                        
                        # 發出內容生成完成信號
                        self.content_generated.emit(first_content)
                        
                    # 自動保存草稿（如果有內容）
                    if self.content_editor.toPlainText().strip():
                        self.auto_save_draft(
                            self.content_editor.toPlainText(),
                            {
                                'auto_saved': True,
                                'batch_generated': True,
                                'total_count': len(generated_contents)
                            }
                        )
                        
                else:
                    QMessageBox.warning(self, "警告", "AI沒有生成任何內容")
            else:
                error_msg = result.get('error', '未知錯誤')
                QMessageBox.warning(self, "拆解重構失敗", f"AI拆解重構失敗：{error_msg}")
                
        except Exception as e:
            QMessageBox.critical(self, "錯誤", f"處理AI生成結果時出錯：{str(e)}")
            
    def on_ai_generation_error(self, error):
        """AI拆解重構錯誤"""
        QMessageBox.warning(self, "拆解重構失敗", f"AI拆解重構時出錯：{error}")
        self.generate_btn.setEnabled(True)
        current_style = self.style_selector.currentData()
        if current_style == "拆解重構":
            self.generate_btn.setText("🔄 拆解重構內容")
        elif current_style == "十式重構包":
            self.generate_btn.setText("🎯 生成十式重構包")
        else:
            self.generate_btn.setText("🤖 AI 生成內容")
        self.progress_label.setVisible(False)  # 隱藏進度標籤

    def on_ai_generation_progress(self, message):
        """AI生成進度更新"""
        self.progress_label.setText(message)
        self.progress_label.setVisible(True)
        
    def paste_original_content(self):
        """貼入原文"""
        if self.current_post_data:
            original_text = self.current_post_data.get('text', '')
            self.content_editor.setPlainText(original_text)
            
    def clear_editor(self):
        """清空編輯器"""
        self.content_editor.clear()
        
    def copy_content_to_clipboard(self):
        """直接複製內容到剪貼簿，無彈窗"""
        content = self.content_editor.toPlainText().strip()
        if content:
            clipboard = QApplication.clipboard()
            clipboard.setText(content)
            
            # 更新按鈕文字暫時顯示成功狀態
            original_text = "📄 複製"
            button = self.sender()
            button.setText("✅ 已複製")
            button.setStyleSheet("""
                QPushButton {
                    background-color: #34a853;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 6px 12px;
                    font-size: 12px;
                    font-weight: 500;
                }
            """)
            
            # 2秒後恢復原樣
            QTimer.singleShot(2000, lambda: self.restore_copy_button(button, original_text))
        else:
            QMessageBox.information(self, "提示", "沒有內容可複製")
    
    def restore_copy_button(self, button, original_text):
        """恢復複製按鈕的原始狀態"""
        button.setText(original_text)
        button.setStyleSheet(self.get_small_button_style())
        
    def update_word_count(self):
        """更新字數統計"""
        content = self.content_editor.toPlainText()
        word_count = len(content)
        self.word_count_label.setText(f"{word_count} 字")
        
    def save_as_draft(self):
        """儲存為草稿"""
        content = self.content_editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "警告", "編輯器內容為空，無法儲存草稿")
            return
            
        try:
            # 創建草稿metadata
            current_time = datetime.datetime.now()
            
            metadata = {
                'style': self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0],
                'tone': self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0],
                'length': self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0],
                'use_brand_tone': self.brand_tone_checkbox.isChecked(),
                'additional_requirements': self.supplement_input.toPlainText().strip(),
                'mark_status': self.get_current_mark_status(),
                'draft_time': current_time.isoformat(),  # 使用ISO格式時間
                'created_at': current_time.strftime("%Y-%m-%d %H:%M:%S"),  # 同時保留舊格式以兼容
                'saved_at': current_time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            # 保存到本地存儲
            if self.current_post_data:
                post_key = f"{self.current_post_data.get('username', '')}_{self.current_post_data.get('like_count', 0)}"
                metadata['post_key'] = post_key
                
                self.drafts_storage[post_key] = {
                    'content': content,
                    'metadata': metadata,
                    'key': post_key
                }
                
                # 更新草稿列表
                self.update_drafts_list()
                
                # 發出保存信號
                self.save_draft.emit(content, metadata)
                
                # 顯示成功提示（不彈窗，只在日誌中記錄）
                print(f"✅ 草稿已儲存 - {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                QMessageBox.warning(self, "錯誤", "沒有關聯的爆文資料，無法儲存草稿")
                
        except Exception as e:
            print(f"儲存草稿時出錯: {e}")
            QMessageBox.critical(self, "錯誤", f"儲存草稿時出錯：{str(e)}")
            self.update_drafts_list()

    def save_to_db(self):
        """送入資料庫"""
        content = self.content_editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "警告", "內容為空，無法存入資料庫")
            return
        
        # 檢查是否有標記（現在四種狀態都是有效的）
        mark_status = self.get_current_mark_status()
        
        # 生成元數據
        metadata = {
            'style': self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0],
            'tone': self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0],
            'length': self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0],
            'use_brand_tone': self.brand_tone_checkbox.isChecked(),
            'additional_requirements': self.supplement_input.toPlainText().strip(),
            'mark_status': mark_status,
            'original_post': self.current_post_data,
            'save_time': datetime.datetime.now().isoformat()
        }
        
        # 發送信號
        self.save_to_database.emit(content, metadata)
        
        # 顯示成功消息，包含標記狀態
        status_text = {
            "publishable": "可發文",
            "review": "待審核", 
            "draft": "草稿",
            "favorite": "我的最愛"
        }.get(mark_status, "未知狀態")
        
        # 不顯示彈窗，改為console日誌記錄
        print(f"內容已存入資料庫，標記狀態：{status_text}")

    def get_current_mark_status(self):
        """獲取當前的標記狀態"""
        if self.publishable_radio.isChecked():
            return "publishable"
        elif self.review_radio.isChecked():
            return "review"
        elif self.draft_radio.isChecked():
            return "draft"
        else:
            return "favorite"

    def set_mark_status(self, status):
        """設置標記狀態"""
        if status == "publishable":
            self.publishable_radio.setChecked(True)
        elif status == "review":
            self.review_radio.setChecked(True)
        elif status == "draft":
            self.draft_radio.setChecked(True)
        else:
            self.favorite_radio.setChecked(True)

    def update_drafts_list(self):
        """更新草稿列表"""
        self.drafts_list.clear()
        
        current_post_key = f"{self.current_post_data.get('username', '')}_{self.current_post_data.get('like_count', 0)}"
        
        for key, draft in self.drafts_storage.items():
            # 使用 draft_time 或 created_at，優先使用 draft_time
            draft_time = draft['metadata'].get('draft_time') or draft['metadata'].get('created_at', '未知時間')
            
            if isinstance(draft_time, str) and len(draft_time) > 16:
                item_text = f"草稿 - {draft_time[:16]}"
            else:
                item_text = f"草稿 - {draft_time}"
                
            if key == current_post_key:
                item_text += " (當前)"
                
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, key)
            self.drafts_list.addItem(item)
            
    def load_selected_draft(self):
        """載入選中的草稿"""
        current_item = self.drafts_list.currentItem()
        if current_item:
            draft_key = current_item.data(Qt.UserRole)
            if draft_key in self.drafts_storage:
                self.load_draft_data(self.drafts_storage[draft_key])
                
    def load_draft_data(self, draft_data):
        """載入草稿資料到編輯器"""
        if 'content' in draft_data:
            self.content_editor.setPlainText(draft_data['content'])
            
        # 還原設定
        metadata = draft_data.get('metadata', {})
        
        # 處理新格式和舊格式的相容性
        style = metadata.get('style', '')
        tone = metadata.get('tone', '')
        length = metadata.get('length', '')
        
        # 設置風格選擇器
        for i in range(self.style_selector.count()):
            if style in self.style_selector.itemText(i):
                self.style_selector.setCurrentIndex(i)
                break
                
        # 設置語氣選擇器
        for i in range(self.tone_selector.count()):
            if tone in self.tone_selector.itemText(i):
                self.tone_selector.setCurrentIndex(i)
                break
                
        # 設置長度選擇器
        for i in range(self.length_selector.count()):
            if length in self.length_selector.itemText(i):
                self.length_selector.setCurrentIndex(i)
                break
                
        # 設置品牌調性
        self.brand_tone_checkbox.setChecked(metadata.get('use_brand_tone', False))
        
        # 設置補充指令
        brand_info = metadata.get('brand_info', '') or metadata.get('additional_requirements', '')
        self.supplement_input.setPlainText(brand_info)
        
        # 設置標記狀態
        mark_status = metadata.get('mark_status', 'none')
        self.set_mark_status(mark_status)

    def load_draft(self, item):
        """雙擊載入草稿"""
        self.load_selected_draft()
        
    def delete_selected_draft(self):
        """刪除選中的草稿"""
        current_item = self.drafts_list.currentItem()
        if current_item:
            draft_key = current_item.data(Qt.UserRole)
            if draft_key in self.drafts_storage:
                reply = QMessageBox.question(
                    self, "確認刪除", 
                    "確定要刪除這個草稿嗎？",
                    QMessageBox.Yes | QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    del self.drafts_storage[draft_key]
                    self.update_drafts_list()
                    
    def load_saved_settings(self):
        """載入儲存的設定"""
        # 這裡可以從設定檔或資料庫載入用戶偏好設定
        pass
        
    def close_creation_mode(self):
        """關閉二創模式"""
        if self.parent_tab and hasattr(self.parent_tab, 'toggle_creation_mode'):
            self.parent_tab.toggle_creation_mode(False)

    def show_generation_prompt(self):
        """顯示AI生成的提示詞"""
        if not self.current_post_data:
            QMessageBox.warning(self, "警告", "請先載入爆文內容")
            return
            
        # 獲取當前設定
        style = self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0]
        tone = self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0]
        length = self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0]
        use_brand_tone = self.brand_tone_checkbox.isChecked()
        
        # 獲取品牌資訊 - 與generate_ai_content保持一致
        brand_info = None
        if use_brand_tone and self.brand_manager:
            try:
                # 從分析標籤頁獲取當前選中的品牌
                if hasattr(self.parent_tab, 'brand_selector'):
                    brand_text = self.parent_tab.brand_selector.currentText()
                    brand_id = self.parent_tab.get_brand_id_from_display_text(brand_text)
                    
                    if brand_id and brand_id != "選擇品牌...":
                        # 載入品牌並獲取品牌資訊
                        if self.brand_manager.load_brand(brand_id):
                            brand_data = self.brand_manager.get_brand_info()
                            
                            # 組合品牌調性資訊
                            brand_parts = []
                            if brand_data.get('name'):
                                brand_parts.append(f"品牌名稱：{brand_data['name']}")
                            
                            if brand_data.get('values'):
                                values = [v.strip() for v in brand_data['values'] if v.strip()]
                                if values:
                                    brand_parts.append(f"品牌價值：{', '.join(values)}")
                            
                            if brand_data.get('tone'):
                                tones = [t.strip() for t in brand_data['tone'] if t.strip()]
                                if tones:
                                    brand_parts.append(f"品牌語調：{', '.join(tones)}")
                            
                            if brand_data.get('topics'):
                                topics = [t.strip() for t in brand_data['topics'] if t.strip()]
                                if topics:
                                    brand_parts.append(f"關注話題：{', '.join(topics[:3])}")  # 只取前3個
                            
                            if brand_parts:
                                brand_info = "\n".join(brand_parts)
                            else:
                                brand_info = f"請參考 {brand_data.get('name', brand_id)} 品牌的調性特色"
                        else:
                            brand_info = "請參考品牌調性特色"
                    else:
                        brand_info = "請參考品牌調性特色"
                else:
                    brand_info = "請參考品牌調性特色"
            except Exception as e:
                print(f"獲取品牌資訊時出錯: {e}")
                brand_info = "請參考品牌調性特色"
        
        additional_requirements = self.supplement_input.toPlainText().strip()
        generation_count = self.generation_count_spin.value()
        
        try:
            # 使用AI管理器生成提示詞
            manager = get_creation_prompt_manager()
            messages = manager.generate_content_prompt(
                original_content=self.current_post_data['text'],
                style=style,
                tone=tone,
                length=length,
                use_brand_tone=use_brand_tone,
                brand_info=brand_info,
                additional_requirements=additional_requirements,
                generation_count=generation_count  # 添加生成數量參數
            )
            
            # 組合提示詞內容
            prompt_text = ""
            for i, msg in enumerate(messages):
                role = msg.get("role", "").upper()
                content = msg.get("content", "")
                prompt_text += f"# {role} PROMPT\n\n{content}\n\n{'='*80}\n\n"
            
            # 顯示提示詞對話框
            dialog = QDialog(self)
            dialog.setWindowTitle("AI生成提示詞")
            dialog.setModal(True)
            dialog.resize(800, 600)
            
            layout = QVBoxLayout(dialog)
            
            # 標題
            title_label = QLabel(f"<h2>AI生成提示詞</h2>")
            title_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(title_label)
            
            # 設定摘要
            brand_status = "啟用" if use_brand_tone else "未啟用"
            settings_summary = QLabel(f"風格: <b>{style}</b> | 語氣: <b>{tone}</b> | 長度: <b>{length}</b> | 品牌調性: <b>{brand_status}</b> | 生成數量: <b>{generation_count}</b>")
            settings_summary.setStyleSheet("color: #7F8C8D; font-style: italic; margin: 5px; padding: 5px; background-color: #F8F9FA; border-radius: 3px;")
            layout.addWidget(settings_summary)
            
            # 提示詞顯示區
            prompt_display = QTextEdit()
            prompt_display.setPlainText(prompt_text)
            prompt_display.setReadOnly(True)
            prompt_display.setStyleSheet("""
                QTextEdit {
                    border: 1px solid #D0D0D0;
                    border-radius: 4px;
                    padding: 12px;
                    font-size: 11px;
                    background-color: #FAFAFA;
                    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                    line-height: 1.4;
                }
            """)
            layout.addWidget(prompt_display)
            
            # 按鈕區
            button_layout = QHBoxLayout()
            
            copy_btn = QPushButton("📋 複製提示詞")
            copy_btn.setStyleSheet(self.get_small_button_style())
            
            close_btn = QPushButton("關閉")
            close_btn.setStyleSheet(self.get_small_button_style())
            
            def copy_prompt():
                clipboard = QApplication.clipboard()
                clipboard.setText(prompt_text)
                QMessageBox.information(dialog, "成功", "提示詞已複製到剪貼板")
            
            copy_btn.clicked.connect(copy_prompt)
            close_btn.clicked.connect(dialog.accept)
            
            button_layout.addStretch()
            button_layout.addWidget(copy_btn)
            button_layout.addWidget(close_btn)
            
            layout.addLayout(button_layout)
            
            dialog.exec_()
            
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"生成提示詞失敗: {str(e)}")

    def adjust_editor_height(self):
        """調整編輯器高度 - 根據內容自適應，最小120px，最大50行"""
        try:
            document = self.content_editor.document()
            document_height = document.size().height()
            
            # 獲取行數
            line_count = self.content_editor.toPlainText().count('\n') + 1
            
            # 計算基本高度（包含內邊距）
            base_height = 120  # 最小高度
            line_height = 22   # 每行高度（大概值）
            padding = 24       # 上下內邊距
            
            # 如果行數超過50行，使用滾動條
            if line_count > 50:
                max_height = base_height + (50 * line_height) + padding
                self.content_editor.setMaximumHeight(max_height)
                self.content_editor.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            else:
                # 根據內容調整高度
                content_height = max(base_height, int(document_height) + padding)
                # 確保不超過視窗空間的合理範圍
                max_reasonable_height = 800
                content_height = min(content_height, max_reasonable_height)
                
                self.content_editor.setFixedHeight(content_height)
                self.content_editor.setMaximumHeight(content_height)
                self.content_editor.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                
        except Exception as e:
            print(f"調整編輯器高度時出錯: {e}")
            # 如果出錯，恢復到最小高度
            self.content_editor.setFixedHeight(120)

    def on_style_changed(self, text):
        """處理風格改變時的邏輯"""
        try:
            # 獲取當前選擇的風格
            current_style = self.style_selector.currentData()
            
            if current_style == "拆解重構":
                # 拆解重構的特殊設置
                
                # 1. 更新按鈕文字
                self.generate_btn.setText("🔄 拆解重構內容")
                
                # 2. 設置生成數量為10篇（如果用戶還沒有手動修改過）
                if self.generation_count_spin.value() == 1:  # 只在預設值時自動調整
                    self.generation_count_spin.setValue(10)
                
                # 3. 確保語氣和長度設置為"不限"
                self._set_selector_to_unlimited(self.tone_selector)
                self._set_selector_to_unlimited(self.length_selector)
                
                print("已切換到拆解重構模式：生成按鈕、語氣、長度已調整")
                
            elif current_style == "十式重構包":
                # 十式重構包的特殊設置
                
                # 1. 更新按鈕文字
                self.generate_btn.setText("🎯 生成十式重構包")
                
                # 2. 設置生成數量為10篇（固定，不可修改）
                self.generation_count_spin.setValue(10)
                self.generation_count_spin.setEnabled(False)  # 禁用數量選擇器
                
                # 3. 確保語氣和長度設置為"不限"
                self._set_selector_to_unlimited(self.tone_selector)
                self._set_selector_to_unlimited(self.length_selector)
                
                print("已切換到十式重構包模式：固定生成10種風格")
                
            else:
                # 其他風格的預設設置
                self.generate_btn.setText("🤖 AI 生成內容")
                self.generation_count_spin.setEnabled(True)  # 重新啟用數量選擇器
                print(f"已切換到 {current_style} 風格")
                
        except Exception as e:
            print(f"處理風格改變時出錯: {e}")
    
    def _set_selector_to_unlimited(self, selector):
        """將選擇器設置為'不限'選項"""
        try:
            for i in range(selector.count()):
                if "不限" in selector.itemText(i):
                    selector.setCurrentIndex(i)
                    break
        except Exception as e:
            print(f"設置選擇器為不限時出錯: {e}")

    def refresh_content_cards(self):
        """刷新內容卡片顯示"""
        try:
            # 清除現有卡片
            if hasattr(self, 'content_cards_layout'):
                # 移除所有現有的卡片組件
                while self.content_cards_layout.count() > 1:  # 保留最後的stretch
                    child = self.content_cards_layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
                
                # 為每個生成的內容創建卡片
                for i, content_data in enumerate(self.generated_contents):
                    # 添加卡片編號
                    content_data['index'] = i + 1
                    content_data['created_time'] = content_data.get('timestamp', '')
                    
                    # 創建內容卡片
                    card = CreationContentCard(content_data)
                    
                    # 連接信號
                    card.load_to_editor_requested.connect(self.load_content_to_editor)
                    card.copy_requested.connect(self.copy_card_content)
                    card.delete_requested.connect(self.delete_content_card)
                    card.save_to_db_requested.connect(self.save_card_to_database)  # 新增：連接匯入資料庫信號
                    
                    # 添加到佈局
                    self.content_cards_layout.insertWidget(i, card)
                    
        except Exception as e:
            print(f"刷新內容卡片時出錯: {e}")

    def update_content_count(self):
        """更新內容數量統計"""
        try:
            if hasattr(self, 'content_count_label'):
                count = len(self.generated_contents)
                self.content_count_label.setText(f"{count} 篇")
        except Exception as e:
            print(f"更新內容數量時出錯: {e}")

    def load_content_to_editor(self, content_data):
        """將卡片內容載入到編輯器並自動滾動到編輯器位置"""
        try:
            content = content_data.get('content', '')
            if content:
                self.content_editor.setPlainText(content)
                print(f"已載入內容到編輯器: {content[:50]}...")
                
                # 自動滾動到編輯器位置
                self.scroll_to_editor()
                
        except Exception as e:
            print(f"載入內容到編輯器時出錯: {e}")

    def scroll_to_editor(self):
        """滾動到編輯器位置"""
        try:
            if self.main_scroll_area and self.editor_section:
                # 使用 ensureWidgetVisible 確保編輯器區域可見
                self.main_scroll_area.ensureWidgetVisible(self.editor_section)
                
                # 額外的滾動調整，確保編輯器在視窗上方
                QTimer.singleShot(100, self._fine_tune_scroll)
                
        except Exception as e:
            print(f"滾動到編輯器時出錯: {e}")
    
    def _fine_tune_scroll(self):
        """微調滾動位置，確保編輯器在舒適的視窗位置"""
        try:
            if self.main_scroll_area and self.editor_section:
                # 獲取編輯器區域的位置
                editor_pos = self.editor_section.pos()
                current_scroll = self.main_scroll_area.verticalScrollBar().value()
                
                # 計算目標滾動位置（讓編輯器區域稍微往上一點）
                target_scroll = max(0, editor_pos.y() - 50)  # 減50像素讓編輯器不要貼頂部
                
                # 平滑滾動到目標位置
                self.main_scroll_area.verticalScrollBar().setValue(target_scroll)
                
        except Exception as e:
            print(f"微調滾動位置時出錯: {e}")

    def copy_card_content(self, content_data):
        """複製卡片內容到剪貼簿"""
        try:
            content = content_data.get('content', '')
            if content:
                clipboard = QApplication.clipboard()
                clipboard.setText(content)
                print(f"已複製內容: {content[:50]}...")
        except Exception as e:
            print(f"複製卡片內容時出錯: {e}")

    def delete_content_card(self, content_data):
        """刪除內容卡片"""
        try:
            # 從生成內容列表中移除
            if content_data in self.generated_contents:
                self.generated_contents.remove(content_data)
                
                # 刷新顯示
                self.refresh_content_cards()
                self.update_content_count()
                
                print(f"已刪除內容卡片")
        except Exception as e:
            print(f"刪除內容卡片時出錯: {e}")

    def auto_save_draft(self, content, additional_metadata=None):
        """自動儲存草稿"""
        try:
            if not content or not content.strip():
                return
                
            # 創建草稿metadata
            current_time = datetime.datetime.now()
            
            metadata = {
                'style': self.style_selector.currentData() or self.style_selector.currentText().split(' - ')[0],
                'tone': self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0],
                'length': self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0],
                'use_brand_tone': self.brand_tone_checkbox.isChecked(),
                'additional_requirements': self.supplement_input.toPlainText().strip(),
                'mark_status': self.get_current_mark_status(),
                'draft_time': current_time.isoformat(),
                'created_at': current_time.strftime("%Y-%m-%d %H:%M:%S"),
                'auto_saved': True
            }
            
            # 添加額外的metadata
            if additional_metadata:
                metadata.update(additional_metadata)
            
            # 保存到本地存儲
            if self.current_post_data:
                post_key = f"{self.current_post_data.get('username', '')}_{self.current_post_data.get('like_count', 0)}"
                metadata['post_key'] = post_key
                
                self.drafts_storage[post_key] = {
                    'content': content,
                    'metadata': metadata,
                    'key': post_key
                }
                
                # 更新草稿列表
                self.update_drafts_list()
                
                print(f"已自動儲存草稿 - {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
        except Exception as e:
            print(f"自動儲存草稿時出錯: {e}")

    def save_card_to_database(self, content_data):
        """從卡片直接儲存到資料庫（無標記狀態）"""
        try:
            content = content_data.get('content', '')
            if not content:
                print("卡片內容為空，無法儲存")
                return
            
            # 生成元數據 - 設置為無標記狀態
            metadata = {
                'style': content_data.get('style', ''),
                'tone': self.tone_selector.currentData() or self.tone_selector.currentText().split(' - ')[0],
                'length': self.length_selector.currentData() or self.length_selector.currentText().split(' - ')[0],
                'use_brand_tone': self.brand_tone_checkbox.isChecked(),
                'additional_requirements': self.supplement_input.toPlainText().strip(),
                'mark_status': 'none',  # 固定設置為無標記
                'original_post': self.current_post_data,
                'save_time': datetime.datetime.now().isoformat(),
                'from_card': True,  # 標記來源是卡片
                'card_index': content_data.get('index', 0)
            }
            
            # 發送信號到主要的資料庫儲存處理器
            self.save_to_database.emit(content, metadata)
            
            # 視覺反饋 - 短暫改變按鈕樣式
            self.show_save_feedback(content_data)
            
            print(f"已從卡片 #{content_data.get('index', 0)} 匯入資料庫（無標記）")
            
        except Exception as e:
            print(f"從卡片儲存到資料庫時出錯: {e}")
    
    def show_save_feedback(self, content_data):
        """顯示儲存成功的視覺反饋"""
        try:
            # 尋找對應的卡片並更新其按鈕樣式
            for i in range(self.content_cards_layout.count() - 1):  # 排除最後的stretch
                item = self.content_cards_layout.itemAt(i)
                if item and item.widget():
                    card = item.widget()
                    if hasattr(card, 'content_data') and card.content_data.get('index') == content_data.get('index'):
                        # 找到對應的匯入按鈕並更新樣式
                        self.update_save_button_feedback(card)
                        break
        except Exception as e:
            print(f"顯示儲存反饋時出錯: {e}")
    
    def update_save_button_feedback(self, card):
        """更新卡片上的儲存按鈕反饋"""
        try:
            # 尋找卡片中的匯入按鈕（第三個按鈕）
            buttons_widget = card.findChildren(QPushButton)
            if len(buttons_widget) >= 3:
                save_btn = buttons_widget[2]  # 第三個按鈕是匯入按鈕
                
                # 暫時改變按鈕文字和樣式
                original_text = save_btn.text()
                save_btn.setText("✅")
                save_btn.setStyleSheet(card.get_button_style("#34a853"))
                
                # 2秒後恢復原樣
                QTimer.singleShot(2000, lambda: self.restore_save_button(save_btn, original_text, card))
                
        except Exception as e:
            print(f"更新儲存按鈕反饋時出錯: {e}")
    
    def restore_save_button(self, button, original_text, card):
        """恢復儲存按鈕的原始狀態"""
        try:
            button.setText(original_text)
            button.setStyleSheet(card.get_button_style("#ff9800"))  # 恢復橙色
        except Exception as e:
            print(f"恢復儲存按鈕狀態時出錯: {e}")


class CreationContentCard(QFrame):
    """二創模式的內容卡片組件"""
    
    edit_requested = pyqtSignal(dict)
    delete_requested = pyqtSignal(dict)
    copy_requested = pyqtSignal(dict)
    load_to_editor_requested = pyqtSignal(dict)
    save_to_db_requested = pyqtSignal(dict)  # 新增：直接儲存到資料庫的信號
    
    def __init__(self, content_data, parent=None):
        super().__init__(parent)
        self.content_data = content_data
        self.setup_ui()
    
    def setup_ui(self):
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e8eaed;
                border-radius: 8px;
                margin: 4px 0px;
                padding: 0px;
            }
            QFrame:hover {
                border-color: #1a73e8;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            }
        """)
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # 標題和操作按鈕
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        
        title_label = QLabel(f"內容 #{self.content_data.get('index', 1)}")
        title_label.setStyleSheet("font-weight: 600; font-size: 14px; color: #3c4043;")
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        header_layout.addWidget(title_label)
        
        # 按鈕容器
        buttons_widget = QWidget()
        buttons_layout = QHBoxLayout(buttons_widget)
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        buttons_layout.setSpacing(6)
        
        # 載入到編輯器按鈕
        load_btn = QPushButton("📝")
        load_btn.setToolTip("載入到編輯器")
        load_btn.setFixedSize(28, 28)
        load_btn.setStyleSheet(self.get_button_style("#1a73e8"))
        load_btn.clicked.connect(lambda: self.load_to_editor_requested.emit(self.content_data))
        buttons_layout.addWidget(load_btn)
        
        # 複製按鈕
        copy_btn = QPushButton("📋")
        copy_btn.setToolTip("複製")
        copy_btn.setFixedSize(28, 28)
        copy_btn.setStyleSheet(self.get_button_style("#34a853"))
        copy_btn.clicked.connect(self.copy_content)
        buttons_layout.addWidget(copy_btn)
        
        # 匯入資料庫按鈕 - 新增
        save_db_btn = QPushButton("💾")
        save_db_btn.setToolTip("一鍵匯入資料庫（無標記）")
        save_db_btn.setFixedSize(28, 28)
        save_db_btn.setStyleSheet(self.get_button_style("#ff9800"))  # 使用橙色
        save_db_btn.clicked.connect(lambda: self.save_to_db_requested.emit(self.content_data))
        buttons_layout.addWidget(save_db_btn)
        
        # 刪除按鈕
        delete_btn = QPushButton("🗑")
        delete_btn.setToolTip("刪除")
        delete_btn.setFixedSize(28, 28)
        delete_btn.setStyleSheet(self.get_button_style("#ea4335"))
        delete_btn.clicked.connect(lambda: self.delete_requested.emit(self.content_data))
        buttons_layout.addWidget(delete_btn)
        
        buttons_widget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        header_layout.addWidget(buttons_widget)
        
        layout.addLayout(header_layout)
        
        # 完整內容顯示 - 不再限制長度
        content_text = self.content_data.get('content', '')
        
        self.content_label = QLabel(content_text)
        self.content_label.setWordWrap(True)
        self.content_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.content_label.setStyleSheet("""
            QLabel {
                color: #3c4043; 
                font-size: 13px; 
                line-height: 1.6;
                padding: 12px;
                border: 1px solid #f1f3f4;
                border-radius: 6px;
                background-color: #fafafa;
                margin: 4px 0;
            }
        """)
        self.content_label.setMinimumHeight(60)  # 設置最小高度
        layout.addWidget(self.content_label)
        
        # 時間標籤
        time_label = QLabel(f"生成時間: {self.content_data.get('created_time', '')}")
        time_label.setStyleSheet("""
            QLabel {
                color: #9aa0a6;
                font-size: 11px;
                padding: 4px 0;
                border: none;
                background: none;
            }
        """)
        layout.addWidget(time_label)
        
        # 設置最小寬度，不限制高度
        self.setMinimumWidth(280)
        # 移除最大高度限制，讓內容完全展示

    def get_button_style(self, color):
        """獲取按鈕樣式"""
        return f"""
            QPushButton {{
                background-color: transparent;
                color: {color};
                border: 1px solid #e8eaed;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: #f8f9fa;
                border-color: {color};
            }}
            QPushButton:pressed {{
                background-color: #f1f3f4;
                border-color: {color};
            }}
        """
    
    def copy_content(self):
        """複製內容並顯示反饋"""
        self.copy_requested.emit(self.content_data)
        
        # 視覺反饋
        sender = self.sender()
        original_text = sender.text()
        sender.setText("✅")
        
        # 2秒後恢復
        QTimer.singleShot(2000, lambda: sender.setText(original_text)) 