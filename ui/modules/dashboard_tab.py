#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
儀表板標籤頁模組 - 現代化Apple風格設計
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QGroupBox, QFrame, QGraphicsDropShadowEffect,
                            QSizePolicy, QSpacerItem)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPixmap, QKeySequence
from PyQt5.QtSvg import QSvgWidget
import os

class DashboardTab(QWidget):
    """儀表板標籤頁 - 現代化Apple風格設計"""
    
    def __init__(self, parent=None, db_manager=None, brand_manager=None):
        super().__init__(parent)
        self.parent = parent
        self.db_manager = db_manager
        self.brand_manager = brand_manager
        
        # 從父組件獲取樣式顏色
        if parent and hasattr(parent, 'brand_color'):
            self.brand_color = parent.brand_color
            self.secondary_color = parent.secondary_color
            self.accent_color = parent.accent_color
            self.text_color = parent.text_color
            self.panel_color = parent.panel_color
        else:
            # 默認顏色
            self.brand_color = "#1E6E5F"
            self.secondary_color = "#4BAEA0"
            self.accent_color = "#F39C12"
            self.text_color = "#2C3E50"
            self.panel_color = "#FFFFFF"
        
        # 儲存統計部件的引用
        self.stats_widgets = {}
        
        # 設置鍵盤焦點
        self.setFocusPolicy(Qt.StrongFocus)
        
        self.setup_ui()
        
        # 初始化時刷新統計數據
        QTimer.singleShot(500, self.refresh_stats)
    
    def keyPressEvent(self, event):
        """處理鍵盤事件 - 左右鍵控制分頁"""
        # Ctrl + 左右鍵：切換主標籤頁（與brand_tab保持一致）
        if event.modifiers() == Qt.ControlModifier:
            if self.parent and hasattr(self.parent, 'main_content'):
                current_index = self.parent.main_content.currentIndex()
                total_tabs = self.parent.main_content.count()
                
                if event.key() == Qt.Key_Left:
                    # Ctrl+左鍵：切換到上一個標籤
                    new_index = (current_index - 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                elif event.key() == Qt.Key_Right:
                    # Ctrl+右鍵：切換到下一個標籤
                    new_index = (current_index + 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                else:
                    super().keyPressEvent(event)
            else:
                super().keyPressEvent(event)
        # 單純左右鍵：也切換主標籤頁（儀表板沒有子分頁）
        elif event.key() in (Qt.Key_Left, Qt.Key_Right):
            if self.parent and hasattr(self.parent, 'main_content'):
                current_index = self.parent.main_content.currentIndex()
                total_tabs = self.parent.main_content.count()
                
                if event.key() == Qt.Key_Left:
                    # 左鍵：切換到上一個標籤
                    new_index = (current_index - 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                elif event.key() == Qt.Key_Right:
                    # 右鍵：切換到下一個標籤
                    new_index = (current_index + 1) % total_tabs
                    self.parent.main_content.setCurrentIndex(new_index)
                    event.accept()
                else:
                    super().keyPressEvent(event)
            else:
                super().keyPressEvent(event)
        else:
            super().keyPressEvent(event)
    
    def setup_ui(self):
        """設置現代化UI界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(24)
        layout.setContentsMargins(32, 32, 32, 32)
        
        # 頂部歡迎區域
        welcome_section = self.create_welcome_section()
        layout.addWidget(welcome_section)
        
        # 統計概覽區域
        stats_section = self.create_stats_section()
        layout.addWidget(stats_section)
        
        # 快速操作區域
        actions_section = self.create_actions_section()
        layout.addWidget(actions_section)
        
        layout.addStretch()
    
    def create_welcome_section(self):
        """創建歡迎區域 - Apple風格帶Logo"""
        section = QWidget()
        section.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 20px;
                border: none;
            }
        """)
        
        # 添加陰影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 30))
        shadow.setOffset(0, 4)
        section.setGraphicsEffect(shadow)
        
        layout = QVBoxLayout(section)
        layout.setContentsMargins(40, 32, 40, 32)
        layout.setSpacing(16)
        
        # Logo和標題區域
        title_container = QWidget()
        title_layout = QHBoxLayout(title_container)
        title_layout.setAlignment(Qt.AlignCenter)
        title_layout.setSpacing(16)
        
        # Logo圖片
        logo_widget = None
        svg_path = "assets/images/attlab-logo-lightbg-color-06.svg"
        png_path = "logo.png"  # 備用的PNG文件
        
        if os.path.exists(svg_path):
            # 使用SVG logo（優先選擇）
            logo_widget = QSvgWidget(svg_path)
            logo_widget.setFixedSize(64, 36) #114:64 or 64: 36
        elif os.path.exists(png_path):
            # 使用PNG logo作為備用
            logo_label = QLabel()
            pixmap = QPixmap(png_path)
            scaled_pixmap = pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label.setPixmap(scaled_pixmap)
            logo_widget = logo_label
        
        if logo_widget:
            title_layout.addWidget(logo_widget)
        
        # 主標題
        title_label = QLabel("attlab內容創作系統")
        title_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 32px;
                font-weight: 700;
                margin: 0;
            }
        """)
        title_layout.addWidget(title_label)
        
        layout.addWidget(title_container)
        
        # 副標題
        subtitle_label = QLabel("AI驅動的內容創作與分析平台")
        subtitle_label.setAlignment(Qt.AlignCenter)
        subtitle_label.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 16px;
                font-weight: 400;
                margin: 0;
            }
        """)
        layout.addWidget(subtitle_label)
        
        # 狀態指示器
        status_layout = QHBoxLayout()
        status_layout.setAlignment(Qt.AlignCenter)
        status_layout.setSpacing(12)
        
        status_dot = QLabel("●")
        status_dot.setStyleSheet("color: #34c759; font-size: 12px;")
        status_text = QLabel("系統運行正常")
        status_text.setStyleSheet("color: #86868b; font-size: 14px; font-weight: 500;")
        
        status_layout.addWidget(status_dot)
        status_layout.addWidget(status_text)
        
        layout.addLayout(status_layout)
        
        return section
    
    def create_stats_section(self):
        """創建統計概覽區域 - Apple風格重新設計"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(32)  # Apple風格的大間距
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 區域標題 - Apple風格
        title_label = QLabel("系統概覽")
        title_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 22px;
                font-weight: 600;
                margin: 0;
                background: transparent;
                letter-spacing: -0.5px;
            }
        """)
        layout.addWidget(title_label)
        
        # 統計卡片容器 - Apple風格網格
        cards_container = QWidget()
        cards_container.setFixedHeight(200)  # 精確高度控制
        cards_layout = QHBoxLayout(cards_container)
        cards_layout.setSpacing(24)  # Apple標準間距
        cards_layout.setContentsMargins(0, 0, 0, 0)
        
        # 初始化統計數據
        try:
            db_stats = self.get_db_stats()
            post_count = str(db_stats.get('total_posts', 0))
            viral_count = str(db_stats.get('viral_posts', 0))
        except Exception as e:
            print(f"獲取統計數據時出錯: {e}")
            post_count = "0"
            viral_count = "0"
        
        brand_count = self.get_brands_count()
        
        # 創建Apple風格統計卡片
        self.stats_widgets = {
            'brand_count': self.create_apple_stat_card("品牌數量", brand_count, "", "#007aff"),
            'post_count': self.create_apple_stat_card("總帖子數", post_count, "篇", "#34c759"),
            'viral_count': self.create_apple_stat_card("爆文數量", viral_count, "篇", "#ff9500"),
            'creation_count': self.create_apple_stat_card("創作次數", "0", "次", "#af52de")
        }
        
        for widget in self.stats_widgets.values():
            cards_layout.addWidget(widget)
        
        layout.addWidget(cards_container)
        
        return section
    
    def create_apple_stat_card(self, title, value, unit, accent_color):
        """創建Apple風格統計卡片"""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(255, 255, 255, 0.8);
                border: none;
                border-radius: 20px;
            }}
        """)
        
        # Apple風格微妙陰影
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 8))  # 極淡的陰影
        shadow.setOffset(0, 6)
        card.setGraphicsEffect(shadow)
        
        # 主佈局 - Apple風格間距
        layout = QVBoxLayout(card)
        layout.setSpacing(0)
        layout.setContentsMargins(28, 24, 28, 24)  # Apple風格內邊距
        layout.setAlignment(Qt.AlignCenter)
        
        # 數值容器
        value_container = QWidget()
        value_container.setStyleSheet("background: transparent;")
        value_layout = QVBoxLayout(value_container)
        value_layout.setSpacing(0)
        value_layout.setContentsMargins(0, 0, 0, 0)
        value_layout.setAlignment(Qt.AlignCenter)
        
        # 主數值 - Apple風格字體
        value_label = QLabel(value)
        value_label.setStyleSheet(f"""
            QLabel {{
                color: {accent_color};
                font-size: 36px;
                font-weight: 700;
                margin: 0;
                background: transparent;
                letter-spacing: -1px;
            }}
        """)
        value_label.setAlignment(Qt.AlignCenter)
        value_layout.addWidget(value_label)
        
        layout.addWidget(value_container)
        layout.addSpacing(16)  # Apple風格間距
        
        # 文字描述區域
        text_container = QWidget()
        text_container.setStyleSheet("background: transparent;")
        text_layout = QVBoxLayout(text_container)
        text_layout.setSpacing(2)  # 緊密間距
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setAlignment(Qt.AlignCenter)
        
        # 標題 - Apple風格
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                color: #8e8e93;
                font-size: 13px;
                font-weight: 500;
                margin: 0;
                background: transparent;
                letter-spacing: -0.2px;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        text_layout.addWidget(title_label)
        
        # 單位標籤（如果有）
        if unit:
            unit_label = QLabel(unit)
            unit_label.setStyleSheet("""
                QLabel {
                    color: #c7c7cc;
                    font-size: 11px;
                    font-weight: 400;
                    margin: 0;
                    background: transparent;
                    letter-spacing: -0.1px;
                }
            """)
            unit_label.setAlignment(Qt.AlignCenter)
            text_layout.addWidget(unit_label)
        
        layout.addWidget(text_container)
        
        # Apple風格尺寸
        card.setFixedHeight(180)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        return card
    
    def create_actions_section(self):
        """創建快速操作區域 - Apple風格重新設計"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setSpacing(32)  # Apple風格大間距
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 區域標題 - Apple風格
        title_label = QLabel("快速操作")
        title_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 22px;
                font-weight: 600;
                margin: 0;
                background: transparent;
                letter-spacing: -0.5px;
            }
        """)
        layout.addWidget(title_label)
        
        # 操作按鈕容器 - Apple風格網格
        buttons_container = QWidget()
        buttons_container.setFixedHeight(140)  # 精確高度控制
        buttons_layout = QHBoxLayout(buttons_container)
        buttons_layout.setSpacing(20)  # Apple標準間距
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        
        # 創建Apple風格操作按鈕
        crawl_btn = self.create_apple_action_button(
            "🔍", "資料採集", "爬取最新社群媒體內容", "#007aff"
        )
        crawl_btn.clicked.connect(lambda: self.change_tab(2))
        
        analyze_btn = self.create_apple_action_button(
            "🧠", "調性分析", "AI智能分析與二創功能", "#34c759"
        )
        analyze_btn.clicked.connect(lambda: self.change_tab(3))
        
        create_btn = self.create_apple_action_button(
            "✨", "內容創作", "生成原創內容", "#ff9500"
        )
        create_btn.clicked.connect(lambda: self.change_tab(4))
        
        refresh_btn = self.create_apple_action_button(
            "↻", "刷新數據", "更新系統統計信息", "#8e8e93"
        )
        refresh_btn.clicked.connect(self.refresh_stats)
        
        buttons_layout.addWidget(crawl_btn)
        buttons_layout.addWidget(analyze_btn)
        buttons_layout.addWidget(create_btn)
        buttons_layout.addWidget(refresh_btn)
        
        layout.addWidget(buttons_container)
        
        return section
    
    def create_apple_action_button(self, icon, title, description, color):
        """創建Apple風格操作按鈕"""
        button = QPushButton()
        button.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(255, 255, 255, 0.7);
                border: 1px solid rgba(0, 0, 0, 0.04);
                border-radius: 18px;
                padding: 0px;
                margin: 0px;
            }}
            QPushButton:hover {{
                background-color: rgba(255, 255, 255, 0.9);
                border-color: rgba({self.hex_to_rgb(color)}, 0.2);
            }}
            QPushButton:pressed {{
                background-color: rgba(255, 255, 255, 0.6);
                border-color: rgba({self.hex_to_rgb(color)}, 0.3);
            }}
        """)
        
        # Apple風格微妙陰影
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 6))  # 極淡的陰影
        shadow.setOffset(0, 4)
        button.setGraphicsEffect(shadow)
        
        # Apple風格佈局
        layout = QVBoxLayout(button)
        layout.setSpacing(8)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setAlignment(Qt.AlignCenter)
        
        # 圖標 - Apple風格
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-size: 20px;
                margin: 0;
                background: transparent;
                font-weight: 400;
            }}
        """)
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        # 標題 - Apple風格，增大字體
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 16px;
                font-weight: 600;
                margin: 0;
                background: transparent;
                letter-spacing: -0.3px;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 描述 - Apple風格，增大字體，不換行
        desc_label = QLabel(description)
        desc_label.setStyleSheet("""
            QLabel {
                color: #8e8e93;
                font-size: 12px;
                font-weight: 400;
                margin: 0;
                background: transparent;
                letter-spacing: -0.1px;
                line-height: 1.0;
            }
        """)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setWordWrap(False)  # 禁止換行
        layout.addWidget(desc_label)
        
        # Apple風格尺寸
        button.setFixedHeight(120)
        button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        return button
    
    def hex_to_rgb(self, hex_color):
        """將十六進制顏色轉換為RGB字符串"""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        return f"{r}, {g}, {b}"
    
    def change_tab(self, index):
        """切換標籤頁"""
        if self.parent and hasattr(self.parent, 'main_content'):
            self.parent.main_content.setCurrentIndex(index)
    
    def update_stat_widget(self, widget, value):
        """更新統計部件的數值"""
        try:
            # 找到數值標籤（第一個子部件是value_container）
            layout = widget.layout()
            if layout and layout.count() >= 1:
                # 獲取第一個子部件（value_container）
                value_container_item = layout.itemAt(0)
                if value_container_item and value_container_item.widget():
                    value_container = value_container_item.widget()
                    value_container_layout = value_container.layout()
                    
                    if value_container_layout and value_container_layout.count() >= 1:
                        # 獲取數值標籤（value_container的第一個子部件）
                        value_label_item = value_container_layout.itemAt(0)
                        if value_label_item and value_label_item.widget():
                            value_label = value_label_item.widget()
                            if isinstance(value_label, QLabel):
                                value_label.setText(str(value))
                                print(f"✅ 統計數值已更新: {value}")
                                return
                                
            print(f"❌ 無法找到統計部件的數值標籤")
        except Exception as e:
            print(f"更新統計部件時出錯: {e}")
            
    def refresh_stats(self):
        """刷新儀表板統計數據 - 強化版本"""
        try:
            print("🔄 開始刷新儀表板統計數據...")
            
            # 獲取最新統計資料
            db_stats = self.get_db_stats()
            post_count = str(db_stats.get('total_posts', 0))
            viral_count = str(db_stats.get('viral_posts', 0))
            
            print(f"📊 獲取到統計數據 - 總帖子: {post_count}, 爆文: {viral_count}")
            
            # 更新顯示
            if hasattr(self, 'stats_widgets') and self.stats_widgets:
                if 'post_count' in self.stats_widgets:
                    old_value = self.get_current_stat_value(self.stats_widgets['post_count'])
                    self.update_stat_widget(self.stats_widgets['post_count'], post_count)
                    print(f"📝 總帖子數: {old_value} → {post_count}")
                    
                if 'viral_count' in self.stats_widgets:
                    old_value = self.get_current_stat_value(self.stats_widgets['viral_count'])
                    self.update_stat_widget(self.stats_widgets['viral_count'], viral_count)
                    print(f"🔥 爆文數量: {old_value} → {viral_count}")
                
                # 獲取品牌數量
                if 'brand_count' in self.stats_widgets:
                    brand_count = self.get_brands_count()
                    old_value = self.get_current_stat_value(self.stats_widgets['brand_count'])
                    self.update_stat_widget(self.stats_widgets['brand_count'], brand_count)
                    print(f"🏢 品牌數量: {old_value} → {brand_count}")
                
                # 獲取創作次數（從polished_posts表）
                if 'creation_count' in self.stats_widgets:
                    creation_count = self.get_creation_count()
                    old_value = self.get_current_stat_value(self.stats_widgets['creation_count'])
                    self.update_stat_widget(self.stats_widgets['creation_count'], creation_count)
                    print(f"✨ 創作次數: {old_value} → {creation_count}")
                
            else:
                print("❌ stats_widgets 未初始化或為空")
                
            if self.parent and hasattr(self.parent, 'statusBar'):
                self.parent.statusBar().showMessage("✅ 統計數據已刷新", 3000)
                
            print("✅ 統計數據刷新完成")
            
        except Exception as e:
            error_msg = f"刷新儀表板統計數據時出錯: {e}"
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            
            if self.parent and hasattr(self.parent, 'statusBar'):
                self.parent.statusBar().showMessage(f"刷新統計數據時出錯: {str(e)}", 5000)
    
    def get_current_stat_value(self, widget):
        """獲取當前統計部件的數值（用於調試）"""
        try:
            layout = widget.layout()
            if layout and layout.count() >= 1:
                value_container_item = layout.itemAt(0)
                if value_container_item and value_container_item.widget():
                    value_container = value_container_item.widget()
                    value_container_layout = value_container.layout()
                    
                    if value_container_layout and value_container_layout.count() >= 1:
                        value_label_item = value_container_layout.itemAt(0)
                        if value_label_item and value_label_item.widget():
                            value_label = value_label_item.widget()
                            if isinstance(value_label, QLabel):
                                return value_label.text()
            return "未知"
        except:
            return "錯誤"
    
    def get_creation_count(self):
        """獲取創作次數（從polished_posts表）"""
        count = 0
        try:
            if self.db_manager:
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM polished_posts")
                count = cursor.fetchone()[0]
                print(f"從polished_posts表獲取到 {count} 次創作")
        except Exception as e:
            print(f"獲取創作次數時出錯: {e}")
        
        return str(count)
    
    def get_db_stats(self):
        """獲取資料庫統計數據"""
        stats = {
            'total_posts': 0,
            'viral_posts': 0
        }
        
        try:
            if self.db_manager:
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                
                # 獲取帖子總數
                cursor.execute("SELECT COUNT(*) FROM posts")
                stats['total_posts'] = cursor.fetchone()[0]
                
                # 獲取爆文總數
                cursor.execute("SELECT COUNT(*) FROM viral_posts")
                stats['viral_posts'] = cursor.fetchone()[0]
        except Exception as e:
            print(f"獲取資料庫統計時出錯: {e}")
        
        return stats
    
    def get_brands_count(self):
        """獲取品牌數量"""
        count = 0
        
        # 先嘗試從品牌管理器獲取
        if self.brand_manager and hasattr(self.brand_manager, 'get_all_brands'):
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