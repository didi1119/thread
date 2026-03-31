#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 爆文分析系統 - 連續爆文觀看對話框
提供流暢的爆文瀏覽體驗
"""

from PyQt5.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTextEdit, QSplitter, QScrollArea, QFrame,
                            QMessageBox, QShortcut)
from PyQt5.QtCore import Qt, QTimer, QUrl
from PyQt5.QtGui import QFont, QKeySequence, QPixmap
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest
import datetime
import os

class ContinuousPostViewDialog(QDialog):
    """連續爆文觀看對話框"""
    
    def __init__(self, posts_data, current_index=0, brand_id="", parent=None):
        super().__init__(parent)
        self.posts_data = posts_data
        self.current_index = current_index
        self.brand_id = brand_id
        self.parent_tab = parent
        self.setup_ui()
        self.load_current_post()
    
    def setup_ui(self):
        """設置UI界面 - Apple風格精緻設計"""
        self.setWindowTitle("爆文瀏覽")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        
        # 設置窗口樣式
        self.setStyleSheet("""
            QDialog {
                background-color: #fafafa;
            }
        """)
        
        # 設置鍵盤快捷鍵
        next_shortcut = QShortcut(QKeySequence(Qt.Key_Right), self)
        next_shortcut.activated.connect(self.next_post)
        
        prev_shortcut = QShortcut(QKeySequence(Qt.Key_Left), self)
        prev_shortcut.activated.connect(self.prev_post)
        
        escape_shortcut = QShortcut(QKeySequence(Qt.Key_Escape), self)
        escape_shortcut.activated.connect(self.close)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 頂部導航欄 - Apple風格
        nav_card = self.create_navigation_card()
        layout.addWidget(nav_card)
        
        # 主內容區域 - 分割視圖
        main_content = self.create_main_content_area()
        layout.addWidget(main_content, 1)
        
        # 底部操作欄 - Apple風格
        bottom_card = self.create_bottom_action_card()
        layout.addWidget(bottom_card)
    
    def create_navigation_card(self):
        """創建頂部導航卡片 - Apple風格"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: white;
                border-bottom: 1px solid #f1f3f4;
            }
        """)
        card.setFixedHeight(80)
        
        layout = QHBoxLayout(card)
        layout.setSpacing(20)
        layout.setContentsMargins(32, 20, 32, 20)
        
        # 左側：上一篇按鈕
        self.prev_btn = QPushButton("← 上一篇")
        self.prev_btn.clicked.connect(self.prev_post)
        self.prev_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #D0D0D0;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 13px;
                font-weight: 500;
                color: #3c4043;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:disabled {
                background-color: #f8f9fa;
                color: #9aa0a6;
                border-color: #f1f3f4;
            }
        """)
        layout.addWidget(self.prev_btn)
        
        # 中間：位置指示器和標題
        center_layout = QVBoxLayout()
        center_layout.setSpacing(4)
        
        self.position_label = QLabel()
        self.position_label.setAlignment(Qt.AlignCenter)
        self.position_label.setStyleSheet("""
            QLabel {
                color: #1E6E5F;
                font-size: 14px;
                font-weight: 600;
                margin: 0;
            }
        """)
        center_layout.addWidget(self.position_label)
        
        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 18px;
                font-weight: 600;
                margin: 0;
            }
        """)
        center_layout.addWidget(self.title_label)
        
        center_widget = QWidget()
        center_widget.setLayout(center_layout)
        layout.addWidget(center_widget, 1)
        
        # 右側：下一篇按鈕
        self.next_btn = QPushButton("下一篇 →")
        self.next_btn.clicked.connect(self.next_post)
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 13px;
                font-weight: 600;
                color: white;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:disabled {
                background-color: #f1f3f4;
                color: #9aa0a6;
            }
        """)
        layout.addWidget(self.next_btn)
        
        return card
    
    def create_main_content_area(self):
        """創建主內容區域 - 分割視圖設計"""
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("""
            QSplitter {
                background-color: transparent;
                border: none;
            }
            QSplitter::handle {
                background-color: #e8eaed;
                width: 1px;
            }
        """)
        
        # 左側：爆文內容
        left_section = self.create_content_section()
        splitter.addWidget(left_section)
        
        # 右側：分析和資訊
        right_section = self.create_info_section()
        splitter.addWidget(right_section)
        
        # 設置分割比例 (70% : 30%)
        splitter.setSizes([700, 300])
        
        return splitter
    
    def create_content_section(self):
        """創建左側內容區域"""
        section = QWidget()
        section.setStyleSheet("""
            QWidget {
                background-color: white;
                border-right: 1px solid #f1f3f4;
            }
        """)
        
        layout = QVBoxLayout(section)
        layout.setSpacing(24)
        layout.setContentsMargins(32, 32, 24, 32)
        
        # 狀態標籤區域
        status_layout = QHBoxLayout()
        status_layout.setSpacing(12)
        
        self.status_label = QLabel()
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        
        layout.addLayout(status_layout)
        
        # 內容標題
        content_title = QLabel("爆文內容")
        content_title.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0 0 8px 0;
            }
        """)
        layout.addWidget(content_title)
        
        # 內容文本區域 - 移除邊框，使用簡潔設計
        self.content_text = QTextEdit()
        self.content_text.setReadOnly(True)
        self.content_text.setStyleSheet("""
            QTextEdit {
                border: none;
                border-radius: 8px;
                padding: 20px;
                font-size: 15px;
                line-height: 1.6;
                background-color: #fafafa;
                color: #3c4043;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }
            QTextEdit:focus {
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
        layout.addWidget(self.content_text, 1)
        
        # 圖片預覽區域（動態顯示）
        self.media_section = self.create_media_section()
        layout.addWidget(self.media_section)
        
        return section
    
    def create_media_section(self):
        """創建圖片預覽區域"""
        section = QWidget()
        section.setVisible(False)  # 初始隱藏
        
        layout = QVBoxLayout(section)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 圖片標題
        media_title = QLabel("圖片預覽")
        media_title.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0 0 8px 0;
            }
        """)
        layout.addWidget(media_title)
        
        # 圖片容器 - 簡化邊框
        self.media_scroll = QScrollArea()
        self.media_scroll.setWidgetResizable(True)
        self.media_scroll.setMaximumHeight(200)
        self.media_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.media_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.media_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                border-radius: 8px;
                background-color: #fafafa;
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
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
        """)
        
        self.media_container = QWidget()
        self.media_container_layout = QHBoxLayout(self.media_container)
        self.media_container_layout.setSpacing(16)
        self.media_container_layout.setContentsMargins(20, 20, 20, 20)
        
        self.media_scroll.setWidget(self.media_container)
        layout.addWidget(self.media_scroll)
        
        return section
    
    def create_info_section(self):
        """創建右側資訊區域"""
        section = QWidget()
        section.setStyleSheet("""
            QWidget {
                background-color: white;
            }
        """)
        
        layout = QVBoxLayout(section)
        layout.setSpacing(24)
        layout.setContentsMargins(24, 32, 32, 32)
        
        # 統計資訊卡片
        stats_card = self.create_stats_card()
        layout.addWidget(stats_card)
        
        # AI分析結果卡片
        self.analysis_card = self.create_analysis_card()
        layout.addWidget(self.analysis_card)
        
        layout.addStretch()
        
        return section
    
    def create_stats_card(self):
        """創建統計資訊卡片"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: #fafafa;
                border: none;
                border-radius: 8px;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 卡片標題
        title = QLabel("統計資訊")
        title.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0 0 8px 0;
            }
        """)
        layout.addWidget(title)
        
        # 統計項目容器
        self.stats_container = QWidget()
        stats_layout = QVBoxLayout(self.stats_container)
        stats_layout.setSpacing(12)
        stats_layout.setContentsMargins(0, 0, 0, 0)
        
        # 用戶名
        self.username_item = self.create_stat_item("👤", "用戶", "")
        stats_layout.addWidget(self.username_item)
        
        # 讚數
        self.likes_item = self.create_stat_item("👍", "讚數", "")
        stats_layout.addWidget(self.likes_item)
        
        # 回覆數
        self.replies_item = self.create_stat_item("💬", "回覆", "")
        stats_layout.addWidget(self.replies_item)
        
        # 發布時間
        self.time_item = self.create_stat_item("📅", "發布時間", "")
        stats_layout.addWidget(self.time_item)
        
        layout.addWidget(self.stats_container)
        
        return card
    
    def create_stat_item(self, icon, label, value):
        """創建統計項目"""
        item = QWidget()
        layout = QHBoxLayout(item)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 圖標和標籤
        icon_label = QLabel(f"{icon} {label}")
        icon_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 13px;
                font-weight: 500;
                min-width: 80px;
            }
        """)
        layout.addWidget(icon_label)
        
        # 值
        value_label = QLabel(value)
        value_label.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 13px;
                font-weight: 600;
            }
        """)
        value_label.setWordWrap(True)
        layout.addWidget(value_label, 1)
        
        # 存儲值標籤的引用
        item.value_label = value_label
        
        return item
    
    def create_analysis_card(self):
        """創建AI分析結果卡片"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: #fafafa;
                border: none;
                border-radius: 8px;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 卡片標題
        title = QLabel("AI 分析結果")
        title.setStyleSheet("""
            QLabel {
                color: #3c4043;
                font-size: 16px;
                font-weight: 600;
                margin: 0 0 8px 0;
            }
        """)
        layout.addWidget(title)
        
        # 評分區域
        self.score_section = QWidget()
        self.score_section.setVisible(False)
        score_layout = QVBoxLayout(self.score_section)
        score_layout.setSpacing(8)
        score_layout.setContentsMargins(0, 0, 0, 0)
        
        self.score_label = QLabel()
        self.score_label.setAlignment(Qt.AlignCenter)
        score_layout.addWidget(self.score_label)
        
        layout.addWidget(self.score_section)
        
        # 分析原因
        self.reason_label = QLabel("尚未分析")
        self.reason_label.setWordWrap(True)
        self.reason_label.setStyleSheet("""
            QLabel {
                background-color: white;
                border: none;
                border-radius: 8px;
                padding: 16px;
                color: #5f6368;
                font-size: 13px;
                line-height: 1.5;
                min-height: 60px;
            }
        """)
        layout.addWidget(self.reason_label)
        
        return card
    
    def create_bottom_action_card(self):
        """創建底部操作卡片"""
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: white;
                border-top: 1px solid #f1f3f4;
            }
        """)
        card.setFixedHeight(80)
        
        layout = QHBoxLayout(card)
        layout.setSpacing(20)
        layout.setContentsMargins(32, 20, 32, 20)
        
        # 左側：快捷鍵提示
        shortcut_label = QLabel("💡 使用 ← → 鍵快速切換，ESC 關閉")
        shortcut_label.setStyleSheet("""
            QLabel {
                color: #5f6368;
                font-size: 12px;
                font-style: italic;
                margin: 0;
            }
        """)
        layout.addWidget(shortcut_label)
        
        layout.addStretch()
        
        # 右側：操作按鈕
        # 發送到內容創作按鈕
        self.send_to_creation_btn = QPushButton("📝 發送到內容創作")
        self.send_to_creation_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                border: none;
                border-radius: 6px;
                padding: 12px 24px;
                font-size: 13px;
                font-weight: 600;
                color: white;
                min-width: 160px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
        """)
        self.send_to_creation_btn.clicked.connect(self.send_current_to_creation)
        layout.addWidget(self.send_to_creation_btn)
        
        # 關閉按鈕
        close_btn = QPushButton("關閉")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #D0D0D0;
                border-radius: 6px;
                padding: 12px 24px;
                font-size: 13px;
                font-weight: 500;
                color: #5f6368;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)
        
        return card

    def load_current_post(self):
        """載入當前爆文"""
        if not self.posts_data or self.current_index >= len(self.posts_data):
            return
        
        post = self.posts_data[self.current_index]
        
        # 更新導航
        self.position_label.setText(f"{self.current_index + 1} / {len(self.posts_data)}")
        self.prev_btn.setEnabled(self.current_index > 0)
        self.next_btn.setEnabled(self.current_index < len(self.posts_data) - 1)
        
        # 獲取基本數據
        username = post.get('username', '')
        content_preview = post.get('text', '')
        like_count = str(post.get('like_count', 0))
        reply_count = str(post.get('reply_count', 0))
        created_at = post.get('created_at', '')
        
        # 更新標題
        self.title_label.setText(f"👤 {username}")
        
        # 從資料庫獲取最新的完整資訊（包括狀態、評分、圖片等）
        full_content, analysis_reason, relevance_score, analysis_status, media_urls = self.get_full_content_and_analysis(username, like_count)
        
        # 更新狀態標籤（使用資料庫中的最新狀態）
        if analysis_status == "已分析":
            self.status_label.setText("已分析")
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #e8f5e8;
                    color: #137333;
                    padding: 6px 12px;
                    border-radius: 16px;
                    font-size: 12px;
                    font-weight: 600;
                    border: 1px solid #ceead6;
                }
            """)
        else:
            self.status_label.setText("未分析")
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #fef7e0;
                    color: #ea8600;
                    padding: 6px 12px;
                    border-radius: 16px;
                    font-size: 12px;
                    font-weight: 600;
                    border: 1px solid #fde293;
                }
            """)
        
        # 更新統計資訊
        self.username_item.value_label.setText(username)
        self.likes_item.value_label.setText(f"{int(like_count):,}" if like_count.isdigit() else like_count)
        self.replies_item.value_label.setText(f"{int(reply_count):,}" if reply_count.isdigit() else reply_count)
        self.time_item.value_label.setText(created_at[:16] if len(created_at) > 16 else created_at)
        
        # 更新內容
        self.content_text.setPlainText(full_content if full_content else content_preview)
        
        # 更新分析結果
        if analysis_reason:
            # 如果有評分，一起顯示
            if relevance_score and str(relevance_score).replace('.', '').isdigit():
                score_val = float(relevance_score)
                if score_val >= 70:
                    score_text = f"評分: {relevance_score} 分"
                    score_desc = "高相關性"
                    score_color = "#137333"
                    bg_color = "#e8f5e8"
                    border_color = "#ceead6"
                elif score_val >= 50:
                    score_text = f"評分: {relevance_score} 分"
                    score_desc = "中等相關性"
                    score_color = "#ea8600"
                    bg_color = "#fef7e0"
                    border_color = "#fde293"
                else:
                    score_text = f"評分: {relevance_score} 分"
                    score_desc = "低相關性"
                    score_color = "#d93025"
                    bg_color = "#fce8e6"
                    border_color = "#fad2cf"
                
                self.score_label.setText(f"{score_text}\n{score_desc}")
                self.score_label.setStyleSheet(f"""
                    QLabel {{
                        background-color: {bg_color};
                        border: 1px solid {border_color};
                        border-radius: 8px;
                        padding: 12px;
                        font-size: 14px;
                        font-weight: 600;
                        color: {score_color};
                        margin: 0 0 8px 0;
                    }}
                """)
                self.score_section.setVisible(True)
            else:
                self.score_section.setVisible(False)
            
            self.reason_label.setText(analysis_reason)
            self.reason_label.setStyleSheet("""
                QLabel {
                    background-color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 16px;
                    color: #5f6368;
                    font-size: 13px;
                    line-height: 1.5;
                    min-height: 60px;
                }
            """)
        else:
            self.reason_label.setText("尚未分析")
            self.reason_label.setStyleSheet("""
                QLabel {
                    background-color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 16px;
                    color: #5f6368;
                    font-size: 13px;
                    line-height: 1.5;
                    min-height: 60px;
                }
            """)
            self.score_section.setVisible(False)
        
        # 添加圖片顯示（如果有）
        if media_urls:
            self.display_media_in_dialog(media_urls)
        else:
            self.media_section.setVisible(False)
    
    def get_full_content_and_analysis(self, username, like_count):
        """獲取完整內容和分析結果（擴展版本）"""
        full_content = ""
        analysis_reason = ""
        relevance_score = ""
        analysis_status = "未分析"
        media_urls = ""
        
        if self.parent_tab and self.parent_tab.db_manager:
            try:
                conn = self.parent_tab.db_manager.get_connection()
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT p.text, ba.short_reason, ba.relevance_score, p.media_urls,
                           CASE WHEN ba.post_id IS NOT NULL THEN '已分析' ELSE '未分析' END as analysis_status
                    FROM posts p 
                    LEFT JOIN brand_viral_posts ba ON p.id = ba.post_id AND ba.brand = ?
                    WHERE p.username = ? AND p.like_count = ?
                    ORDER BY p.created_at DESC
                    LIMIT 1
                """, (self.brand_id, username, int(like_count)))
                
                result = cursor.fetchone()
                if result:
                    full_content = result[0] or ""
                    analysis_reason = result[1] or ""
                    relevance_score = result[2] or ""
                    media_urls = result[3] or ""
                    analysis_status = result[4] or "未分析"
                    
            except Exception as e:
                print(f"獲取完整爆文內容時出錯: {e}")
        
        return full_content, analysis_reason, relevance_score, analysis_status, media_urls
    
    def display_media_in_dialog(self, media_urls_str):
        """在連續觀看對話框中顯示圖片"""
        if not media_urls_str or media_urls_str.strip() == "":
            self.media_section.setVisible(False)
            return
        
        # 清空現有圖片
        for i in reversed(range(self.media_container_layout.count())):
            item = self.media_container_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        # 載入圖片
        media_urls = [url.strip() for url in media_urls_str.split(',') if url.strip()]
        for i, url in enumerate(media_urls):
            if url:
                image_widget = self.create_dialog_image_widget(url)
                self.media_container_layout.addWidget(image_widget)
        
        # 添加彈性空間
        self.media_container_layout.addStretch()
        
        # 顯示圖片區域
        self.media_section.setVisible(True)
    
    def create_dialog_image_widget(self, image_url):
        """為對話框創建圖片部件 - Apple風格 - 🆕 升級版：優先使用本地圖片"""
        widget = QWidget()
        widget.setFixedSize(140, 110)
        widget.setStyleSheet("""
            QWidget {
                border: 1px solid #e8eaed;
                border-radius: 8px;
                background-color: white;
                margin: 2px;
            }
        """)
        
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 6)
        layout.setSpacing(6)
        
        # 圖片標籤
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setFixedSize(122, 80)
        image_label.setScaledContents(True)
        image_label.setStyleSheet("""
            QLabel {
                border: 1px solid #f1f3f4;
                border-radius: 6px;
                background-color: #fafafa;
            }
        """)
        
        # 🆕 NEW: 優先使用MediaManager獲取本地圖片路徑
        local_image_path = None
        try:
            # 獲取當前帖子的post_id
            current_post = self.posts_data[self.current_index] if self.current_index < len(self.posts_data) else None
            current_post_id = current_post.get('id') if current_post else None
            
            if current_post_id:
                # 嘗試初始化MediaManager
                if not hasattr(self, 'media_manager'):
                    try:
                        from core.media_manager import MediaManager
                        from database.models import ThreadsDatabase
                        db = ThreadsDatabase()
                        self.media_manager = MediaManager(db_manager=db)
                    except Exception as e:
                        print(f"對話框初始化MediaManager失敗: {e}")
                
                # 獲取本地圖片路徑
                if hasattr(self, 'media_manager') and self.media_manager:
                    local_image_path = self.media_manager.get_local_media_path(image_url, current_post_id)
                    
        except Exception as e:
            print(f"對話框獲取本地圖片路徑時出錯: {e}")
        
        # 嘗試載入圖片
        try:
            if local_image_path and os.path.exists(local_image_path):
                # 🆕 優先載入本地圖片
                pixmap = QPixmap(local_image_path)
                if not pixmap.isNull():
                    image_label.setPixmap(pixmap)
                    print(f"✅ 對話框成功載入本地圖片: {local_image_path}")
                else:
                    image_label.setText("💾")
                image_label.setStyleSheet("""
                    QLabel {
                        border: 1px solid #f1f3f4;
                        border-radius: 6px;
                        background-color: #fafafa;
                            color: #ea4335;
                        font-size: 18px;
                    }
                """)
                    
            elif image_url.startswith(('file://', '/')) or not image_url.startswith(('http://', 'https://')):
                # 嘗試作為本地文件路徑載入
                local_path = image_url.replace('file://', '') if image_url.startswith('file://') else image_url
                pixmap = QPixmap(local_path)
                if not pixmap.isNull():
                    image_label.setPixmap(pixmap)
                    print(f"✅ 對話框成功載入本地文件: {local_path}")
                else:
                    image_label.setText("🖼️")
                    image_label.setStyleSheet("""
                        QLabel {
                            border: 1px solid #f1f3f4;
                            border-radius: 6px;
                            background-color: #fafafa;
                            color: #ea4335;
                            font-size: 18px;
                        }
                    """)
            else:
                # 網路圖片 - 顯示提示而不下載
                image_label.setText("🌐")
                image_label.setStyleSheet("""
                    QLabel {
                        border: 1px solid #f1f3f4;
                        border-radius: 6px;
                        background-color: #fafafa;
                        color: #fbbc04;
                        font-size: 18px;
                    }
                """)
                image_label.setToolTip("網路圖片（已停用自動下載，請使用爬蟲下載到本地）")
                
        except Exception as e:
            image_label.setText("❌")
            image_label.setStyleSheet("""
                QLabel {
                    border: 1px solid #f1f3f4;
                    border-radius: 6px;
                    background-color: #fafafa;
                    color: #ea4335;
                    font-size: 18px;
                }
            """)
            print(f"載入對話框圖片失敗: {e}")
        
        # URL 標籤 - 顯示本地路徑或原始URL
        display_path = local_image_path if local_image_path else image_url
        url_display = display_path[-15:] if len(display_path) > 15 else display_path
        url_label = QLabel(url_display)
        url_label.setAlignment(Qt.AlignCenter)
        url_label.setStyleSheet("""
            QLabel {
                font-size: 9px;
                color: #5f6368;
                background: transparent;
                border: none;
                margin: 0;
                padding: 0;
            }
        """)
        url_label.setToolTip(image_url)
        
        layout.addWidget(image_label)
        layout.addWidget(url_label)
        
        return widget
    
    def prev_post(self):
        """上一篇爆文"""
        if self.current_index > 0:
            self.current_index -= 1
            self.load_current_post()
    
    def next_post(self):
        """下一篇爆文"""
        if self.current_index < len(self.posts_data) - 1:
            self.current_index += 1
            self.load_current_post()
    
    def send_current_to_creation(self):
        """發送當前爆文到內容創作"""
        current_content = self.content_text.toPlainText()
        if current_content and self.parent_tab:
            try:
                if self.parent_tab.parent and hasattr(self.parent_tab.parent, 'switch_to_creation_with_content'):
                    self.parent_tab.parent.switch_to_creation_with_content(current_content)
                    QMessageBox.information(self, "成功", "已發送到內容創作頁面！")
                else:
                    QMessageBox.information(self, "提示", f"內容已複製:\n\n{current_content[:100]}...")
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"發送到內容創作時出錯: {str(e)}")
