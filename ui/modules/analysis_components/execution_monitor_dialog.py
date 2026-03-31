"""
執行監控對話框
顯示系統執行狀況、日誌和費用估算
採用 Apple 高級簡約設計風格
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QLabel, QPushButton, QTabWidget, QWidget,
                             QScrollArea, QFrame, QGroupBox)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont


class ExecutionMonitorDialog(QDialog):
    """執行監控對話框 - Apple 簡約風格"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setup_ui()
        self.setup_timer()
        
    def setup_ui(self):
        """設置界面 - Apple 簡約風格"""
        self.setWindowTitle("執行監控")
        self.setModal(False)  # 設為非模態，允許與主界面互動
        self.resize(900, 700)
        
        # 設置整體對話框樣式
        self.setStyleSheet("""
            QDialog {
                background-color: #fafafa;
                color: #1d1d1f;
            }
        """)
        
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(24)
        main_layout.setContentsMargins(32, 32, 32, 32)
        
        # 標題區域
        self.create_header(main_layout)
        
        # 創建標籤頁
        self.create_tabs(main_layout)
        
        # 底部按鈕
        self.create_footer(main_layout)
        
    def create_header(self, main_layout):
        """創建標題區域"""
        header_layout = QVBoxLayout()
        header_layout.setSpacing(8)
        
        # 主標題
        title_label = QLabel("執行監控")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 28px;
                font-weight: 600;
                color: #1d1d1f;
                margin: 0;
                padding: 0;
            }
        """)
        header_layout.addWidget(title_label)
        
        # 副標題
        subtitle_label = QLabel("系統運行狀況與費用統計")
        subtitle_label.setStyleSheet("""
            QLabel {
                font-size: 15px;
                font-weight: 400;
                color: #86868b;
                margin: 0;
                padding: 0;
            }
        """)
        header_layout.addWidget(subtitle_label)
        
        main_layout.addLayout(header_layout)
        
    def create_tabs(self, main_layout):
        """創建標籤頁 - 優化Apple風格"""
        tab_widget = QTabWidget()
        tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: none;
                border-radius: 16px;
                background-color: white;
                margin-top: 8px;
            }
            QTabBar::tab {
                background-color: transparent;
                border: none;
                padding: 16px 32px;
                margin-right: 4px;
                font-size: 15px;
                font-weight: 500;
                color: #86868b;
                border-radius: 12px;
                min-width: 80px;
            }
            QTabBar::tab:selected {
                background-color: #f5f5f7;
                color: #1d1d1f;
                font-weight: 600;
            }
            QTabBar::tab:hover:!selected {
                background-color: rgba(245, 245, 247, 0.5);
                color: #1d1d1f;
            }
        """)
        
        # 執行日誌標籤頁
        log_tab = self.create_log_tab()
        tab_widget.addTab(log_tab, "執行日誌")
        
        # 費用統計標籤頁
        cost_tab = self.create_cost_tab()
        tab_widget.addTab(cost_tab, "費用統計")
        
        # 系統狀態標籤頁
        status_tab = self.create_status_tab()
        tab_widget.addTab(status_tab, "系統狀態")
        
        main_layout.addWidget(tab_widget)
        
    def create_footer(self, main_layout):
        """創建底部按鈕"""
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        button_layout.addStretch()
        
        # 刷新按鈕 - 更Apple風格
        refresh_btn = QPushButton("刷新")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #007aff;
                color: white;
                border: none;
                border-radius: 12px;
                padding: 14px 28px;
                font-size: 15px;
                font-weight: 600;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #0056cc;
            }
            QPushButton:pressed {
                background-color: #004299;
                transform: scale(0.98);
            }
        """)
        refresh_btn.clicked.connect(self.refresh_data)
        
        # 關閉按鈕 - 更Apple風格
        close_btn = QPushButton("關閉")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #007aff;
                border: 2px solid #007aff;
                border-radius: 12px;
                padding: 12px 28px;
                font-size: 15px;
                font-weight: 600;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: rgba(0, 122, 255, 0.1);
            }
            QPushButton:pressed {
                background-color: rgba(0, 122, 255, 0.2);
                transform: scale(0.98);
            }
        """)
        close_btn.clicked.connect(self.close)
        
        button_layout.addWidget(refresh_btn)
        button_layout.addWidget(close_btn)
        main_layout.addLayout(button_layout)
        
    def create_log_tab(self):
        """創建執行日誌標籤頁"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(20)
        layout.setContentsMargins(32, 32, 32, 32)
        
        # 標題
        title_label = QLabel("近期執行日誌")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #1d1d1f;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(title_label)
        
        # 日誌文本區域 - 無邊框設計
        self.log_text = QTextEdit()
        self.log_text.setStyleSheet("""
            QTextEdit {
                border: none;
                border-radius: 16px;
                padding: 24px;
                font-family: 'SF Mono', 'Monaco', 'Menlo', 'Consolas', monospace;
                font-size: 13px;
                background-color: #f8f9fa;
                color: #1d1d1f;
                line-height: 1.5;
                selection-background-color: #007aff;
                selection-color: white;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                border-radius: 4px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(0, 0, 0, 0.2);
                border-radius: 4px;
                min-height: 20px;
                margin: 2px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(0, 0, 0, 0.3);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)
        
        # 載入日誌數據
        self.load_log_data()
        
        return tab
        
    def create_cost_tab(self):
        """創建費用統計標籤頁"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(24)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # 從父組件獲取Token統計數據
        token_data = self.get_token_stats_from_parent()
        
        # 今日費用統計
        today_section = self.create_cost_section("當前分析會話統計", [
            ("已分析文章", str(token_data.get('analyzed_posts', 0)), "篇"),
            ("總Token使用", f"{token_data.get('total_tokens', 0):,}", "tokens"),
            ("平均每篇Token", str(token_data.get('avg_tokens', 0)), "tokens"),
            ("美金費用", f"${token_data.get('cost_usd', 0):.4f}", "USD"),
            ("台幣費用", f"NT${token_data.get('cost_twd', 0):.2f}", "TWD")
        ])
        layout.addWidget(today_section)
        
        # 模型資訊和說明
        info_section = self.create_info_section(token_data)
        layout.addWidget(info_section)
        
        layout.addStretch()
        
        return tab
        
    def get_token_stats_from_parent(self):
        """從父組件獲取Token統計數據"""
        if not self.parent:
            return {}
        
        try:
            # 嘗試從父組件獲取Token統計數據
            token_data = {}
            
            if hasattr(self.parent, 'token_total_label'):
                total_text = self.parent.token_total_label.text().replace(',', '')
                token_data['total_tokens'] = int(total_text) if total_text.isdigit() else 0
            
            if hasattr(self.parent, 'token_posts_label'):
                posts_text = self.parent.token_posts_label.text()
                token_data['analyzed_posts'] = int(posts_text) if posts_text.isdigit() else 0
            
            if hasattr(self.parent, 'token_average_label'):
                avg_text = self.parent.token_average_label.text()
                token_data['avg_tokens'] = int(avg_text) if avg_text.isdigit() else 0
            
            if hasattr(self.parent, 'token_cost_label'):
                cost_text = self.parent.token_cost_label.text().replace('$', '')
                token_data['cost_usd'] = float(cost_text) if cost_text.replace('.', '').isdigit() else 0.0
            
            if hasattr(self.parent, 'token_cost_twd_label'):
                twd_text = self.parent.token_cost_twd_label.text().replace('NT$', '')
                token_data['cost_twd'] = float(twd_text) if twd_text.replace('.', '').isdigit() else 0.0
                
            return token_data
            
        except Exception as e:
            print(f"獲取Token統計數據時出錯: {e}")
            return {}
    
    def create_info_section(self, token_data):
        """創建資訊說明區塊"""
        section = QWidget()
        section_layout = QVBoxLayout(section)
        section_layout.setSpacing(16)
        section_layout.setContentsMargins(0, 0, 0, 0)
        
        # 標題
        title_label = QLabel("統計說明")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #1d1d1f;
                margin-bottom: 8px;
            }
        """)
        section_layout.addWidget(title_label)
        
        # 說明文字
        info_text = QLabel()
        info_text.setWordWrap(True)
        info_text.setStyleSheet("""
            QLabel {
                font-size: 15px;
                color: #86868b;
                line-height: 1.6;
                padding: 16px;
                background-color: #f5f5f7;
                border-radius: 12px;
            }
        """)
        
        # 動態生成說明文字
        model_info = "gpt-4.1-nano (預設)"  # 可以從父組件獲取實際模型
        exchange_rate = "31.5"  # 可以從配置獲取匯率
        
        if hasattr(self.parent, 'token_note_label'):
            note_text = self.parent.token_note_label.text()
            if "模型" in note_text:
                # 從note中提取模型資訊
                parts = note_text.split("模型")
                if len(parts) > 1:
                    model_part = parts[1].split(" ")[0].strip()
                    if model_part:
                        model_info = model_part
            if "匯率" in note_text:
                # 從note中提取匯率資訊
                import re
                rate_match = re.search(r'(\d+\.?\d*)\s*TWD', note_text)
                if rate_match:
                    exchange_rate = rate_match.group(1)
        
        info_content = f"""
        📊 統計範圍：本次應用程式啟動後的累計數據
        🤖 使用模型：{model_info}
        💱 匯率基準：1 USD = {exchange_rate} TWD
        ⏰ 統計時間：即時更新
        
        💡 費用計算基於OpenAI官方定價，實際費用可能因模型版本和地區而異
        """
        
        info_text.setText(info_content.strip())
        section_layout.addWidget(info_text)
        
        return section
        
    def create_cost_section(self, title, data):
        """創建費用統計區塊"""
        section = QWidget()
        section_layout = QVBoxLayout(section)
        section_layout.setSpacing(16)
        section_layout.setContentsMargins(0, 0, 0, 0)
        
        # 標題
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #1d1d1f;
                margin-bottom: 8px;
            }
        """)
        section_layout.addWidget(title_label)
        
        # 統計卡片容器
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)
        
        for label, value, unit in data:
            card = self.create_stat_card(label, value, unit)
            cards_layout.addWidget(card)
            
        section_layout.addLayout(cards_layout)
        
        return section
        
    def create_status_tab(self):
        """創建系統狀態標籤頁"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(24)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # 系統運行狀態
        status_section = self.create_status_section()
        layout.addWidget(status_section)
        
        # 活躍任務
        tasks_section = self.create_tasks_section()
        layout.addWidget(tasks_section)
        
        layout.addStretch()
        
        return tab
        
    def create_status_section(self):
        """創建系統狀態區塊"""
        section = QWidget()
        section_layout = QVBoxLayout(section)
        section_layout.setSpacing(16)
        section_layout.setContentsMargins(0, 0, 0, 0)
        
        # 標題
        title_label = QLabel("系統運行狀態")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #1d1d1f;
                margin-bottom: 8px;
            }
        """)
        section_layout.addWidget(title_label)
        
        # 狀態卡片
        status_layout = QHBoxLayout()
        status_layout.setSpacing(16)
        
        status_data = [
            ("資料庫", "正常", "#34c759"),
            ("OpenAI API", "正常", "#34c759"),
            ("爬蟲服務", "待機", "#ff9500"),
            ("分析引擎", "就緒", "#34c759")
        ]
        
        for service, status, color in status_data:
            card = self.create_status_card(service, status, color)
            status_layout.addWidget(card)
            
        section_layout.addLayout(status_layout)
        
        return section
        
    def create_tasks_section(self):
        """創建活躍任務區塊"""
        section = QWidget()
        section_layout = QVBoxLayout(section)
        section_layout.setSpacing(16)
        section_layout.setContentsMargins(0, 0, 0, 0)
        
        # 標題
        title_label = QLabel("活躍任務")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 600;
                color: #1d1d1f;
                margin-bottom: 8px;
            }
        """)
        section_layout.addWidget(title_label)
        
        # 任務文本區域
        self.tasks_text = QTextEdit()
        self.tasks_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #d2d2d7;
                border-radius: 12px;
                padding: 16px;
                font-size: 15px;
                background-color: white;
                color: #86868b;
                min-height: 120px;
                max-height: 120px;
            }
        """)
        self.tasks_text.setReadOnly(True)
        self.tasks_text.setPlainText("目前沒有活躍的任務")
        section_layout.addWidget(self.tasks_text)
        
        return section
        
    def create_stat_card(self, title, value, unit):
        """創建統計卡片 - 更Apple風格，無邊框"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: none;
                border-radius: 20px;
                padding: 24px;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        
        # 標題
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 13px;
                font-weight: 500;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        
        # 數值
        value_label = QLabel(value)
        value_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 32px;
                font-weight: 700;
            }
        """)
        value_label.setAlignment(Qt.AlignCenter)
        
        # 單位
        unit_label = QLabel(unit)
        unit_label.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 13px;
                font-weight: 400;
            }
        """)
        unit_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(unit_label)
        
        return card
        
    def create_status_card(self, title, status, color):
        """創建狀態卡片 - 更Apple風格，無邊框"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: none;
                border-radius: 20px;
                padding: 24px;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        
        # 標題
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 13px;
                font-weight: 500;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        
        # 狀態指示器容器
        status_container = QWidget()
        status_layout = QHBoxLayout(status_container)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setAlignment(Qt.AlignCenter)
        status_layout.setSpacing(8)
        
        # 狀態點 - 更大更圓潤
        status_dot = QLabel("●")
        status_dot.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-size: 20px;
            }}
        """)
        
        # 狀態文字
        status_label = QLabel(status)
        status_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 16px;
                font-weight: 600;
            }
        """)
        
        status_layout.addWidget(status_dot)
        status_layout.addWidget(status_label)
        
        layout.addWidget(title_label)
        layout.addWidget(status_container)
        
        return card
        
    def setup_timer(self):
        """設置定時器用於自動刷新"""
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(30000)  # 每30秒刷新一次
        
    def load_log_data(self):
        """載入日誌數據 - 從真實的分析日誌獲取"""
        try:
            # 🆕 NEW: 從父組件獲取真實的分析日誌
            if self.parent and hasattr(self.parent, 'detail_text'):
                # 獲取分析標籤頁的實際日誌內容
                real_log_content = self.parent.detail_text.toPlainText()
                if real_log_content.strip():
                    self.log_text.setPlainText(real_log_content)
                else:
                    self.log_text.setPlainText("🔍 等待分析開始...\n\n💡 提示：\n- 選擇品牌後點擊「開始分析」\n- 日誌將在此處即時更新\n- 可以看到詳細的分析進度和統計")
            else:
                # 🆕 NEW: 嘗試從其他來源獲取日誌
                log_content = self.get_system_logs()
                self.log_text.setPlainText(log_content)
                
        except Exception as e:
            self.log_text.setPlainText(f"載入日誌時出錯: {str(e)}\n\n請確保分析功能正常運作。")
    
    def get_system_logs(self):
        """獲取系統日誌"""
        try:
            import os
            import glob
            from datetime import datetime
            
            # 🆕 NEW: 尋找最新的工作流日誌文件
            log_files = glob.glob("workflow_*.log")
            if log_files:
                # 按修改時間排序，獲取最新的日誌文件
                latest_log = max(log_files, key=os.path.getmtime)
                
                # 讀取最新日誌的最後50行
                try:
                    with open(latest_log, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        if len(lines) > 50:
                            recent_lines = lines[-50:]  # 最後50行
                            log_content = "📄 最新系統日誌 (最近50行):\n\n" + "".join(recent_lines)
                        else:
                            log_content = "📄 完整系統日誌:\n\n" + "".join(lines)
                    return log_content
                except Exception as e:
                    return f"無法讀取日誌文件 {latest_log}: {str(e)}"
            else:
                # 沒有找到日誌文件，顯示預設信息
                return """🚀 Thread 內容創作系統 - 執行監控

📊 當前狀態：待機中

💡 使用說明：
1. 在「調性分析」頁面選擇品牌
2. 點擊「開始分析」按鈕
3. 分析過程中的詳細日誌將顯示在此處

🔧 功能特點：
- 即時顯示分析進度
- Token使用統計
- 費用計算
- 錯誤診斷信息

⏱️ 日誌將每30秒自動刷新"""
                
        except Exception as e:
            return f"獲取系統日誌時出錯: {str(e)}"
            
    def refresh_data(self):
        """刷新數據 - 即時更新分析日誌"""
        try:
            # 🆕 NEW: 即時更新分析日誌
            self.load_log_data()
            
            # 更新任務狀態
            if hasattr(self, 'tasks_text'):
                # 檢查是否有活躍的分析或生成任務
                if hasattr(self.parent, 'analysis_thread') and self.parent.analysis_thread and self.parent.analysis_thread.isRunning():
                    self.tasks_text.setPlainText("🔄 調性分析執行中...\n正在分析品牌調性契合度")
                else:
                    # 🆕 NEW: 檢查最近的分析活動
                    if hasattr(self.parent, 'detail_text'):
                        detail_content = self.parent.detail_text.toPlainText()
                        if "完成分析" in detail_content or "分析完成" in detail_content:
                            # 提取最後一次分析的統計信息
                            lines = detail_content.split('\n')
                            recent_stats = []
                            for line in reversed(lines[-10:]):  # 檢查最近10行
                                if any(keyword in line for keyword in ["完成分析", "Token", "費用", "篇文章"]):
                                    recent_stats.append(line.strip())
                            
                            if recent_stats:
                                self.tasks_text.setPlainText("✅ 最近分析完成\n\n" + "\n".join(reversed(recent_stats[-3:])))  # 顯示最近3條統計
                            else:
                                self.tasks_text.setPlainText("💤 目前沒有活躍的任務")
                        else:
                            self.tasks_text.setPlainText("💤 目前沒有活躍的任務")
                    else:
                        self.tasks_text.setPlainText("💤 目前沒有活躍的任務")
            
            # 🆕 NEW: 自動滾動到日誌底部以顯示最新內容
            if hasattr(self, 'log_text'):
                self.log_text.moveCursor(self.log_text.textCursor().End)
            
            # 更新費用統計（重新創建費用標籤頁）
            self.refresh_cost_tab()
                    
        except Exception as e:
            print(f"刷新監控數據時出錯: {e}")
            if hasattr(self, 'log_text'):
                current_content = self.log_text.toPlainText()
                self.log_text.setPlainText(f"{current_content}\n\n⚠️ 刷新時出錯: {e}")
            
    def refresh_cost_tab(self):
        """刷新費用統計標籤頁"""
        try:
            # 找到標籤頁Widget
            tab_widget = self.findChild(QTabWidget)
            if tab_widget:
                # 重新創建費用統計標籤頁
                new_cost_tab = self.create_cost_tab()
                
                # 移除舊的費用統計標籤頁並添加新的
                tab_widget.removeTab(1)  # 費用統計是第二個標籤頁（索引1）
                tab_widget.insertTab(1, new_cost_tab, "費用統計")
                
        except Exception as e:
            print(f"刷新費用統計標籤頁時出錯: {e}")
            
    def closeEvent(self, event):
        """關閉事件"""
        if hasattr(self, 'refresh_timer'):
            self.refresh_timer.stop()
        event.accept() 