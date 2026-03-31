from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QTextEdit, QLineEdit, QLabel, QGroupBox, QSpinBox,
                            QComboBox, QTabWidget, QFormLayout, QCheckBox,
                            QMessageBox, QSplitter, QListWidget, QListWidgetItem,
                            QDialog, QDialogButtonBox, QScrollArea, QFrame,
                            QButtonGroup, QRadioButton, QSlider, QProgressBar,
                            QTreeWidget, QTreeWidgetItem, QToolButton, QMenu,
                            QAction, QApplication, QGridLayout, QSizePolicy)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor
import os
import yaml
import json
from datetime import datetime
import uuid
import re


class DimensionSelector(QWidget):
    """多維度選擇器組件 - 簡化版"""
    
    def __init__(self, dimension_name, options, parent=None):
        super().__init__(parent)
        self.dimension_name = dimension_name
        self.options = options
        self.selected_options = set()
        self.is_collapsed = True  # 預設收折
        self.is_show_selected_mode = False  # 顯示選中模式狀態
        self.filtered_options = options.copy()
        self.parent_container = parent
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 主容器 - 卡片式設計
        self.main_container = QFrame()
        self.main_container.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #E8E8E8;
                border-radius: 8px;
                margin: 3px 0px;
            }
            QFrame:hover {
                border-color: #1E6E5F;
            }
        """)
        container_layout = QVBoxLayout(self.main_container)
        container_layout.setContentsMargins(12, 12, 12, 12)
        container_layout.setSpacing(8)
        
        # 標題區域 - 固定高度設計
        self.header_widget = QWidget()
        self.header_widget.setFixedHeight(32)  # 固定標題高度
        header_layout = QHBoxLayout(self.header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(6)  # 減少間距，更緊湊
        
        # 維度標題
        self.title_label = QLabel(self.dimension_name)
        self.title_label.setStyleSheet("""
            QLabel {
                font-weight: 600; 
                font-size: 14px; 
                color: #2C3E50;
                padding: 0px;
            }
        """)
        header_layout.addWidget(self.title_label)
        
        # 選中數量顯示
        self.count_label = QLabel("(0)")
        self.count_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #95A5A6;
                font-weight: normal;
            }
        """)
        header_layout.addWidget(self.count_label)
        
        header_layout.addStretch()
        
        # 操作按鈕 - 緊湊排列
        self.select_all_btn = self.create_icon_button("全選", "#27AE60", "☐")
        self.select_all_btn.clicked.connect(self.select_all)
        header_layout.addWidget(self.select_all_btn)
        
        self.clear_btn = self.create_icon_button("清空", "#E74C3C", "×")
        self.clear_btn.clicked.connect(self.clear_all)
        header_layout.addWidget(self.clear_btn)
        
        self.random_btn = self.create_icon_button("隨機", "#F39C12", "⚡")
        self.random_btn.clicked.connect(self.random_select)
        header_layout.addWidget(self.random_btn)
        
        # 收摺/展開按鈕
        self.toggle_btn = self.create_icon_button("展開", "#95A5A6", "▼")
        self.toggle_btn.clicked.connect(self.toggle_collapse)
        header_layout.addWidget(self.toggle_btn)
        
        container_layout.addWidget(self.header_widget)
        
        # 選項列表容器 - 預設隱藏
        self.options_container = QWidget()
        self.options_layout = QVBoxLayout(self.options_container)
        self.options_layout.setContentsMargins(0, 4, 0, 0)
        self.options_layout.setSpacing(2)
        
        self.checkboxes = []
        self.create_option_checkboxes()
        
        # 滾動區域 - 自適應高度設計
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidget(self.options_container)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #FAFAFA;
                border-radius: 6px;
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
        
        # 設置初始高度
        self.update_scroll_height()
        self.scroll_area.setVisible(False)  # 預設隱藏
        
        container_layout.addWidget(self.scroll_area)
        layout.addWidget(self.main_container)
    
    def create_icon_button(self, tooltip, color, icon_text):
        """創建極簡 outline 風格按鈕"""
        btn = QPushButton(icon_text)
        btn.setFixedSize(20, 20)  # 統一尺寸，更緊湊
        btn.setToolTip(tooltip)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 9px;
                font-weight: 500;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }}
            QPushButton:pressed {{
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }}
        """)
        return btn
    
    def update_scroll_height(self):
        """根據顯示內容自適應高度 - 15項以內完全顯示"""
        visible_count = sum(1 for checkbox in self.checkboxes if checkbox.isVisible())
        
        if visible_count == 0:
            # 沒有可見項目時，設置最小高度
            self.scroll_area.setMaximumHeight(40)
            self.scroll_area.setMinimumHeight(40)
        else:
            # 根據可見項目數量計算高度
            height = visible_count * 28 + 16  # 每項28px + 16px邊距
            
            if visible_count <= 15:
                # 15項以內完全顯示，不需要滾動
                self.scroll_area.setMaximumHeight(height)
                self.scroll_area.setMinimumHeight(height)
            else:
                # 超過15項時，固定顯示15項的高度，其餘滾動
                max_display_height = 15 * 28 + 16  # 15項的高度
                self.scroll_area.setMaximumHeight(max_display_height)
                self.scroll_area.setMinimumHeight(max_display_height)
    
    def create_option_checkboxes(self):
        """創建選項複選框 - 緊湊設計"""
        # 清空現有的複選框
        for checkbox in self.checkboxes:
            checkbox.setParent(None)
        self.checkboxes.clear()
        
        # 創建新的複選框
        for option in self.filtered_options:
            checkbox = QCheckBox(option)
            checkbox.setStyleSheet("""
                QCheckBox {
                    font-size: 13px;
                    padding: 4px 6px;
                    spacing: 6px;
                    color: #2C3E50;
                }
                QCheckBox::indicator {
                    width: 14px;
                    height: 14px;
                    border-radius: 2px;
                }
                QCheckBox::indicator:unchecked {
                    border: 1px solid #BDC3C7;
                    background-color: white;
                }
                QCheckBox::indicator:checked {
                    background-color: #1E6E5F;
                    border: 1px solid #1E6E5F;
                }
                QCheckBox:hover {
                    background-color: #F8F9FA;
                    border-radius: 3px;
                }
            """)
            checkbox.stateChanged.connect(self.on_option_changed)
            self.options_layout.addWidget(checkbox)
            self.checkboxes.append(checkbox)
        
        self.update_selected_state()
        self.update_count_display()
    
    def update_selected_state(self):
        """更新選中狀態"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(checkbox.text() in self.selected_options)
    
    def update_count_display(self):
        """更新選中數量顯示"""
        count = len(self.selected_options)
        total = len(self.options)
        self.count_label.setText(f"({count}/{total})")
        
        # 根據選中數量改變顏色
        if count == 0:
            color = "#95A5A6"
        elif count == total:
            color = "#27AE60"
        else:
            color = "#3498DB"
        
        self.count_label.setStyleSheet(f"""
            QLabel {{
                font-size: 12px;
                color: {color};
                font-weight: 500;
            }}
        """)
    
    def toggle_collapse(self):
        """切換收摺/展開狀態"""
        self.is_collapsed = not self.is_collapsed
        
        if self.is_collapsed:
            # 收摺狀態
            self.scroll_area.setVisible(False)
            self.toggle_btn.setText("▼")
            self.toggle_btn.setToolTip("展開")
        else:
            # 展開狀態
            self.scroll_area.setVisible(True)
            self.toggle_btn.setText("▲")
            self.toggle_btn.setToolTip("收摺")
            
            # 更新高度以適應當前顯示的內容
            self.update_scroll_height()
    
    def on_option_changed(self):
        """選項變更時更新選中集合"""
        self.selected_options.clear()
        for checkbox in self.checkboxes:
            if checkbox.isChecked():
                self.selected_options.add(checkbox.text())
        self.update_count_display()
        
        # 如果在顯示選中模式下，需要更新顯示
        if self.is_show_selected_mode:
            self.apply_show_selected_filter()
    
    def select_all(self):
        """全選當前顯示的選項"""
        for checkbox in self.checkboxes:
            if checkbox.isVisible():
                checkbox.setChecked(True)
    
    def clear_all(self):
        """清空選擇"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(False)
    
    def random_select(self):
        """隨機選擇1-3個選項"""
        import random
        self.clear_all()
        visible_checkboxes = [cb for cb in self.checkboxes if cb.isVisible()]
        if visible_checkboxes:
            count = random.randint(1, min(3, len(visible_checkboxes)))
            selected_checkboxes = random.sample(visible_checkboxes, count)
            for checkbox in selected_checkboxes:
                checkbox.setChecked(True)
    
    def get_selected(self):
        """獲取選中的選項"""
        return list(self.selected_options)
    
    def set_selected(self, options):
        """設置選中的選項"""
        self.selected_options = set(options)
        self.update_selected_state()
        self.update_count_display()

    def toggle_show_selected_mode(self):
        """切換顯示選中模式"""
        self.is_show_selected_mode = not self.is_show_selected_mode
        
        if self.is_show_selected_mode:
            # 進入顯示選中模式
            self.apply_show_selected_filter()
        else:
            # 退出顯示選中模式，顯示全部
            self.show_all_options()
        
        # 更新高度以適應新的顯示內容
        self.update_scroll_height()
    
    def apply_show_selected_filter(self):
        """應用顯示選中過濾器"""
        for checkbox in self.checkboxes:
            checkbox.setVisible(checkbox.isChecked())
    
    def show_all_options(self):
        """顯示全部選項"""
        for checkbox in self.checkboxes:
            checkbox.setVisible(True)


class ContentCard(QFrame):
    """內容卡片組件 - 完全自適應版"""
    
    edit_requested = pyqtSignal(dict)
    delete_requested = pyqtSignal(dict)
    
    def __init__(self, content_data, parent=None):
        super().__init__(parent)
        self.content_data = content_data
        self.is_expanded = False
        self.setup_ui()
    
    def setup_ui(self):
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #E8E8E8;
                border-radius: 8px;
                margin: 4px 0px;
            }
            QFrame:hover {
                border-color: #1E6E5F;
            }
        """)
        
        # 設置大小策略，確保完全自適應
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)  # 減少邊距以節省空間
        layout.setSpacing(8)
        
        # 標題和操作按鈕 - 響應式設計
        header_layout = QHBoxLayout()
        header_layout.setSpacing(4)  # 減少按鈕間距
        
        title_label = QLabel(f"內容 #{self.content_data.get('index', 1)}")
        title_label.setStyleSheet("font-weight: 600; font-size: 14px; color: #2C3E50;")
        # 設置標題的大小策略，允許收縮
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        header_layout.addWidget(title_label)
        
        # 按鈕容器 - 使用更緊湊的設計
        buttons_widget = QWidget()
        buttons_layout = QHBoxLayout(buttons_widget)
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        buttons_layout.setSpacing(3)  # 更緊湊的按鈕間距
        
        # 展開/收合按鈕 - 響應式尺寸
        self.expand_btn = QPushButton("展開")
        self.expand_btn.setMinimumSize(45, 26)  # 設置最小尺寸
        self.expand_btn.setMaximumSize(60, 30)  # 設置最大尺寸
        self.expand_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.expand_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 1px 4px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        self.expand_btn.clicked.connect(self.toggle_expand)
        buttons_layout.addWidget(self.expand_btn)
        
        # 操作按鈕 - 響應式尺寸
        save_btn = QPushButton("儲存")
        save_btn.setMinimumSize(45, 26)
        save_btn.setMaximumSize(60, 30)
        save_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 1px 4px;
            }
            QPushButton:hover {
                background-color: #F0FDF4;
                border-color: #16A34A;
                color: #16A34A;
            }
            QPushButton:pressed {
                background-color: #DCFCE7;
                border-color: #16A34A;
                color: #16A34A;
            }
        """)
        save_btn.clicked.connect(lambda: self.save_single_content())
        
        edit_btn = QPushButton("編輯")
        edit_btn.setMinimumSize(45, 26)
        edit_btn.setMaximumSize(60, 30)
        edit_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        edit_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 1px 4px;
            }
            QPushButton:hover {
                background-color: #EFF6FF;
                border-color: #2563EB;
                color: #2563EB;
            }
            QPushButton:pressed {
                background-color: #DBEAFE;
                border-color: #2563EB;
                color: #2563EB;
            }
        """)
        edit_btn.clicked.connect(lambda: self.edit_requested.emit(self.content_data))
        
        delete_btn = QPushButton("刪除")
        delete_btn.setMinimumSize(45, 26)
        delete_btn.setMaximumSize(60, 30)
        delete_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 1px 4px;
            }
            QPushButton:hover {
                background-color: #FEF2F2;
                border-color: #DC2626;
                color: #DC2626;
            }
            QPushButton:pressed {
                background-color: #FEE2E2;
                border-color: #DC2626;
                color: #DC2626;
            }
        """)
        delete_btn.clicked.connect(lambda: self.delete_requested.emit(self.content_data))
        
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(edit_btn)
        buttons_layout.addWidget(delete_btn)
        
        # 設置按鈕容器的大小策略
        buttons_widget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        header_layout.addWidget(buttons_widget)
        
        layout.addLayout(header_layout)
        
        # 內容預覽 - 500字以內自動展開
        content_text = self.content_data.get('content', '')
        
        # 判斷內容長度，500字以內自動展開
        if len(content_text) <= 500:
            # 500字以內，直接顯示全部內容，不需要展開按鈕
            self.full_content = content_text
            self.preview_content = content_text
            self.has_more_content = False
            self.is_expanded = True  # 標記為已展開狀態
        else:
            # 超過500字，顯示前面部分內容
            self.full_content = content_text
            # 截取前400字作為預覽
            self.preview_content = content_text[:400] + "..."
            self.has_more_content = True
            self.is_expanded = False
        
        self.content_label = QLabel(self.preview_content)
        self.content_label.setWordWrap(True)  # 確保自動換行
        self.content_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)  # 完全自適應
        self.content_label.setStyleSheet("""
            QLabel {
                color: #34495E; 
                font-size: 13px; 
                line-height: 1.4;
                padding: 8px 0px;
                border: none;
            }
        """)
        layout.addWidget(self.content_label)
        
        # 更新展開按鈕狀態
        if not self.has_more_content:
            self.expand_btn.setVisible(False)  # 500字以內不顯示展開按鈕
        else:
            self.expand_btn.setText("展開")  # 超過500字顯示展開按鈕
        
        # 維度標籤 - 響應式設計
        dimensions_layout = QHBoxLayout()
        dimensions_layout.setSpacing(3)  # 減少間距
        dimensions = self.content_data.get('dimensions', {})
        
        tag_count = 0
        for dim_name, dim_values in dimensions.items():
            if dim_values and tag_count < 2:  # 在窄螢幕下只顯示2個標籤
                for value in dim_values[:1]:  # 每個維度只顯示第一個值
                    # 根據可用寬度動態調整標籤文字長度
                    display_text = f"{dim_name}: {value}"
                    if len(display_text) > 18:  # 在窄螢幕下進一步縮短
                        display_text = display_text[:15] + "..."
                    
                    tag_label = QLabel(display_text)
                    tag_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
                    tag_label.setStyleSheet("""
                        QLabel {
                            background-color: #ECF0F1;
                            color: #2C3E50;
                            padding: 2px 6px;
                            border-radius: 3px;
                            font-size: 9px;
                            font-weight: 500;
                            margin: 1px;
                        }
                    """)
                    dimensions_layout.addWidget(tag_label)
                    tag_count += 1
                    if tag_count >= 2:
                        break
        
        dimensions_layout.addStretch()
        layout.addLayout(dimensions_layout)
        
        # 設置最小寬度和高度
        self.setMinimumWidth(200)  # 確保在很窄的情況下也有最小寬度
        self.setMinimumHeight(100)
    
    def toggle_expand(self):
        """切換展開/收合狀態"""
        if not self.has_more_content:
            return
            
        self.is_expanded = not self.is_expanded
        
        if self.is_expanded:
            self.content_label.setText(self.full_content)
            self.expand_btn.setText("收合")
            # 展開時移除高度限制，讓卡片自適應
            self.setMaximumHeight(16777215)  # Qt的最大高度值
        else:
            self.content_label.setText(self.preview_content)
            self.expand_btn.setText("展開")
            # 收合時恢復合理的高度限制
            self.setMaximumHeight(300)
        
        # 強制更新佈局
        self.updateGeometry()
        self.adjustSize()

    def save_single_content(self):
        """保存單一內容"""
        # 移除這個舊方法，使用新的save_single_content方法
        pass

    def save_single_content(self, card_widget):
        """將單一生成的內容儲存到polished_posts表"""
        try:
            # 從卡片獲取內容
            content_text = ""
            
            # 查找卡片中的文本內容
            layout = card_widget.layout()
            if layout:
                for i in range(layout.count()):
                    item = layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        if isinstance(widget, QTextEdit):
                            content_text = widget.toPlainText()
                            break
                        elif isinstance(widget, QLabel) and widget.wordWrap():
                            content_text = widget.text()
                            # 移除HTML標籤
                            import re
                            content_text = re.sub('<[^<]+?>', '', content_text)
                            break
            
            if not content_text.strip():
                QMessageBox.warning(self, "錯誤", "找不到要儲存的內容")
                return
                
            # 確認儲存對話框
            reply = QMessageBox.question(
                self,
                "確認儲存",
                f"確定要將此內容儲存到創作文資料庫嗎？\n\n內容預覽：{content_text[:100]}{'...' if len(content_text) > 100 else ''}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply != QMessageBox.Yes:
                return
                
            # 生成唯一ID
            import uuid
            import datetime
            polished_id = str(uuid.uuid4())
            
            # 獲取當前選中的品牌
            brand_text = self.brand_selector.currentText()
            brand_id = None
            if brand_text != "選擇品牌...":
                brand_id = self.get_brand_id_from_display_text(brand_text)
            
            # 獲取原始爆文信息（如果有）
            original_text = ""
            if hasattr(self, 'current_viral_post') and self.current_viral_post:
                original_text = self.current_viral_post.get('text', '')
            
            created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 儲存到資料庫
            if not self.db_manager:
                QMessageBox.critical(self, "錯誤", "資料庫管理器未初始化")
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # 插入到polished_posts表
            cursor.execute("""
                INSERT INTO polished_posts 
                (id, post_id, original_text, polished_text, brand, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                polished_id,
                None,  # post_id為空，因為這是新創內容
                original_text,  # original_text存放原始爆文
                content_text,  # polished_text存放生成的內容
                brand_id,
                created_at,
                'draft'  # 預設狀態為草稿
            ))
            
            conn.commit()
            
            # 顯示成功訊息
            QMessageBox.information(self, "儲存成功", "內容已成功儲存到創作文資料庫！\n狀態：草稿")
            
            # 記錄日誌
            self.add_creation_log(f"💾 內容已儲存到資料庫：{content_text[:50]}...")
            
            # 通知父組件刷新統計數據
            if self.parent and hasattr(self.parent, 'refresh_dashboard_stats'):
                self.parent.refresh_dashboard_stats()
                
            print(f"✅ 內容已儲存到polished_posts - ID: {polished_id}")
            
        except Exception as e:
            error_msg = f"儲存內容時出錯: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "儲存失敗", error_msg)


class CreationTab(QWidget):
    """內容創作標籤頁 - 簡化版"""
    
    def __init__(self, parent=None, brand_manager=None):
        super().__init__(parent)
        self.parent = parent
        self.brand_manager = brand_manager
        
        # 品牌數據
        self.current_brand_id = None
        self.brand_dimensions = {}
        self.topics_pool = []
        
        # UI組件
        self.brand_selector = None
        self.dimension_selectors = {}
        self.topic_input = None
        self.reference_content_input = None
        self.generation_count_spin = None
        self.content_cards_layout = None
        self.generated_contents = []
        
        # 顯示選中模式狀態
        self.is_show_selected_mode = False
        
        # 設置鍵盤焦點，讓標籤頁能接收鍵盤事件
        self.setFocusPolicy(Qt.StrongFocus)
        
        self.setup_ui()
        self.load_initial_data()
    
    def setup_ui(self):
        """設置優化的三欄式UI界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        
        # 頂部品牌選擇 - 極簡設計
        brand_layout = QHBoxLayout()
        brand_label = QLabel("品牌:")
        brand_label.setStyleSheet("font-weight: 600; font-size: 14px; color: #2C3E50;")
        brand_layout.addWidget(brand_label)
        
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
        self.load_brands_for_creation()
        self.brand_selector.currentIndexChanged.connect(self.on_brand_changed)
        brand_layout.addWidget(self.brand_selector)
        brand_layout.addStretch()
        
        main_layout.addLayout(brand_layout)
        
        # 三欄式主要區域 - 完全響應式設計
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #E8E8E8;
                width: 2px;
            }
            QSplitter::handle:hover {
                background-color: #BDC3C7;
            }
        """)
        
        # 設置分割器的大小策略
        main_splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # 左欄：品牌維度選擇 (35%)
        self.create_dimensions_panel(main_splitter)
        
        # 中欄：主題設定與生成控制 (30%)
        self.create_topic_control_panel(main_splitter)
        
        # 右欄：生成內容管理 (35%)
        self.create_content_management_panel(main_splitter)
        
        # 設置分割器比例 - 使用比例而非固定像素
        # 這樣可以確保在任何螢幕寬度下都能正確分配
        main_splitter.setStretchFactor(0, 35)  # 左欄35%
        main_splitter.setStretchFactor(1, 30)  # 中欄30%
        main_splitter.setStretchFactor(2, 35)  # 右欄35%
        
        # 設置最小寬度，確保每欄都有基本的可用空間
        main_splitter.widget(0).setMinimumWidth(250)  # 左欄最小寬度
        main_splitter.widget(1).setMinimumWidth(200)  # 中欄最小寬度
        main_splitter.widget(2).setMinimumWidth(200)  # 右欄最小寬度
        
        main_layout.addWidget(main_splitter)
    
    def create_dimensions_panel(self, parent_splitter):
        """創建左欄：品牌維度選擇面板"""
        dimensions_widget = QWidget()
        dimensions_widget.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                border-radius: 6px;
            }
        """)
        
        layout = QVBoxLayout(dimensions_widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        
        # 標題區域 - 極簡設計
        title_layout = QHBoxLayout()
        title_label = QLabel("品牌維度")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 700;
                color: #1E6E5F;
                padding: 6px 0;
            }
        """)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        layout.addLayout(title_layout)
        
        # 全局操作區域 - 簡化版
        self.global_controls_group = QGroupBox("快捷操作")
        self.global_controls_group.setStyleSheet("""
            QGroupBox {
                font-size: 12px;
                font-weight: 600;
                color: #7F8C8D;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px 0 4px;
                background-color: #FAFAFA;
            }
        """)
        
        global_layout = QVBoxLayout(self.global_controls_group)
        global_layout.setSpacing(6)
        
        # 全局操作按鈕 - 第一行
        global_actions_layout1 = QHBoxLayout()
        
        reset_all_btn = QPushButton("重置")
        random_all_btn = QPushButton("隨機")
        save_template_btn = QPushButton("保存")
        
        # 一鍵展開/收合所有維度
        self.toggle_all_btn = QPushButton("全展開")
        self.all_expanded = False  # 追蹤全局展開狀態
        
        for btn in [reset_all_btn, random_all_btn, save_template_btn, self.toggle_all_btn]:
            btn.setFixedHeight(28)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6B7280;
                    border: 1px solid #E5E7EB;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: 500;
                    padding: 0px 8px;
                }
                QPushButton:hover {
                    background-color: #F9FAFB;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
                QPushButton:pressed {
                    background-color: #F3F4F6;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
            """)
        
        reset_all_btn.clicked.connect(self.reset_all_dimensions)
        random_all_btn.clicked.connect(self.random_all_dimensions)
        save_template_btn.clicked.connect(self.save_template)
        self.toggle_all_btn.clicked.connect(self.toggle_all_dimensions)
        
        global_actions_layout1.addWidget(reset_all_btn)
        global_actions_layout1.addWidget(random_all_btn)
        global_actions_layout1.addWidget(save_template_btn)
        global_actions_layout1.addWidget(self.toggle_all_btn)
        
        # 第二行：顯示選中切換按鈕
        global_actions_layout2 = QHBoxLayout()
        
        self.show_selected_btn = QPushButton("顯示選中")
        self.show_selected_btn.setFixedHeight(28)
        self.show_selected_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 500;
                padding: 0px 8px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        self.show_selected_btn.clicked.connect(self.toggle_show_selected_mode)
        
        global_actions_layout2.addWidget(self.show_selected_btn)
        global_actions_layout2.addStretch()
        
        global_layout.addLayout(global_actions_layout1)
        global_layout.addLayout(global_actions_layout2)
        layout.addWidget(self.global_controls_group)
        
        # 維度選擇器容器
        self.dimensions_scroll_area = QScrollArea()
        self.dimensions_container = QWidget()
        self.dimensions_layout = QVBoxLayout(self.dimensions_container)
        self.dimensions_layout.setSpacing(4)
        self.dimensions_layout.setContentsMargins(0, 0, 0, 0)
        
        self.dimensions_scroll_area.setWidget(self.dimensions_container)
        self.dimensions_scroll_area.setWidgetResizable(True)
        self.dimensions_scroll_area.setStyleSheet("""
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
        """)
        
        layout.addWidget(self.dimensions_scroll_area)
        
        parent_splitter.addWidget(dimensions_widget)
    
    def create_topic_control_panel(self, parent_splitter):
        """創建中欄：主題設定與生成控制面板"""
        control_widget = QWidget()
        control_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 6px;
            }
        """)
        
        layout = QVBoxLayout(control_widget)
        layout.setContentsMargins(20, 20, 20, 20)  # 增加邊距
        layout.setSpacing(16)  # 增加整體間距
        
        # 標題
        title_label = QLabel("主題設定與生成")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 700;
                color: #1E6E5F;
                padding: 6px 0;
                border-bottom: 1px solid #E8E8E8;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(title_label)
        
        # 主題輸入區 - 緊湊設計
        topic_group = QGroupBox("主題設定")
        topic_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: 600;
                color: #2C3E50;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px 0 6px;
                background-color: white;
            }
        """)
        topic_layout = QVBoxLayout(topic_group)
        topic_layout.setSpacing(10)  # 增加內部間距
        
        # 主題輸入框
        topic_layout.addWidget(QLabel("創作主題:"))
        self.topic_input = QLineEdit()
        self.topic_input.setPlaceholderText("輸入創作主題，如：勇敢離職、森林感悟...")
        self.topic_input.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #1E6E5F;
            }
        """)
        topic_layout.addWidget(self.topic_input)
        
        # 主題池快速選擇 - 緊湊設計
        topic_pool_layout = QHBoxLayout()
        topic_pool_layout.addWidget(QLabel("主題池:"))
        
        self.topic_pool_combo = QComboBox()
        self.topic_pool_combo.addItem("選擇預設主題...")
        self.topic_pool_combo.currentTextChanged.connect(self.on_topic_selected)
        self.topic_pool_combo.setStyleSheet("""
            QComboBox {
                padding: 6px 8px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
        """)
        topic_pool_layout.addWidget(self.topic_pool_combo)
        
        # 修復隨機按鈕文字被遮擋問題
        random_topic_btn = QPushButton("隨機")
        random_topic_btn.setFixedSize(55, 30)
        random_topic_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 500;
                padding: 2px 4px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        random_topic_btn.clicked.connect(self.select_random_topic)
        topic_pool_layout.addWidget(random_topic_btn)
        
        topic_layout.addLayout(topic_pool_layout)
        layout.addWidget(topic_group)
        
        # 參考內容區 - 第一個區塊：參考範例文 - 緊湊設計
        reference_group = QGroupBox("參考內容")
        reference_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: 600;
                color: #2C3E50;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px 0 6px;
                background-color: white;
            }
        """)
        reference_layout = QVBoxLayout(reference_group)
        reference_layout.setSpacing(10)  # 增加間距
        
        # 引入爆文按鈕
        import_layout = QHBoxLayout()
        import_layout.addWidget(QLabel("參考範例文:"))
        import_layout.addStretch()
        
        import_viral_btn = QPushButton("引入爆文")
        import_viral_btn.setFixedSize(70, 26)
        import_viral_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 2px 4px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        import_viral_btn.clicked.connect(self.import_viral_content)
        import_layout.addWidget(import_viral_btn)
        
        reference_layout.addLayout(import_layout)
        
        self.reference_content_input = QTextEdit()
        self.reference_content_input.setPlaceholderText("可貼上參考內容、關鍵字或範例文...")
        self.reference_content_input.setMaximumHeight(90)  # 增加高度
        self.reference_content_input.setStyleSheet("""
            QTextEdit {
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                padding: 8px;
                font-size: 12px;
                background-color: white;
            }
            QTextEdit:focus {
                border-color: #1E6E5F;
            }
        """)
        reference_layout.addWidget(self.reference_content_input)
        
        # 參考模式選擇 - 緊湊設計
        reference_mode_layout = QHBoxLayout()
        self.reference_mode_group = QButtonGroup()
        
        inspire_radio = QRadioButton("語感參考")
        inspire_radio.setChecked(True)
        integrate_radio = QRadioButton("融入內容")
        
        self.reference_mode_group.addButton(inspire_radio, 0)
        self.reference_mode_group.addButton(integrate_radio, 1)
        
        reference_mode_layout.addWidget(inspire_radio)
        reference_mode_layout.addWidget(integrate_radio)
        reference_mode_layout.addStretch()
        
        reference_layout.addLayout(reference_mode_layout)
        layout.addWidget(reference_group)
        
        # 補充說明區 - 第二個區塊 - 緊湊設計
        supplement_group = QGroupBox("補充說明")
        supplement_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: 600;
                color: #2C3E50;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px 0 6px;
                background-color: white;
            }
        """)
        supplement_layout = QVBoxLayout(supplement_group)
        supplement_layout.setSpacing(6)
        
        self.supplement_input = QTextEdit()
        self.supplement_input.setPlaceholderText("額外的補充說明、注意事項或特殊要求...")
        self.supplement_input.setMaximumHeight(50)  # 減少高度
        self.supplement_input.setStyleSheet("""
            QTextEdit {
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                padding: 8px;
                font-size: 12px;
                background-color: white;
            }
            QTextEdit:focus {
                border-color: #1E6E5F;
            }
        """)
        supplement_layout.addWidget(self.supplement_input)
        layout.addWidget(supplement_group)
        
        # 生成設定區 - 可收合設計
        self.generation_group = QGroupBox("生成設定")
        self.generation_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: 600;
                color: #2C3E50;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px 0 6px;
                background-color: white;
            }
        """)
        
        generation_main_layout = QVBoxLayout(self.generation_group)
        generation_main_layout.setSpacing(6)
        
        # 基本設定（始終顯示）
        basic_settings_layout = QHBoxLayout()
        basic_settings_layout.addWidget(QLabel("生成數量:"))
        
        self.generation_count_spin = QSpinBox()
        self.generation_count_spin.setRange(1, 10)
        self.generation_count_spin.setValue(3)
        self.generation_count_spin.setFixedWidth(60)
        self.generation_count_spin.setStyleSheet("""
            QSpinBox {
                padding: 4px 6px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
        """)
        basic_settings_layout.addWidget(self.generation_count_spin)
        
        # 添加一些間距
        basic_settings_layout.addSpacing(20)
        
        # 內容長度設定（移到常態顯示）
        basic_settings_layout.addWidget(QLabel("內容長度:"))
        
        self.content_length_combo = QComboBox()
        self.content_length_combo.addItems(["50字內", "100字內", "150字內", "300字內"])
        self.content_length_combo.setCurrentIndex(2)  # 預設選擇 "150字內"
        self.content_length_combo.setFixedWidth(100)
        self.content_length_combo.setStyleSheet("""
            QComboBox {
                padding: 4px 6px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
        """)
        basic_settings_layout.addWidget(self.content_length_combo)
        
        basic_settings_layout.addStretch()
        
        # 收合/展開按鈕
        self.generation_toggle_btn = QPushButton("▼ 更多設定")
        self.generation_toggle_btn.setFixedSize(80, 24)
        self.generation_toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 2px 4px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        self.generation_toggle_btn.clicked.connect(self.toggle_generation_settings)
        basic_settings_layout.addWidget(self.generation_toggle_btn)
        
        generation_main_layout.addLayout(basic_settings_layout)
        
        # 詳細設定區域（可收合）
        self.generation_details_widget = QWidget()
        generation_details_layout = QFormLayout(self.generation_details_widget)
        generation_details_layout.setSpacing(6)
        generation_details_layout.setContentsMargins(0, 6, 0, 0)
        
        # 創新程度
        self.creativity_slider = QSlider(Qt.Horizontal)
        self.creativity_slider.setRange(1, 5)
        self.creativity_slider.setValue(3)
        self.creativity_slider.setTickPosition(QSlider.TicksBelow)
        self.creativity_slider.setTickInterval(1)
        
        creativity_layout = QHBoxLayout()
        creativity_layout.addWidget(QLabel("保守"))
        creativity_layout.addWidget(self.creativity_slider)
        creativity_layout.addWidget(QLabel("創新"))
        
        generation_details_layout.addRow("創新程度:", creativity_layout)
        
        # 模型選擇
        self.model_combo = QComboBox()
        self.model_combo.addItems(["gpt-4.1", "gpt-4.1-mini"])
        self.model_combo.setCurrentIndex(0)  # 預設選擇gpt-4.1
        self.model_combo.setStyleSheet("""
            QComboBox {
                padding: 4px 6px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
        """)
        generation_details_layout.addRow("AI模型:", self.model_combo)
        
        # 預設收合詳細設定
        self.generation_details_widget.setVisible(False)
        self.generation_settings_collapsed = True
        
        generation_main_layout.addWidget(self.generation_details_widget)
        layout.addWidget(self.generation_group)
        
        # 生成狀態顯示
        self.generation_status_label = QLabel("")
        self.generation_status_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #7F8C8D;
                padding: 4px 8px;
                border-radius: 3px;
                background-color: #F8F9FA;
                margin: 4px 0;
            }
        """)
        self.generation_status_label.setVisible(False)
        layout.addWidget(self.generation_status_label)
        
        # 按鈕區域
        buttons_layout = QHBoxLayout()
        
        # 提示詞按鈕
        prompt_btn = QPushButton("提示詞")
        prompt_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                padding: 12px 20px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 500;
                margin-top: 12px;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        prompt_btn.clicked.connect(self.show_prompt)
        buttons_layout.addWidget(prompt_btn)
        
        # 生成按鈕
        generate_btn = QPushButton("開始創作")
        generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 600;
                margin-top: 12px;
            }
            QPushButton:hover {
                background-color: #4BAEA0;
            }
            QPushButton:pressed {
                background-color: #0F4A3C;
            }
        """)
        generate_btn.clicked.connect(self.generate_content)
        buttons_layout.addWidget(generate_btn)
        
        layout.addLayout(buttons_layout)
        layout.addStretch()
        
        parent_splitter.addWidget(control_widget)

    def toggle_generation_settings(self):
        """切換生成設定的展開/收合狀態"""
        self.generation_settings_collapsed = not self.generation_settings_collapsed
        
        if self.generation_settings_collapsed:
            # 收合狀態
            self.generation_details_widget.setVisible(False)
            self.generation_toggle_btn.setText("▼ 更多設定")
        else:
            # 展開狀態
            self.generation_details_widget.setVisible(True)
            self.generation_toggle_btn.setText("▲ 收合設定")

    def create_content_management_panel(self, parent_splitter):
        """創建右欄：生成內容管理面板"""
        content_widget = QWidget()
        content_widget.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                border-radius: 6px;
            }
        """)
        
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        
        # 標題和統計
        header_layout = QHBoxLayout()
        
        title_label = QLabel("生成內容")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 700;
                color: #1E6E5F;
            }
        """)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.content_count_label = QLabel("0 篇")
        self.content_count_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #7F8C8D;
                background-color: white;
                padding: 4px 8px;
                border-radius: 3px;
                font-weight: 500;
            }
        """)
        header_layout.addWidget(self.content_count_label)
        
        layout.addLayout(header_layout)
        
        # 批量操作按鈕 - 極簡設計
        batch_actions_layout = QHBoxLayout()
        
        export_btn = QPushButton("匯出")
        clear_all_btn = QPushButton("清空")
        save_to_db_btn = QPushButton("存入資料庫")
        
        for btn in [export_btn, clear_all_btn, save_to_db_btn]:
            btn.setFixedHeight(28)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6B7280;
                    border: 1px solid #E5E7EB;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: 500;
                    padding: 0 12px;
                }
                QPushButton:hover {
                    background-color: #F9FAFB;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
                QPushButton:pressed {
                    background-color: #F3F4F6;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
            """)
        
        # 為存入資料庫按鈕添加功能
        save_to_db_btn.clicked.connect(self.save_contents_to_db)
        
        batch_actions_layout.addWidget(export_btn)
        batch_actions_layout.addWidget(clear_all_btn)
        batch_actions_layout.addStretch()
        batch_actions_layout.addWidget(save_to_db_btn)
        
        layout.addLayout(batch_actions_layout)
        
        # 內容卡片滾動區域 - 完全自適應設計
        self.content_scroll_area = QScrollArea()
        self.content_container = QWidget()
        self.content_cards_layout = QVBoxLayout(self.content_container)
        self.content_cards_layout.setSpacing(6)  # 減少卡片間距以節省空間
        self.content_cards_layout.setContentsMargins(4, 4, 4, 4)  # 減少邊距
        self.content_cards_layout.addStretch()
        
        # 設置容器的大小策略
        self.content_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        
        self.content_scroll_area.setWidget(self.content_container)
        self.content_scroll_area.setWidgetResizable(True)
        self.content_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # 禁止橫向滾動
        self.content_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # 設置滾動區域的大小策略
        self.content_scroll_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        self.content_scroll_area.setStyleSheet("""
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
        """)
        
        layout.addWidget(self.content_scroll_area)
        
        parent_splitter.addWidget(content_widget)

    def load_initial_data(self):
        """載入初始數據"""
        pass

    def load_brands_for_creation(self):
        """載入品牌列表"""
        try:
            if self.brand_manager:
                raw_brands = self.brand_manager.get_all_brands()
                if raw_brands:
                    if isinstance(raw_brands[0], tuple):
                        for brand_id, brand_name in raw_brands:
                            display_text = f"{brand_name} ({brand_id})"
                            self.brand_selector.addItem(display_text)
                    elif isinstance(raw_brands[0], dict):
                        for brand in raw_brands:
                            display_text = f"{brand.get('name', brand['id'])} ({brand['id']})"
                            self.brand_selector.addItem(display_text)
                    else:
                        for brand in raw_brands:
                            display_text = f"{str(brand)} ({str(brand)})"
                            self.brand_selector.addItem(display_text)
        except Exception as e:
            print(f"載入品牌列表時出錯: {e}")

    def on_brand_changed(self, index):
        """品牌選擇變更處理"""
        if index <= 0:
            return
        
        display_text = self.brand_selector.currentText()
        brand_id = self.get_brand_id_from_display_text(display_text)
        self.current_brand_id = brand_id
        
        self.load_brand_dimensions(brand_id)
        self.load_topics_pool(brand_id)

    def get_brand_id_from_display_text(self, display_text):
        """從顯示文本中提取品牌ID"""
        if " (" in display_text and ")" in display_text:
            return display_text.split(" (")[1].rstrip(")")
        return display_text

    def load_brand_dimensions(self, brand_id):
        """載入品牌的多維度數據"""
        try:
            # 清空現有維度選擇器
            for i in reversed(range(self.dimensions_layout.count())):
                child = self.dimensions_layout.itemAt(i).widget()
                if child:
                    child.setParent(None)
            
            self.dimension_selectors.clear()
            
            # 載入品牌配置
            brand_config_path = os.path.join("brands", brand_id, "brand_config.yaml")
            if os.path.exists(brand_config_path):
                with open(brand_config_path, 'r', encoding='utf-8') as f:
                    brand_config = yaml.safe_load(f)
                
                # 確保 brand_config 是字典類型
                if not isinstance(brand_config, dict):
                    print(f"品牌配置文件格式錯誤: {brand_config_path}")
                    return
                
                # 情緒層次 - 只顯示冒號後面的表述
                if 'emotion_function' in brand_config:
                    try:
                        emotion_layers = []
                        emotion_function_data = brand_config['emotion_function']
                        
                        # 檢查是否為列表格式
                        if isinstance(emotion_function_data, list):
                            for item in emotion_function_data:
                                if isinstance(item, str):
                                    # 提取冒號後面的內容
                                    if '：' in item or ':' in item:
                                        # 處理中文冒號和英文冒號
                                        if '：' in item:
                                            description = item.split('：', 1)[1].strip()
                                        else:
                                            description = item.split(':', 1)[1].strip()
                                        emotion_layers.append(description)
                                    else:
                                        emotion_layers.append(item)
                        # 檢查是否為字典格式（向後相容）
                        elif isinstance(emotion_function_data, dict):
                            for key, value in emotion_function_data.items():
                                if isinstance(value, str):
                                    # 提取冒號後面的內容
                                    if '：' in value or ':' in value:
                                        if '：' in value:
                                            description = value.split('：', 1)[1].strip()
                                        else:
                                            description = value.split(':', 1)[1].strip()
                                        emotion_layers.append(description)
                                    else:
                                        emotion_layers.append(value)
                        
                        if emotion_layers:
                            emotion_selector = DimensionSelector("情緒層次", emotion_layers, self)
                            self.dimension_selectors['emotion_function'] = emotion_selector
                            self.dimensions_layout.addWidget(emotion_selector)
                    except Exception as e:
                        print(f"載入情緒層次時出錯: {e}")
                
                # 核心驅動
                if 'core_drives' in brand_config:
                    try:
                        core_drives = brand_config['core_drives']
                        if isinstance(core_drives, list):
                            drives_selector = DimensionSelector("核心驅動", core_drives, self)
                            self.dimension_selectors['core_drives'] = drives_selector
                            self.dimensions_layout.addWidget(drives_selector)
                    except Exception as e:
                        print(f"載入核心驅動時出錯: {e}")
                
                # 語言意圖
                if 'language_essence' in brand_config and isinstance(brand_config['language_essence'], dict):
                    try:
                        if 'intention' in brand_config['language_essence']:
                            intentions = brand_config['language_essence']['intention']
                            if isinstance(intentions, list):
                                intention_selector = DimensionSelector("語言意圖", intentions, self)
                                self.dimension_selectors['language_intention'] = intention_selector
                                self.dimensions_layout.addWidget(intention_selector)
                    except Exception as e:
                        print(f"載入語言意圖時出錯: {e}")
                
                # 角色視角
                if 'speak_as' in brand_config:
                    try:
                        speak_as_data = brand_config['speak_as']
                        if isinstance(speak_as_data, list):
                            speak_as_list = []
                            for item in speak_as_data:
                                if isinstance(item, str):
                                    # 提取冒號後面的內容
                                    if '：' in item or ':' in item:
                                        if '：' in item:
                                            description = item.split('：', 1)[1].strip()
                                        else:
                                            description = item.split(':', 1)[1].strip()
                                        speak_as_list.append(description)
                                    else:
                                        speak_as_list.append(item)
                            
                            if speak_as_list:
                                role_selector = DimensionSelector("角色視角", speak_as_list, self)
                                self.dimension_selectors['speak_as'] = role_selector
                                self.dimensions_layout.addWidget(role_selector)
                    except Exception as e:
                        print(f"載入角色視角時出錯: {e}")
            
            # 載入寫作風格
            try:
                styles_path = os.path.join("brands", brand_id, "writing_styles.yaml")
                if os.path.exists(styles_path):
                    with open(styles_path, 'r', encoding='utf-8') as f:
                        styles_data = yaml.safe_load(f)
                    
                    style_names = []
                    if styles_data:
                        # 支援列表格式 (新格式)
                        if isinstance(styles_data, list):
                            for style in styles_data:
                                if isinstance(style, dict) and 'name' in style:
                                    style_names.append(style['name'])
                        # 支援字典格式 (實際使用的格式)
                        elif isinstance(styles_data, dict):
                            for style_id, style_info in styles_data.items():
                                if isinstance(style_info, dict) and 'name' in style_info:
                                    style_names.append(style_info['name'])
                    
                    if style_names:
                        style_selector = DimensionSelector("寫作風格", style_names, self)
                        self.dimension_selectors['writing_styles'] = style_selector
                        self.dimensions_layout.addWidget(style_selector)
                        print(f"✅ 成功載入 {len(style_names)} 個寫作風格: {style_names}")
                    else:
                        print(f"⚠️ 寫作風格檔案無有效數據: {styles_path}")
                else:
                    print(f"寫作風格檔案不存在: {styles_path}")
            except Exception as e:
                print(f"載入寫作風格時出錯: {e}")
                import traceback
                traceback.print_exc()
            
            # 載入內容分類
            try:
                categories_path = os.path.join("brands", brand_id, "categories.yaml")
                if os.path.exists(categories_path):
                    with open(categories_path, 'r', encoding='utf-8') as f:
                        categories_data = yaml.safe_load(f)
                    
                    if categories_data and isinstance(categories_data, dict):
                        category_names = list(categories_data.keys())
                        if category_names:
                            category_selector = DimensionSelector("主題分類", category_names, self)
                            self.dimension_selectors['categories'] = category_selector
                            self.dimensions_layout.addWidget(category_selector)
                else:
                    print(f"主題分類檔案不存在: {categories_path}")
            except Exception as e:
                print(f"載入主題分類時出錯: {e}")
            
        except Exception as e:
            print(f"載入品牌維度數據時出錯: {e}")
            import traceback
            traceback.print_exc()
    
    def reset_all_dimensions(self):
        """重置所有維度選擇"""
        for selector in self.dimension_selectors.values():
            selector.clear_all()
    
    def random_all_dimensions(self):
        """隨機選擇所有維度"""
        for selector in self.dimension_selectors.values():
            selector.random_select()
    
    def save_template(self):
        """保存當前選擇為模板"""
        QMessageBox.information(self, "保存模板", "模板保存功能待實現")

    def toggle_all_dimensions(self):
        """一鍵展開/收合所有維度"""
        self.all_expanded = not self.all_expanded
        
        for selector in self.dimension_selectors.values():
            if self.all_expanded:
                # 展開所有維度
                if selector.is_collapsed:
                    selector.toggle_collapse()
            else:
                # 收合所有維度
                if not selector.is_collapsed:
                    selector.toggle_collapse()
        
        # 更新按鈕文字
        self.toggle_all_btn.setText("全收合" if self.all_expanded else "全展開")

    def toggle_show_selected_mode(self):
        """切換顯示選中模式"""
        self.is_show_selected_mode = not self.is_show_selected_mode
        
        # 更新按鈕文字和樣式
        if self.is_show_selected_mode:
            self.show_selected_btn.setText("取消選中")
            self.show_selected_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FEF2F2;
                    color: #DC2626;
                    border: 1px solid #FCA5A5;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: 500;
                    padding: 0px 8px;
                }
                QPushButton:hover {
                    background-color: #FEE2E2;
                    border-color: #DC2626;
                    color: #DC2626;
                }
                QPushButton:pressed {
                    background-color: #FECACA;
                    border-color: #DC2626;
                    color: #DC2626;
                }
            """)
        else:
            self.show_selected_btn.setText("顯示選中")
            self.show_selected_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6B7280;
                    border: 1px solid #E5E7EB;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: 500;
                    padding: 0px 8px;
                }
                QPushButton:hover {
                    background-color: #F9FAFB;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
                QPushButton:pressed {
                    background-color: #F3F4F6;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
            """)
        
        # 應用到所有維度選擇器
        for selector in self.dimension_selectors.values():
            selector.toggle_show_selected_mode()

    def load_topics_pool(self, brand_id):
        """載入主題池"""
        try:
            self.topic_pool_combo.clear()
            self.topic_pool_combo.addItem("選擇預設主題...")
            
            topics_path = os.path.join("brands", brand_id, "topics_pool.txt")
            if os.path.exists(topics_path):
                with open(topics_path, 'r', encoding='utf-8') as f:
                    topics = [line.strip() for line in f.readlines() if line.strip()]
                
                self.topics_pool = topics
                for topic in topics:
                    self.topic_pool_combo.addItem(topic)
            
        except Exception as e:
            print(f"載入主題池時出錯: {e}")

    def on_topic_selected(self, topic):
        """主題選擇處理"""
        if topic and topic != "選擇預設主題...":
            self.topic_input.setText(topic)

    def select_random_topic(self):
        """隨機選擇主題"""
        if self.topics_pool:
            import random
            random_topic = random.choice(self.topics_pool)
            self.topic_input.setText(random_topic)

    def import_viral_content(self):
        """引入爆文內容 - Apple 備忘錄風格設計"""
        dialog = ViralContentDialog(self, self.parent.db_manager, self.current_brand_id)
        if dialog.exec_() == QDialog.Accepted:
            selected_contents = dialog.get_selected_contents()
            if selected_contents:
                # 將選中的爆文內容添加到參考內容輸入框
                current_text = self.reference_content_input.toPlainText()
                new_texts = []
                
                for content in selected_contents:
                    # 格式化爆文內容
                    formatted_content = f"【爆文參考 - {content['like_count']}讚】\n{content['text']}"
                    new_texts.append(formatted_content)
                
                combined_text = "\n\n".join(new_texts)
                
                if current_text:
                    self.reference_content_input.setPlainText(current_text + "\n\n" + combined_text)
                else:
                    self.reference_content_input.setPlainText(combined_text)

    def show_prompt(self):
        """顯示提示詞"""
        # 收集當前設定
        topic = self.topic_input.text().strip()
        # 允許空主題，讓AI自由發揮
        # if not topic:
        #     QMessageBox.warning(self, "提示", "請先輸入創作主題")
        #     return
        
        if not self.current_brand_id:
            QMessageBox.warning(self, "提示", "請先選擇品牌")
            return
        
        # 收集選中的維度
        selected_dimensions = {}
        for dim_name, selector in self.dimension_selectors.items():
            selected = selector.get_selected()
            if selected:
                selected_dimensions[dim_name] = selected
        
        # 獲取其他設定
        reference_content = self.reference_content_input.toPlainText().strip()
        supplement_content = self.supplement_input.toPlainText().strip()
        reference_mode = self.reference_mode_group.checkedId()
        content_length = self.content_length_combo.currentText()
        creativity_level = self.creativity_slider.value()
        selected_model = self.model_combo.currentText()  # 獲取選定的模型
        
        try:
            # 使用 AI 模組生成真實的提示詞
            from ai.ai_client_manager import ai_manager
            from ai.prompt_manager import get_content_creation_prompt, get_content_batch_creation_prompt
            
            client = ai_manager.get_client()
            brand_info = client._load_brand_info(self.current_brand_id)
            
            # 構建創作參數
            creation_params = {
                'topic': topic,
                'selected_dimensions': selected_dimensions,
                'reference_content': reference_content,
                'supplement_content': supplement_content,
                'reference_mode': reference_mode,
                'content_length': content_length,
                'creativity_level': creativity_level,
                'content_count': self.generation_count_spin.value(),
                'model': selected_model
            }
            
            # 根據內容數量選擇提示詞類型
            if self.generation_count_spin.value() > 1:
                messages = get_content_batch_creation_prompt(brand_info, creation_params)
                prompt_title = f"批量內容創作提示詞 ({self.generation_count_spin.value()} 篇)"
            else:
                messages = get_content_creation_prompt(brand_info, creation_params)
                prompt_title = "單篇內容創作提示詞"
            
            # 組合提示詞內容
            prompt_text = ""
            for i, msg in enumerate(messages):
                role = msg.get("role", "").upper()
                content = msg.get("content", "")
                prompt_text += f"# {role} PROMPT\n\n{content}\n\n{'='*80}\n\n"
            
            # 獲取模型信息
            model_name = ai_manager.config.get_content_generation_model()
            if ai_manager.get_current_provider() == "gemini":
                model_name = ai_manager.config.get_gemini_content_generation_model()
            
            # 顯示提示詞對話框
            dialog = QDialog(self)
            dialog.setWindowTitle(prompt_title)
            dialog.setModal(True)
            dialog.resize(1000, 800)
            
            layout = QVBoxLayout(dialog)
            
            # 標題和模型信息
            header_layout = QHBoxLayout()
            title_label = QLabel(f"<h2>{prompt_title}</h2>")
            title_label.setAlignment(Qt.AlignLeft)
            header_layout.addWidget(title_label)
            
            header_layout.addStretch()
            
            model_label = QLabel(f"使用模型: <b>{model_name}</b>")
            model_label.setStyleSheet("color: #2C3E50; font-size: 12px; padding: 5px;")
            header_layout.addWidget(model_label)
            
            layout.addLayout(header_layout)
            
            # 品牌信息摘要
            brand_summary = QLabel(f"品牌: <b>{brand_info.get('name', self.current_brand_id)}</b> | 主題: <b>{topic}</b>")
            brand_summary.setStyleSheet("color: #7F8C8D; font-style: italic; margin: 5px; padding: 5px; background-color: #F8F9FA; border-radius: 3px;")
            layout.addWidget(brand_summary)
            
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
            copy_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6B7280;
                    border: 1px solid #E5E7EB;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #F9FAFB;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
                QPushButton:pressed {
                    background-color: #F3F4F6;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
            """)
            
            close_btn = QPushButton("關閉")
            close_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6B7280;
                    border: 1px solid #E5E7EB;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #F9FAFB;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
                QPushButton:pressed {
                    background-color: #F3F4F6;
                    border-color: #1E6E5F;
                    color: #1E6E5F;
                }
            """)
            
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
            import traceback
            traceback.print_exc()
            error_msg = f"生成提示詞失敗: {str(e)}"
            print(error_msg)
            QMessageBox.warning(self, "錯誤", error_msg)

    def generate_content(self):
        """生成內容 - 使用AI模組"""
        if not self.current_brand_id:
            QMessageBox.warning(self, "警告", "請先選擇品牌")
            return
        
        topic = self.topic_input.text().strip()
        
        # 收集選中的維度
        selected_dimensions = {}
        for dim_name, selector in self.dimension_selectors.items():
            selected = selector.get_selected()
            if selected:
                selected_dimensions[dim_name] = selected
        
        # 獲取其他設定
        count = self.generation_count_spin.value()
        reference_content = self.reference_content_input.toPlainText().strip()
        supplement_content = self.supplement_input.toPlainText().strip()
        reference_mode = self.reference_mode_group.checkedId()
        content_length = self.content_length_combo.currentText()
        creativity_level = self.creativity_slider.value()
        selected_model = self.model_combo.currentText()  # 獲取選定的模型
        
        # 顯示生成狀態
        self.generation_status_label.setText(f"🔄 正在生成 {count} 篇內容...")
        self.generation_status_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #F39C12;
                padding: 6px 12px;
                border-radius: 4px;
                background-color: #FEF9E7;
                border: 1px solid #F39C12;
                margin: 4px 0;
            }
        """)
        self.generation_status_label.setVisible(True)
        
        try:
            # 使用 AI 模組生成內容
            from ai.ai_client_manager import ai_manager
            
            client = ai_manager
            
            # 構建創作參數
            creation_params = {
                'topic': topic,
                'selected_dimensions': selected_dimensions,
                'reference_content': reference_content,
                'supplement_content': supplement_content,
                'reference_mode': reference_mode,
                'content_length': content_length,
                'creativity_level': creativity_level,
                'content_count': count,
                'model': selected_model
            }
            
            # 生成內容
            if count > 1:
                # 批量生成
                result = client.generate_batch_content_for_brand(self.current_brand_id, creation_params)
                contents = result.get('contents', [])
                
                # 如果批量生成失敗，回退到逐個生成
                if not contents or len(contents) < count:
                    print(f"批量生成失敗或內容不足，回退到逐個生成。期望: {count}, 實際: {len(contents) if contents else 0}")
                    contents = []
                    for i in range(count):
                        single_result = client.generate_content_for_brand(self.current_brand_id, creation_params)
                        contents.append(single_result.get('content', ''))
                
                # 創建內容數據
                for i, content in enumerate(contents):
                    content_data = self.create_ai_content_data(
                        topic, selected_dimensions, i + 1, content, creation_params
                    )
                    self.generated_contents.append(content_data)
                    
                    # 創建內容卡片
                    content_card = ContentCard(content_data)
                    content_card.edit_requested.connect(self.edit_content)
                    content_card.delete_requested.connect(self.delete_content)
                    
                    # 插入到佈局中（插入到最上面）
                    self.content_cards_layout.insertWidget(0, content_card)
            else:
                # 單篇生成
                result = client.generate_content_for_brand(self.current_brand_id, creation_params)
                content = result.get('content', '')
                
                content_data = self.create_ai_content_data(
                    topic, selected_dimensions, 1, content, creation_params
                )
                self.generated_contents.append(content_data)
                
                # 創建內容卡片
                content_card = ContentCard(content_data)
                content_card.edit_requested.connect(self.edit_content)
                content_card.delete_requested.connect(self.delete_content)
                
                # 插入到佈局中（插入到最上面）
                self.content_cards_layout.insertWidget(0, content_card)
            
            # 更新狀態
            self.generation_status_label.setText("✅ 所有內容已生成完成！")
            self.generation_status_label.setStyleSheet("""
                QLabel {
                    font-size: 12px;
                    color: #27AE60;
                    padding: 6px 12px;
                    border-radius: 4px;
                    background-color: #F8F9FA;
                    border: 1px solid #27AE60;
                    margin: 4px 0;
                }
            """)
            self.update_content_count()
            
            # 3秒後隱藏狀態標籤
            QTimer.singleShot(3000, lambda: self.generation_status_label.setVisible(False))
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_msg = f"生成內容時出錯: {str(e)}"
            print(error_msg)
            
            self.generation_status_label.setText(f"❌ 生成失敗: {str(e)}")
            self.generation_status_label.setStyleSheet("""
                QLabel {
                    font-size: 12px;
                    color: #E74C3C;
                    padding: 6px 12px;
                    border-radius: 4px;
                    background-color: #FDEDEC;
                    border: 1px solid #E74C3C;
                    margin: 4px 0;
                }
            """)
            
            QMessageBox.warning(self, "錯誤", error_msg)

    def create_ai_content_data(self, topic, dimensions, index, content, creation_params):
        """創建AI生成的內容數據"""
        return {
            'index': index,
            'topic': topic,
            'content': content,
            'dimensions': dimensions,
            'reference_content': creation_params.get('reference_content', ''),
            'supplement_content': creation_params.get('supplement_content', ''),
            'reference_mode': creation_params.get('reference_mode', 0),
            'content_length': creation_params.get('content_length', ''),
            'creativity_level': creation_params.get('creativity_level', 3),
            'created_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'generated_by': 'AI',
            'brand_id': self.current_brand_id
        }

    def edit_content(self, content_data):
        """編輯內容"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"編輯內容 #{content_data['index']}")
        dialog.setModal(True)
        dialog.resize(600, 400)
        
        layout = QVBoxLayout(dialog)
        
        # 內容編輯區
        content_edit = QTextEdit()
        content_edit.setPlainText(content_data.get('content', ''))
        content_edit.setStyleSheet("""
            QTextEdit {
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                padding: 8px;
                font-size: 13px;
                background-color: white;
            }
        """)
        layout.addWidget(QLabel("內容:"))
        layout.addWidget(content_edit)
        
        # 按鈕區
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("保存")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #F0FDF4;
                color: #16A34A;
                border: 1px solid #BBF7D0;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #DCFCE7;
                border-color: #16A34A;
                color: #16A34A;
            }
            QPushButton:pressed {
                background-color: #BBF7D0;
                border-color: #16A34A;
                color: #16A34A;
            }
        """)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6B7280;
                border: 1px solid #E5E7EB;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #F9FAFB;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
                color: #1E6E5F;
            }
        """)
        
        def save_changes():
            new_content = content_edit.toPlainText()
            content_data['content'] = new_content
            self.refresh_content_cards()
            dialog.accept()
        
        save_btn.clicked.connect(save_changes)
        cancel_btn.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        dialog.exec_()

    def delete_content(self, content_data):
        """刪除內容"""
        reply = QMessageBox.question(self, "確認刪除", 
                                   f"確定要刪除內容 #{content_data['index']} 嗎？",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 從列表中移除
            self.generated_contents = [c for c in self.generated_contents 
                                     if c['index'] != content_data['index']]
            
            # 重新創建所有卡片
            self.refresh_content_cards()
            
            # 更新統計
            self.update_content_count()

    def refresh_content_cards(self):
        """刷新內容卡片顯示"""
        # 清空現有卡片
        for i in reversed(range(self.content_cards_layout.count())):
            child = self.content_cards_layout.itemAt(i).widget()
            if child and not isinstance(child, type(None)):
                child.setParent(None)
        
        # 重新添加stretch
        self.content_cards_layout.addStretch()
        
        # 重新創建卡片（按照最新的順序，最新的在最上面）
        for i, content_data in enumerate(self.generated_contents):
            content_card = ContentCard(content_data)
            content_card.edit_requested.connect(self.edit_content)
            content_card.delete_requested.connect(self.delete_content)
            
            # 插入到最上面（index 0）
            self.content_cards_layout.insertWidget(i, content_card)

    def update_content_count(self):
        """更新內容統計"""
        count = len(self.generated_contents)
        self.content_count_label.setText(f"{count} 篇")

    def set_reference_content(self, content):
        """設置參考內容"""
        try:
            if hasattr(self, 'reference_content_input') and self.reference_content_input:
                self.reference_content_input.setPlainText(content)
                return True
            else:
                print("reference_content_input 未初始化")
                return False
        except Exception as e:
            print(f"設置參考內容時出錯: {e}")
            return False 

    def toggle_select_all(self):
        """切換全選/全消"""
        if len(self.selected_posts) == len(self.filtered_posts):
            # 全消
            self.selected_posts.clear()
        else:
            # 全選
            self.selected_posts = self.filtered_posts.copy()
        
        # 更新所有項目的選擇狀態
        for i in range(self.posts_list.count()):
            item = self.posts_list.item(i)
            widget = self.posts_list.itemWidget(item)
            if widget:
                post_data = item.data(Qt.UserRole)
                widget.set_selected(post_data in self.selected_posts)
        
        self.update_selected_count()
        self.import_btn.setEnabled(len(self.selected_posts) > 0)

    def on_brand_filter_changed(self, filter_text):
        """品牌篩選選項變更時的處理"""
        # 只有選擇"該品牌已篩選"時才顯示評分篩選
        show_score_filter = (filter_text == "該品牌已篩選")
        self.score_label.setVisible(show_score_filter)
        self.score_filter.setVisible(show_score_filter)
        
        # 觸發篩選更新
        self.filter_posts()
    
    def filter_posts(self):
        """篩選爆文內容"""
        try:
            search_text = self.search_input.text().lower().strip()
            min_likes = int(self.likes_filter.currentText())
            brand_filter = self.brand_filter.currentText()
            
            print(f"篩選參數: 搜尋='{search_text}', 最低讚數={min_likes}, 品牌篩選='{brand_filter}', brand_id='{self.brand_id}'")
            print(f"db_manager狀態: {self.db_manager is not None}")
            
            # 開始篩選
            filtered = []
            
            # 如果選擇了品牌篩選，使用資料庫查詢
            if brand_filter == "該品牌已篩選":
                print(f"進入品牌篩選邏輯")
                print(f"brand_id: '{self.brand_id}', db_manager: {self.db_manager is not None}")
                
                if self.brand_id and self.db_manager:
                    try:
                        # 獲取評分篩選條件
                        min_score_text = self.score_filter.currentText()
                        min_score = int(min_score_text.replace('分', ''))  # 移除"分"字，轉為數字
                        
                        print(f"品牌評分篩選: 最低評分 {min_score} 分")
                        
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # 查詢該品牌已分析且符合評分條件的爆文
                        sql = """
                        SELECT p.id, p.username, p.text, p.like_count, p.reply_count, 
                               p.created_at, ba.relevance_score
                        FROM brand_viral_posts ba
                        JOIN posts p ON ba.post_id = p.id
                        WHERE ba.brand = ? AND p.like_count >= ? AND ba.relevance_score >= ?
                        ORDER BY ba.relevance_score DESC
                        LIMIT 200
                        """
                        
                        print(f"執行SQL查詢: brand='{self.brand_id}', min_likes={min_likes}, min_score={min_score}")
                        cursor.execute(sql, (self.brand_id, min_likes, min_score))
                        rows = cursor.fetchall()
                        
                        print(f"從資料庫查詢到 {len(rows)} 篇評分 >= {min_score} 分的品牌相關爆文")
                        
                        # 轉換為字典格式
                        for row in rows:
                            post = {
                                'id': row[0],
                                'username': row[1],
                                'text': row[2],
                                'like_count': row[3],
                                'reply_count': row[4],
                                'created_at': row[5],
                                'relevance_score': row[6]
                            }
                            
                            # 應用搜尋文字篩選
                            if search_text:
                                if (search_text not in post['text'].lower() and 
                                    search_text not in post['username'].lower()):
                                    continue
                            
                            filtered.append(post)
                        
                    except Exception as e:
                        print(f"資料庫查詢品牌爆文時出錯: {e}")
                        import traceback
                        traceback.print_exc()
                        # 如果資料庫查詢失敗，回退到原有邏輯
                        filtered = self.fallback_filter_posts(search_text, min_likes)
                else:
                    print(f"品牌篩選條件不滿足: brand_id='{self.brand_id}', db_manager={self.db_manager is not None}")
                    # 使用原有的全部爆文篩選邏輯
                    filtered = self.fallback_filter_posts(search_text, min_likes)
            else:
                print(f"使用全部爆文篩選邏輯")
                # 使用原有的全部爆文篩選邏輯
                filtered = self.fallback_filter_posts(search_text, min_likes)
            
            print(f"篩選結果: 篩選出 {len(filtered)} 篇爆文")
            
            # 限制結果數量以提高性能
            self.filtered_posts = filtered[:200]  # 最多200個結果
            
            # 更新顯示
            self.update_posts_display()
            
        except Exception as e:
            print(f"篩選爆文時出錯: {e}")
            import traceback
            traceback.print_exc()
            self.filtered_posts = self.all_posts[:100]  # 出錯時顯示前100個
            self.update_posts_display()
    
    def fallback_filter_posts(self, search_text, min_likes):
        """回退的篩選邏輯，用於全部爆文篩選或資料庫查詢失敗時"""
        filtered = []
        
        for post in self.all_posts:
            # 讚數篩選
            if post['like_count'] < min_likes:
                continue
            
            # 搜尋文字篩選
            if search_text:
                if (search_text not in post['text'].lower() and 
                    search_text not in post['username'].lower()):
                    continue
            
            filtered.append(post)
        
        return filtered

    def keyPressEvent(self, event):
        """鍵盤事件處理"""
        if event.key() == Qt.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if self.import_btn.isEnabled():
                self.accept()
        elif event.key() == Qt.Key_Space:
            # 空格鍵有兩個功能：
            # 1. 如果焦點在列表上，切換當前項目的選中狀態
            # 2. 如果有預覽內容，選取當前預覽的內容
            if self.posts_list.hasFocus():
                current_item = self.posts_list.currentItem()
                if current_item:
                    current_widget = self.posts_list.itemWidget(current_item)
                    if current_widget:
                        current_widget.checkbox.setChecked(not current_widget.checkbox.isChecked())
            elif self.current_preview_post and self.select_btn.isVisible():
                self.select_current_content()
        elif event.key() == Qt.Key_A and event.modifiers() == Qt.ControlModifier:
            # Ctrl+A 全選
            self.toggle_select_all()
        else:
            super().keyPressEvent(event)

    def save_contents_to_db(self):
        """存入資料庫功能 - 存入polished_posts表"""
        if not self.generated_contents:
            QMessageBox.information(self, "提示", "沒有內容可以存入資料庫")
            return
        
        try:
            # 獲取資料庫管理器
            if not hasattr(self, 'parent') or not self.parent:
                QMessageBox.warning(self, "錯誤", "無法獲取資料庫連接")
                return
                
            db_manager = getattr(self.parent, 'db_manager', None)
            if not db_manager:
                QMessageBox.warning(self, "錯誤", "資料庫管理器未初始化")
                return
            
            conn = db_manager.get_connection()
            cursor = conn.cursor()
            
            saved_count = 0
            for content_data in self.generated_contents:
                try:
                    # 生成唯一ID
                    from datetime import datetime
                    
                    polished_id = str(uuid.uuid4())
                    content_text = content_data.get('content', '')
                    brand_id = content_data.get('brand_id', self.current_brand_id)
                    topic = content_data.get('topic', '')
                    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # 插入到polished_posts表
                    cursor.execute("""
                        INSERT INTO polished_posts 
                        (id, post_id, original_text, polished_text, brand, created_at, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        polished_id,
                        None,  # post_id為空，因為這是原創內容
                        topic,  # original_text存放主題
                        content_text,  # polished_text存放生成的內容
                        brand_id,
                        created_at,
                        'draft'
                    ))
                    
                    saved_count += 1
                    
                except Exception as e:
                    print(f"存入單個內容時出錯: {e}")
                    continue
            
            # 提交事務
            conn.commit()
            
            if saved_count > 0:
                QMessageBox.information(self, "成功", f"已成功存入 {saved_count} 篇內容到資料庫 (polished_posts)")
                # 清空已生成的內容
                self.generated_contents.clear()
                self.refresh_content_cards()
            else:
                QMessageBox.warning(self, "警告", "沒有內容成功存入資料庫")
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "錯誤", f"存入資料庫失敗: {str(e)}")
    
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
        
        # 單純左右鍵：也切換主標籤頁（內容創作頁面沒有子分頁）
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


class ViralContentDialog(QDialog):
    """爆文內容選擇對話框 - Apple 備忘錄風格"""
    
    def __init__(self, parent=None, db_manager=None, brand_id=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.brand_id = brand_id
        self.selected_posts = []
        self.all_posts = []
        self.filtered_posts = []
        self.current_preview_post = None
        
        self.setup_ui()
        self.load_viral_posts()
    
    def setup_ui(self):
        """設置 Apple 備忘錄風格的 UI"""
        self.setWindowTitle("引入爆文")
        self.setModal(True)
        self.resize(1200, 800)
        
        # 設置對話框樣式 - Apple 風格
        self.setStyleSheet("""
            QDialog {
                background-color: #FFFFFF;
                border-radius: 12px;
            }
            QLabel {
                color: #1D1D1F;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QLineEdit {
                background-color: #F2F2F7;
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 14px;
                color: #1D1D1F;
            }
            QLineEdit:focus {
                background-color: #E5E5EA;
                outline: none;
            }
            QPushButton {
                background-color: #007AFF;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #0056CC;
            }
            QPushButton:pressed {
                background-color: #004499;
            }
            QPushButton[style="secondary"] {
                background-color: #F2F2F7;
                color: #007AFF;
                border: 1px solid #D1D1D6;
            }
            QPushButton[style="secondary"]:hover {
                background-color: #E5E5EA;
            }
            QComboBox {
                background-color: #F2F2F7;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13px;
                color: #1D1D1F;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
        """)
        
        # 主佈局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 頂部工具列
        self.create_toolbar(main_layout)
        
        # 主要內容區域 - 左右分割
        content_splitter = QSplitter(Qt.Horizontal)
        content_splitter.setStyleSheet("""
            QSplitter {
                background-color: #FFFFFF;
            }
            QSplitter::handle {
                background-color: #E5E5EA;
                width: 1px;
                border: none;
            }
        """)
        
        # 左欄：爆文清單
        self.create_posts_list_panel(content_splitter)
        
        # 右欄：內容詳情
        self.create_content_preview_panel(content_splitter)
        
        # 設置分割比例
        content_splitter.setSizes([480, 720])  # 40% : 60%
        
        main_layout.addWidget(content_splitter)
        
        # 底部操作區
        self.create_bottom_panel(main_layout)
    
    def create_toolbar(self, parent_layout):
        """創建頂部工具列 - 極簡設計"""
        toolbar = QWidget()
        toolbar.setFixedHeight(72)  # 增加高度
        toolbar.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-bottom: 1px solid #E5E5EA;
            }
        """)
        
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(32, 20, 32, 20)  # 增加邊距
        layout.setSpacing(20)  # 增加間距
        
        # 搜尋框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜尋爆文內容...")
        self.search_input.setFixedWidth(360)  # 增加寬度
        self.search_input.setFixedHeight(36)  # 增加高度
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #F2F2F7;
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 15px;
                color: #1D1D1F;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QLineEdit:focus {
                background-color: #E5E5EA;
                outline: none;
            }
        """)
        # 添加防抖機制
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.filter_posts)
        self.search_input.textChanged.connect(lambda: self.search_timer.start(300))  # 300ms延遲
        layout.addWidget(self.search_input)
        
        # 篩選標籤
        filter_label = QLabel("最低讚數:")
        filter_label.setStyleSheet("""
            color: #8E8E93; 
            font-size: 14px; 
            font-weight: 500;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
        """)
        layout.addWidget(filter_label)
        
        # 讚數篩選
        self.likes_filter = QComboBox()
        self.likes_filter.addItems(["1000", "2000", "5000", "10000"])
        self.likes_filter.setFixedWidth(120)  # 增加寬度
        self.likes_filter.setFixedHeight(36)  # 增加高度
        self.likes_filter.setStyleSheet("""
            QComboBox {
                background-color: #F2F2F7;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                color: #1D1D1F;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
        """)
        self.likes_filter.currentTextChanged.connect(self.filter_posts)
        layout.addWidget(self.likes_filter)
        
        # 品牌篩選選單
        brand_label = QLabel("來源:")
        brand_label.setStyleSheet("""
            color: #8E8E93; 
            font-size: 14px; 
            font-weight: 500;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
        """)
        layout.addWidget(brand_label)
        
        self.brand_filter = QComboBox()
        self.brand_filter.addItems(["全部爆文", "該品牌已篩選"])
        self.brand_filter.setFixedWidth(160)  # 增加寬度
        self.brand_filter.setFixedHeight(36)  # 增加高度
        self.brand_filter.setStyleSheet("""
            QComboBox {
                background-color: #F2F2F7;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                color: #1D1D1F;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
        """)
        self.brand_filter.currentTextChanged.connect(self.filter_posts)
        layout.addWidget(self.brand_filter)
        
        # 品牌評分篩選（只在選擇品牌篩選時顯示）
        self.score_label = QLabel("最低評分:")
        self.score_label.setStyleSheet("""
            color: #8E8E93; 
            font-size: 14px; 
            font-weight: 500;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
        """)
        self.score_label.setVisible(False)  # 初始隱藏
        layout.addWidget(self.score_label)
        
        self.score_filter = QComboBox()
        self.score_filter.addItems(["50分", "60分", "70分", "80分", "90分"])
        self.score_filter.setCurrentText("70分")  # 預設70分
        self.score_filter.setFixedWidth(100)
        self.score_filter.setFixedHeight(36)
        self.score_filter.setStyleSheet("""
            QComboBox {
                background-color: #F2F2F7;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                color: #1D1D1F;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
        """)
        self.score_filter.currentTextChanged.connect(self.filter_posts)
        self.score_filter.setVisible(False)  # 初始隱藏
        layout.addWidget(self.score_filter)
        
        # 連接品牌篩選變更事件，控制評分篩選的顯示
        self.brand_filter.currentTextChanged.connect(self.on_brand_filter_changed)
        
        layout.addStretch()
        
        # 已選數量
        self.selected_count_label = QLabel("已選 0 篇")
        self.selected_count_label.setStyleSheet("""
            color: #007AFF; 
            font-size: 15px;
            font-weight: 600;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            background-color: #F0F8FF;
            padding: 12px 24px;
            border-radius: 20px;
            border: 1px solid #E3F2FD;
        """)
        self.selected_count_label.setMinimumHeight(40)  # 設置最小高度
        layout.addWidget(self.selected_count_label)
        
        parent_layout.addWidget(toolbar)
    
    def create_posts_list_panel(self, parent_splitter):
        """創建左欄爆文清單面板"""
        list_panel = QWidget()
        list_panel.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
            }
        """)
        
        layout = QVBoxLayout(list_panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 清單標題欄 - 移除整個標題欄
        # header = QWidget()
        # header.setFixedHeight(56)  # 增加高度
        # header.setStyleSheet("""
        #     background-color: #FAFAFA; 
        #     border-bottom: 1px solid #E5E5EA;
        # """)
        # 
        # header_layout = QHBoxLayout(header)
        # header_layout.setContentsMargins(24, 0, 24, 0)  # 增加左右邊距
        # # header_layout.setSpacing(12)  # 移除不必要的spacing
        # 
        # # 標題 - 居中顯示
        # title_label = QLabel("爆文清單")
        # title_label.setStyleSheet("""
        #     font-size: 18px; 
        #     font-weight: 600; 
        #     color: #1D1D1F;
        #     font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
        # """)
        # title_label.setAlignment(Qt.AlignCenter)
        # header_layout.addWidget(title_label)
#         
#         layout.addWidget(header)
        
        # 爆文列表 - 修正樣式，避免遮擋勾選框
        self.posts_list = QListWidget()
        self.posts_list.setStyleSheet("""
            QListWidget {
                background-color: #FAFAFA;
                border: none;
                outline: none;
                padding: 8px 4px;
            }
            QListWidget::item {
                border: none;
                padding: 0px;
                margin: 4px;
                border-radius: 8px;
                background-color: transparent;
            }
            QListWidget::item:selected {
                background-color: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item:hover {
                background-color: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item:focus {
                background-color: transparent;
                border: none;
                outline: none;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                border: none;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(0, 0, 0, 0.2);
                border-radius: 4px;
                min-height: 20px;
                margin: 0px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(0, 0, 0, 0.3);
            }
            QScrollBar::handle:vertical:pressed {
                background-color: rgba(0, 0, 0, 0.4);
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
                width: 0px;
                background: transparent;
            }
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        self.posts_list.itemClicked.connect(self.on_post_clicked)
        layout.addWidget(self.posts_list)
        
        parent_splitter.addWidget(list_panel)
    
    def create_content_preview_panel(self, parent_splitter):
        """創建右欄內容預覽面板"""
        preview_panel = QWidget()
        preview_panel.setStyleSheet("background-color: #FFFFFF;")
        
        layout = QVBoxLayout(preview_panel)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)
        
        # 預覽標題欄
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        self.preview_title = QLabel("選擇爆文查看詳情")
        self.preview_title.setStyleSheet("""
            font-size: 20px; 
            font-weight: 600; 
            color: #1D1D1F;
        """)
        header_layout.addWidget(self.preview_title)
        
        header_layout.addStretch()
        
        # 選取按鈕
        self.select_btn = QPushButton("選取")
        self.select_btn.setFixedSize(88, 36)
        self.select_btn.setStyleSheet("""
            QPushButton {
                background-color: #F2F2F7;
                color: #007AFF;
                border: 1px solid #D1D1D6;
                border-radius: 8px;
                font-size: 15px;
                font-weight: 500;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QPushButton:hover {
                background-color: #E5E5EA;
            }
            QPushButton:pressed {
                background-color: #D1D1D6;
            }
        """)
        self.select_btn.clicked.connect(self.select_current_content)
        self.select_btn.setVisible(False)
        header_layout.addWidget(self.select_btn)
        
        layout.addWidget(header)
        
        # 內容顯示區
        self.content_display = QTextEdit()
        self.content_display.setReadOnly(True)
        self.content_display.setStyleSheet("""
            QTextEdit {
                background-color: #FFFFFF;
                border: 1px solid #E5E5EA;
                border-radius: 12px;
                font-size: 16px;
                line-height: 1.6;
                color: #1D1D1F;
                padding: 20px;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                border: none;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(0, 0, 0, 0.2);
                border-radius: 4px;
                min-height: 20px;
                margin: 0px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(0, 0, 0, 0.3);
            }
            QScrollBar::handle:vertical:pressed {
                background-color: rgba(0, 0, 0, 0.4);
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
                width: 0px;
                background: transparent;
            }
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        self.content_display.setPlainText("請從左側選擇爆文查看詳細內容")
        layout.addWidget(self.content_display)
        
        # 統計資訊面板
        self.stats_panel = QWidget()
        self.stats_panel.setFixedHeight(80)
        self.stats_panel.setStyleSheet("""
            background-color: #F8F9FA;
            border-radius: 12px;
            padding: 16px;
        """)
        self.stats_panel.setVisible(False)
        
        stats_layout = QHBoxLayout(self.stats_panel)
        stats_layout.setContentsMargins(16, 12, 16, 12)
        stats_layout.setSpacing(24)
        
        # 統計標籤 - 只保留讚數和作者
        self.likes_stat = QLabel()
        self.author_stat = QLabel()
        self.date_stat = QLabel()
        
        for label in [self.likes_stat, self.author_stat, self.date_stat]:
            label.setStyleSheet("""
                color: #8E8E93; 
                font-size: 13px;
                font-weight: 500;
            """)
        
        stats_layout.addWidget(self.likes_stat)
        stats_layout.addWidget(self.author_stat)
        stats_layout.addWidget(self.date_stat)
        stats_layout.addStretch()
        
        layout.addWidget(self.stats_panel)
        
        parent_splitter.addWidget(preview_panel)
    
    def create_bottom_panel(self, parent_layout):
        """創建底部操作面板"""
        bottom = QWidget()
        bottom.setFixedHeight(88)  # 增加高度
        bottom.setStyleSheet("""
            background-color: #FFFFFF;
            border-top: 1px solid #E5E5EA;
        """)
        
        layout = QHBoxLayout(bottom)
        layout.setContentsMargins(32, 24, 32, 24)  # 增加邊距
        layout.setSpacing(20)  # 增加間距
        
        layout.addStretch()
        
        # 取消按鈕
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(100, 44)  # 增加尺寸
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #F2F2F7;
                color: #007AFF;
                border: 1px solid #D1D1D6;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 500;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QPushButton:hover {
                background-color: #E5E5EA;
            }
            QPushButton:pressed {
                background-color: #D1D1D6;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        layout.addWidget(cancel_btn)
        
        # 確認匯入按鈕
        self.import_btn = QPushButton("確認匯入")
        self.import_btn.setFixedSize(140, 44)  # 增加尺寸
        self.import_btn.setStyleSheet("""
            QPushButton {
                background-color: #007AFF;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 600;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
            QPushButton:hover {
                background-color: #0056CC;
            }
            QPushButton:pressed {
                background-color: #004499;
            }
            QPushButton:disabled {
                background-color: #E5E5EA;
                color: #8E8E93;
            }
        """)
        self.import_btn.clicked.connect(self.accept)
        self.import_btn.setEnabled(False)
        layout.addWidget(self.import_btn)
        
        parent_layout.addWidget(bottom)
    
    def load_viral_posts(self):
        """從資料庫載入爆文"""
        try:
            if not self.db_manager:
                print("資料庫管理器未設置")
                return
            
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT p.id, p.username, p.text, p.created_at, p.like_count, 
                       p.reply_count, p.repost_count, p.share_count, p.added_time
                FROM posts p
                JOIN viral_posts v ON p.id = v.post_id
                WHERE p.like_count >= 1000
                ORDER BY p.like_count DESC
                LIMIT 500
            """)
            
            rows = cursor.fetchall()
            self.all_posts = []
            
            for row in rows:
                post = {
                    'id': row[0],
                    'username': row[1] or '未知用戶',
                    'text': row[2] or '',
                    'created_at': row[3] or '',
                    'like_count': row[4] or 0,
                    'reply_count': row[5] or 0,
                    'repost_count': row[6] or 0,
                    'share_count': row[7] or 0,
                    'added_time': row[8] or ''
                }
                self.all_posts.append(post)
            
            print(f"載入了 {len(self.all_posts)} 篇爆文")
            
            self.filtered_posts = self.all_posts.copy()
            self.update_posts_display()
            
        except Exception as e:
            print(f"載入爆文時出錯: {e}")
            import traceback
            traceback.print_exc()
    
    def update_posts_display(self):
        """更新爆文列表顯示"""
        # 顯示加載狀態
        self.posts_list.clear()
        
        # 如果沒有結果，顯示提示
        if not self.filtered_posts:
            no_result_item = QListWidgetItem("沒有找到符合條件的爆文")
            no_result_item.setTextAlignment(Qt.AlignCenter)
            self.posts_list.addItem(no_result_item)
            return
        
        # 批量創建項目，提高性能
        items_to_add = []
        
        for i, post in enumerate(self.filtered_posts):
            # 限制同時顯示的項目數量，避免UI卡頓
            if i >= 100:  # 最多顯示100個項目
                break
                
            # 創建自定義項目
            item_widget = ViralPostItemSimple(post)
            item_widget.selection_changed.connect(self.on_item_selection_changed)
            item_widget.item_clicked.connect(self.show_content_preview)  # 連接點擊信號
            
            list_item = QListWidgetItem()
            list_item.setSizeHint(QSize(400, 88))  # 調整高度以配合新的項目高度
            list_item.setData(Qt.UserRole, post)
            
            items_to_add.append((list_item, item_widget))
        
        # 批量添加到列表中
        for list_item, item_widget in items_to_add:
            self.posts_list.addItem(list_item)
            self.posts_list.setItemWidget(list_item, item_widget)
        
        # 設置鍵盤導航
        self.posts_list.setFocusPolicy(Qt.StrongFocus)
        if not hasattr(self, '_current_item_connected'):
            self.posts_list.currentItemChanged.connect(self.on_current_item_changed)
            self._current_item_connected = True
    
    def on_current_item_changed(self, current, previous):
        """當前項目變更時的處理（鍵盤導航）"""
        if current:
            post_data = current.data(Qt.UserRole)
            if post_data:
                self.show_content_preview(post_data)
                
                # 更新高亮狀態
                current_widget = self.posts_list.itemWidget(current)
                if current_widget:
                    current_widget.set_highlighted(True)
        
        if previous:
            previous_widget = self.posts_list.itemWidget(previous)
            if previous_widget:
                previous_widget.set_highlighted(False)
    
    def on_post_clicked(self, item):
        """爆文項目被點擊 - 修正版本"""
        post_data = item.data(Qt.UserRole)
        if post_data:
            self.show_content_preview(post_data)
    
    def on_item_selection_changed(self, post_data, is_selected):
        """項目選擇狀態變更"""
        if is_selected:
            if post_data not in self.selected_posts:
                self.selected_posts.append(post_data)
            # 當選中項目時，也顯示詳情
            self.show_content_preview(post_data)
        else:
            if post_data in self.selected_posts:
                self.selected_posts.remove(post_data)
        
        self.update_selected_count()
        self.import_btn.setEnabled(len(self.selected_posts) > 0)
    
    def show_content_preview(self, post_data):
        """顯示內容預覽"""
        self.current_preview_post = post_data
        self.preview_title.setText(f"@{post_data['username']}")
        
        # 顯示完整內容
        self.content_display.setPlainText(post_data['text'])
        
        # 顯示統計資訊 - 使用簡約icon
        self.likes_stat.setText(f"♡ {post_data['like_count']:,}")
        self.author_stat.setText(f"@ {post_data['username']}")
        
        # 格式化日期
        try:
            from datetime import datetime
            if post_data['created_at']:
                date_obj = datetime.fromisoformat(post_data['created_at'].replace('Z', '+00:00'))
                formatted_date = date_obj.strftime('%Y-%m-%d')
                self.date_stat.setText(f"• {formatted_date}")
            else:
                self.date_stat.setText("• 未知日期")
        except:
            self.date_stat.setText("• 未知日期")
        
        # 更新選取按鈕狀態
        if post_data in self.selected_posts:
            self.select_btn.setText("已選取")
        else:
            self.select_btn.setText("選取")
        
        self.stats_panel.setVisible(True)
        self.select_btn.setVisible(True)
    
    def select_current_content(self):
        """選取當前預覽的內容"""
        if self.current_preview_post:
            # 切換該項目的選中狀態
            post_data = self.current_preview_post
            if post_data in self.selected_posts:
                self.selected_posts.remove(post_data)
                is_selected = False
                self.select_btn.setText("選取")
            else:
                self.selected_posts.append(post_data)
                is_selected = True
                self.select_btn.setText("已選取")
                # 1.5秒後恢復原文字
                QTimer.singleShot(1500, lambda: self.select_btn.setText("選取"))
            
            # 更新對應列表項目的選中狀態
            for i in range(self.posts_list.count()):
                item = self.posts_list.item(i)
                if item and item.data(Qt.UserRole) == post_data:
                    widget = self.posts_list.itemWidget(item)
                    if widget:
                        widget.set_selected(is_selected)
                    break
            
            # 更新統計和按鈕狀態
            self.update_selected_count()
            self.import_btn.setEnabled(len(self.selected_posts) > 0)
    
    def update_selected_count(self):
        """更新已選數量顯示"""
        count = len(self.selected_posts)
        self.selected_count_label.setText(f"已選 {count} 篇")
        
        # 移除對全選按鈕的引用，因為已經刪除了全選按鈕
    
    def get_selected_contents(self):
        """獲取選中的內容"""
        return self.selected_posts.copy()
    
    def on_brand_filter_changed(self, filter_text):
        """品牌篩選選項變更時的處理"""
        # 只有選擇"該品牌已篩選"時才顯示評分篩選
        show_score_filter = (filter_text == "該品牌已篩選")
        self.score_label.setVisible(show_score_filter)
        self.score_filter.setVisible(show_score_filter)
        
        # 觸發篩選更新
        self.filter_posts()
    
    def filter_posts(self):
        """篩選爆文內容"""
        try:
            search_text = self.search_input.text().lower().strip()
            min_likes = int(self.likes_filter.currentText())
            brand_filter = self.brand_filter.currentText()
            
            print(f"篩選參數: 搜尋='{search_text}', 最低讚數={min_likes}, 品牌篩選='{brand_filter}', brand_id='{self.brand_id}'")
            print(f"db_manager狀態: {self.db_manager is not None}")
            
            # 開始篩選
            filtered = []
            
            # 如果選擇了品牌篩選，使用資料庫查詢
            if brand_filter == "該品牌已篩選":
                print(f"進入品牌篩選邏輯")
                print(f"brand_id: '{self.brand_id}', db_manager: {self.db_manager is not None}")
                
                if self.brand_id and self.db_manager:
                    try:
                        # 獲取評分篩選條件
                        min_score_text = self.score_filter.currentText()
                        min_score = int(min_score_text.replace('分', ''))  # 移除"分"字，轉為數字
                        
                        print(f"品牌評分篩選: 最低評分 {min_score} 分")
                        
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # 查詢該品牌已分析且符合評分條件的爆文
                        sql = """
                        SELECT p.id, p.username, p.text, p.like_count, p.reply_count, 
                               p.created_at, ba.relevance_score
                        FROM brand_viral_posts ba
                        JOIN posts p ON ba.post_id = p.id
                        WHERE ba.brand = ? AND p.like_count >= ? AND ba.relevance_score >= ?
                        ORDER BY ba.relevance_score DESC
                        LIMIT 200
                        """
                        
                        print(f"執行SQL查詢: brand='{self.brand_id}', min_likes={min_likes}, min_score={min_score}")
                        cursor.execute(sql, (self.brand_id, min_likes, min_score))
                        rows = cursor.fetchall()
                        
                        print(f"從資料庫查詢到 {len(rows)} 篇評分 >= {min_score} 分的品牌相關爆文")
                        
                        # 轉換為字典格式
                        for row in rows:
                            post = {
                                'id': row[0],
                                'username': row[1],
                                'text': row[2],
                                'like_count': row[3],
                                'reply_count': row[4],
                                'created_at': row[5],
                                'relevance_score': row[6]
                            }
                            
                            # 應用搜尋文字篩選
                            if search_text:
                                if (search_text not in post['text'].lower() and 
                                    search_text not in post['username'].lower()):
                                    continue
                            
                            filtered.append(post)
                        
                    except Exception as e:
                        print(f"資料庫查詢品牌爆文時出錯: {e}")
                        import traceback
                        traceback.print_exc()
                        # 如果資料庫查詢失敗，回退到原有邏輯
                        filtered = self.fallback_filter_posts(search_text, min_likes)
                else:
                    print(f"品牌篩選條件不滿足: brand_id='{self.brand_id}', db_manager={self.db_manager is not None}")
                    # 使用原有的全部爆文篩選邏輯
                    filtered = self.fallback_filter_posts(search_text, min_likes)
            else:
                print(f"使用全部爆文篩選邏輯")
                # 使用原有的全部爆文篩選邏輯
                filtered = self.fallback_filter_posts(search_text, min_likes)
            
            print(f"篩選結果: 篩選出 {len(filtered)} 篇爆文")
            
            # 限制結果數量以提高性能
            self.filtered_posts = filtered[:200]  # 最多200個結果
            
            # 更新顯示
            self.update_posts_display()
            
        except Exception as e:
            print(f"篩選爆文時出錯: {e}")
            import traceback
            traceback.print_exc()
            self.filtered_posts = self.all_posts[:100]  # 出錯時顯示前100個
            self.update_posts_display()
    
    def fallback_filter_posts(self, search_text, min_likes):
        """回退的篩選邏輯，用於全部爆文篩選或資料庫查詢失敗時"""
        filtered = []
        
        for post in self.all_posts:
            # 讚數篩選
            if post['like_count'] < min_likes:
                continue
            
            # 搜尋文字篩選
            if search_text:
                if (search_text not in post['text'].lower() and 
                    search_text not in post['username'].lower()):
                    continue
            
            filtered.append(post)
        
        return filtered

    def keyPressEvent(self, event):
        """鍵盤事件處理"""
        if event.key() == Qt.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if self.import_btn.isEnabled():
                self.accept()
        elif event.key() == Qt.Key_Space:
            # 空格鍵有兩個功能：
            # 1. 如果焦點在列表上，切換當前項目的選中狀態
            # 2. 如果有預覽內容，選取當前預覽的內容
            if self.posts_list.hasFocus():
                current_item = self.posts_list.currentItem()
                if current_item:
                    current_widget = self.posts_list.itemWidget(current_item)
                    if current_widget:
                        current_widget.checkbox.setChecked(not current_widget.checkbox.isChecked())
            elif self.current_preview_post and self.select_btn.isVisible():
                self.select_current_content()
        elif event.key() == Qt.Key_A and event.modifiers() == Qt.ControlModifier:
            # Ctrl+A 全選
            self.toggle_select_all()
        else:
            super().keyPressEvent(event)


class ViralPostItemSimple(QWidget):
    """簡化版爆文項目組件 - 修正版本"""
    
    selection_changed = pyqtSignal(dict, bool)
    item_clicked = pyqtSignal(dict)  # 新增點擊信號
    
    def __init__(self, post_data, parent=None):
        super().__init__(parent)
        self.post_data = post_data
        self.is_selected = False
        self.setup_ui()
    
    def setup_ui(self):
        """設置項目 UI - 修正版本"""
        self.setFixedHeight(84)  # 微調高度，讓文字更好居中
        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
                margin: 2px;
                border: none;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)  # 增加上下邊距，讓文字更好居中
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignVCenter)  # 垂直居中對齊
        
        # 勾選框 - 確保不被遮擋
        self.checkbox = QCheckBox()
        self.checkbox.setFixedSize(24, 24)
        self.checkbox.setStyleSheet("""
            QCheckBox {
                background-color: transparent;
                border: none;
                margin: 0px;
                padding: 0px;
            }
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid #C7C7CC;
                background-color: #FFFFFF;
                margin: 0px;
                padding: 0px;
            }
            QCheckBox::indicator:checked {
                background-color: #007AFF;
                border-color: #007AFF;
                image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iOSIgdmlld0JveD0iMCAwIDEyIDkiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxwYXRoIGQ9Ik0xIDQuNUw0LjUgOEwxMSAxIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPgo8L3N2Zz4K);
            }
            QCheckBox::indicator:hover {
                border-color: #007AFF;
            }
        """)
        self.checkbox.stateChanged.connect(self.on_selection_changed)
        layout.addWidget(self.checkbox)
        
        # 內容區域 - 可點擊
        self.content_widget = QWidget()
        self.content_widget.setCursor(Qt.PointingHandCursor)
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setSpacing(4)  # 增加間距，讓帳號與內文有更好的分離
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setAlignment(Qt.AlignVCenter)  # 垂直居中對齊
        
        # 第一行：作者和讚數
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        header_layout.setAlignment(Qt.AlignVCenter)  # 垂直居中對齊
        
        self.author_label = QLabel(f"@{self.post_data['username']}")
        self.author_label.setStyleSheet("""
            font-size: 15px;
            font-weight: 600;
            color: #1D1D1F;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            background-color: transparent;
            border: none;
            padding: 0px;
            margin: 0px;
        """)
        header_layout.addWidget(self.author_label)
        
        header_layout.addStretch()
        
#         self.likes_label = QLabel(f"{self.post_data['like_count']:,}")
#         self.likes_label.setStyleSheet("""
#             font-size: 13px;
#             color: #FF3B30;
#             font-weight: 600;
#             font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
#             background-color: transparent;
#             border: none;
#             padding: 0px;
#             margin: 0px;
#         """)
#         header_layout.addWidget(self.likes_label)
        
        content_layout.addLayout(header_layout)
        
        # 第二行：內容預覽 - 確保只顯示一行
        content_text = self.post_data['text'].replace('\n', ' ').replace('\r', ' ')
        # 根據字體大小和寬度計算合適的字數限制
        if len(content_text) > 50:
            content_text = content_text[:50] + "..."
        
        self.content_label = QLabel(content_text)
        self.content_label.setWordWrap(False)  # 禁止自動換行
        self.content_label.setStyleSheet("""
            font-size: 13px;
            color: #8E8E93;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            background-color: transparent;
            border: none;
            padding: 0px;
            margin: 0px;
        """)
        # 設置固定高度確保只有一行，並調整對齊
        self.content_label.setFixedHeight(18)  # 增加高度，讓文字更好居中
        self.content_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # 左對齊，垂直居中
        content_layout.addWidget(self.content_label)
        
        layout.addWidget(self.content_widget)
    
    def on_selection_changed(self, state):
        """選擇狀態變更"""
        self.is_selected = state == Qt.Checked
        self.selection_changed.emit(self.post_data, self.is_selected)
        
        # 更新背景色 - 更明顯的選中狀態
        if self.is_selected:
            bg_color = "#E3F2FD"  # 更明顯的藍色背景
        else:
            bg_color = "#FFFFFF"  # 白色背景
        
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg_color};
                border-radius: 8px;
                margin: 2px;
                border: none;
            }}
        """)
        
        # 更新子組件背景色
        self.update_child_backgrounds(bg_color)
    
    def set_selected(self, selected):
        """設置選擇狀態"""
        self.checkbox.setChecked(selected)
    
    def set_highlighted(self, highlighted):
        """設置高亮狀態（用於鍵盤導航）"""
        if highlighted:
            bg_color = "#F5F5F7"  # 淺灰色高亮
        else:
            bg_color = "#E3F2FD" if self.is_selected else "#FFFFFF"
        
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg_color};
                border-radius: 8px;
                margin: 2px;
                border: none;
            }}
        """)
        
        # 更新子組件背景色
        self.update_child_backgrounds(bg_color)
    
    def enterEvent(self, event):
        """鼠標進入事件 - 更明顯的hover效果"""
        if not self.is_selected:
            bg_color = "#F0F0F0"  # 更明顯的灰色背景
            
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_color};
                    border-radius: 8px;
                    margin: 2px;
                    border: none;
                }}
            """)
            
            # 確保子組件也有正確的背景色
            self.update_child_backgrounds(bg_color)
        
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """鼠標離開事件 - 恢復原色"""
        if not self.is_selected:
            bg_color = "#FFFFFF"  # 白色背景
            
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_color};
                    border-radius: 8px;
                    margin: 2px;
                    border: none;
                }}
            """)
            
            # 確保子組件也有正確的背景色
            self.update_child_backgrounds(bg_color)
        
        super().leaveEvent(event)
    
    def update_child_backgrounds(self, bg_color):
        """更新子組件的背景色"""
        # 更新內容區域背景
        if hasattr(self, 'content_widget'):
            self.content_widget.setStyleSheet(f"background-color: {bg_color};")
        
        # 更新所有標籤的背景色
        for label in [self.author_label, self.content_label]:  # 移除likes_label
            current_style = label.styleSheet()
            # 移除舊的背景色設置並添加新的
            lines = current_style.split('\n')
            new_lines = []
            for line in lines:
                if 'background-color:' not in line:
                    new_lines.append(line)
            new_lines.append(f"background-color: {bg_color};")
            label.setStyleSheet('\n'.join(new_lines))
    
    def mousePressEvent(self, event):
        """鼠標點擊事件 - 點擊主體時預覽"""
        # 檢查點擊位置是否在內容區域
        if self.content_widget.geometry().contains(event.pos()):
            self.item_clicked.emit(self.post_data)
        super().mousePressEvent(event)