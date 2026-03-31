from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit,
                            QLineEdit, QLabel, QGroupBox, QSpinBox, QCheckBox,
                            QMessageBox, QFileDialog, QProgressBar, QComboBox,
                            QTabWidget, QFormLayout, QDialog, QDialogButtonBox,
                            QSizePolicy, QFrame)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPalette
import os


class AccountDetailDialog(QDialog):
    """帳號詳情對話框"""
    
    def __init__(self, account_data, account_manager=None, parent=None):
        super().__init__(parent)
        self.account_data = account_data
        self.account_manager = account_manager
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle(f"帳號詳情 - {self.account_data.get('username', 'Unknown')}")
        self.setMinimumSize(500, 400)
        
        layout = QVBoxLayout(self)
        
        # 基本信息
        info_group = QGroupBox("基本信息")
        info_layout = QFormLayout(info_group)
        
        info_layout.addRow("用戶名:", QLabel(self.account_data.get('username', 'N/A')))
        info_layout.addRow("URL:", QLabel(self.account_data.get('url', 'N/A')))
        info_layout.addRow("類別:", QLabel(self.account_data.get('category', 'N/A')))
        info_layout.addRow("狀態:", QLabel(self.account_data.get('status', 'N/A')))
        
        # 統計信息（如果有）
        stats_group = QGroupBox("統計信息")
        stats_layout = QFormLayout(stats_group)
        
        stats_layout.addRow("爬取次數:", QLabel(str(self.account_data.get('crawl_count', 0))))
        stats_layout.addRow("成功率:", QLabel(f"{self.account_data.get('success_rate', 0.0):.1%}"))
        stats_layout.addRow("加入時間:", QLabel(self.account_data.get('added_at', 'N/A')))
        stats_layout.addRow("最後爬取:", QLabel(self.account_data.get('last_crawled_at', 'N/A')))
        
        # 備註
        notes_group = QGroupBox("備註")
        notes_layout = QVBoxLayout(notes_group)
        self.notes_text = QTextEdit()
        self.notes_text.setPlainText(self.account_data.get('notes', ''))
        self.notes_text.setMaximumHeight(100)
        notes_layout.addWidget(self.notes_text)
        
        # 按鈕
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.save_changes)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(info_group)
        layout.addWidget(stats_group)
        layout.addWidget(notes_group)
        layout.addWidget(button_box)
    
    def save_changes(self):
        """保存更改"""
        if self.account_manager:
            try:
                # 更新備註
                if hasattr(self.account_manager, 'update_account'):
                    success = self.account_manager.update_account(
                        self.account_data['username'],
                        notes=self.notes_text.toPlainText()
                    )
                    if success:
                        QMessageBox.information(self, "成功", "帳號信息已更新")
                        self.accept()
                    else:
                        QMessageBox.warning(self, "錯誤", "更新失敗")
                else:
                    QMessageBox.information(self, "提示", "當前帳號管理器不支持更新功能")
                    self.accept()
            except Exception as e:
                QMessageBox.critical(self, "錯誤", f"保存時出錯: {str(e)}")
        else:
            self.accept()


class CrawlerTab(QWidget):
    """爬蟲標籤頁"""
    
    def __init__(self, parent=None, db_manager=None, account_manager=None, crawler=None):
        super().__init__(parent)
        self.parent = parent
        self.db_manager = db_manager
        self.account_manager = account_manager
        self.crawler = crawler
        
        # 設置鍵盤焦點，讓標籤頁能接收鍵盤事件
        self.setFocusPolicy(Qt.StrongFocus)
        
        # 爬蟲執行緒
        self.crawler_thread = None
        
        # UI元件引用
        self.accounts_table = None
        self.progress_bar = None
        self.status_label = None
        self.detail_text = None
        
        # 新增帳號欄位
        self.account_url_field = None
        self.account_username_field = None
        
        # 爬蟲參數欄位
        self.post_limit_field = None
        self.days_limit_field = None
        self.min_likes_field = None
        self.batch_account_limit_field = None
        self.crawl_viral_checkbox = None
        
        # 爬蟲控制按鈕
        self.start_crawl_btn = None
        self.stop_crawl_btn = None
        
        # 新增：參數設定相關
        self.params_group = None
        self.params_details_widget = None
        self.params_toggle_btn = None
        self.params_summary_label = None
        self.params_settings_collapsed = True  # 預設收合狀態
        
        # 字體設定
        self.setup_fonts()
        
        # 樣式設定
        self.setup_styles()
        
        self.setup_ui()
        
        # 載入初始數據
        self.load_initial_data()
    
    def setup_fonts(self):
        """設置字體"""
        self.standard_font = QFont()
        self.standard_font.setPointSize(12)
        self.standard_font.setFamily("Arial")
        
        self.header_font = QFont()
        self.header_font.setPointSize(14)
        self.header_font.setWeight(QFont.Bold)
        self.header_font.setFamily("Arial")
        
        self.small_font = QFont()
        self.small_font.setPointSize(10)
        self.small_font.setFamily("Arial")
    
    def setup_styles(self):
        """設置樣式 - 參考主系統風格"""
        self.delete_button_style = """
            QPushButton {
                background-color: #f8f9fa;
                color: #E74C3C;
                border: 1px solid #e8eaed;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
                padding: 6px 12px;
                margin: 0px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #E74C3C;
                color: #C53030;
            }
            QPushButton:pressed {
                background-color: #e8eaed;
                border-color: #C53030;
                color: #C53030;
            }
        """
        
        self.action_button_style = """
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 500;
                padding: 3px 8px;
                max-width: 80px;
            }
            QPushButton:hover {
                background-color: #F8F9FA;
                border-color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
            }
        """
    
    def setup_ui(self):
        """設置UI界面"""
        layout = QVBoxLayout(self)
        
        # 直接創建帳號管理內容，不使用標籤頁
        accounts_content = self.create_accounts_tab()
        layout.addWidget(accounts_content)
    
    def create_accounts_tab(self):
        """創建帳號管理標籤頁（包含爬蟲設定）- 簡約風格重新設計"""
        accounts_widget = QWidget()
        accounts_widget.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            }
        """)
        accounts_layout = QVBoxLayout(accounts_widget)
        accounts_layout.setContentsMargins(20, 20, 20, 20)
        accounts_layout.setSpacing(20)
        
        # 頂部：爬蟲參數設定（一行式，極簡）
        params_header = QWidget()
        params_header.setStyleSheet("""
            QWidget {
                background-color: transparent;
                border: none;
            }
        """)
        params_header_layout = QHBoxLayout(params_header)
        params_header_layout.setContentsMargins(0, 0, 0, 0)
        params_header_layout.setSpacing(16)
        
        # 參數設定標籤
        params_label = QLabel("爬蟲設定：")
        params_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 500;
                color: #95A5A6;
                padding: 0px;
            }
        """)
        params_header_layout.addWidget(params_label)
        
        # 每帳號篇數
        posts_label = QLabel("篇數")
        posts_label.setStyleSheet("font-size: 13px; color: #7F8C8D; font-weight: 500;")
        params_header_layout.addWidget(posts_label)
        
        self.post_limit_field = QSpinBox()
        self.post_limit_field.setFixedSize(60, 24)
        self.post_limit_field.setRange(1, 100)
        self.post_limit_field.setValue(20)
        self.post_limit_field.setStyleSheet("""
            QSpinBox {
                border: 1px solid #DDD;
                border-radius: 3px;
                padding: 2px 4px;
                font-size: 13px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QSpinBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """)
        params_header_layout.addWidget(self.post_limit_field)
        
        # 最低讚數
        likes_label = QLabel("最低讚數")
        likes_label.setStyleSheet("font-size: 13px; color: #7F8C8D; font-weight: 500;")
        params_header_layout.addWidget(likes_label)
        
        self.min_likes_field = QSpinBox()
        self.min_likes_field.setFixedSize(80, 24)
        self.min_likes_field.setRange(100, 50000)
        self.min_likes_field.setValue(1000)
        self.min_likes_field.setSingleStep(500)
        self.min_likes_field.setStyleSheet("""
            QSpinBox {
                border: 1px solid #DDD;
                border-radius: 3px;
                padding: 2px 4px;
                font-size: 13px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QSpinBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """)
        params_header_layout.addWidget(self.min_likes_field)
        
        # 批量大小
        batch_label = QLabel("批量")
        batch_label.setStyleSheet("font-size: 13px; color: #7F8C8D; font-weight: 500;")
        params_header_layout.addWidget(batch_label)
        
        self.batch_account_limit_field = QSpinBox()
        self.batch_account_limit_field.setFixedSize(60, 24)
        self.batch_account_limit_field.setRange(1, 50)
        self.batch_account_limit_field.setValue(10)
        self.batch_account_limit_field.setStyleSheet("""
            QSpinBox {
                border: 1px solid #DDD;
                border-radius: 3px;
                padding: 2px 4px;
                font-size: 13px;
                background-color: #FFFFFF;
                color: #2C3E50;
            }
            QSpinBox:focus {
                border-color: #1E6E5F;
                outline: none;
            }
        """)
        params_header_layout.addWidget(self.batch_account_limit_field)
        
        # 爆文過濾選項
        self.crawl_viral_checkbox = QCheckBox("爆文過濾")
        self.crawl_viral_checkbox.setChecked(True)
        self.crawl_viral_checkbox.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                color: #7F8C8D;
                spacing: 6px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
            }
            QCheckBox::indicator:unchecked {
                border: 1px solid #BDC3C7;
                background-color: white;
            }
            QCheckBox::indicator:checked {
                background-color: #1E6E5F;
                border: 1px solid #1E6E5F;
            }
        """)
        params_header_layout.addWidget(self.crawl_viral_checkbox)
        
        params_header_layout.addStretch()
        
        accounts_layout.addWidget(params_header)
        
        # 主要內容區域：新增帳號和帳號列表
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)
        
        # 左側：新增帳號區域（無邊框，簡潔設計）
        add_section = QWidget()
        add_section.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
            }
        """)
        add_layout = QVBoxLayout(add_section)
        add_layout.setContentsMargins(20, 20, 20, 20)
        add_layout.setSpacing(16)
        
        # 新增帳號標題
        add_title = QLabel("新增爬蟲帳號")
        add_title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 600;
                color: #2C3E50;
                padding: 0px;
                margin-bottom: 8px;
            }
        """)
        add_layout.addWidget(add_title)
        
        # 帳號URL輸入
        url_layout = QVBoxLayout()
        url_layout.setSpacing(6)
        
        url_label = QLabel("帳號URL或用戶名")
        url_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7F8C8D;
                font-weight: 500;
            }
        """)
        url_layout.addWidget(url_label)
        
        self.account_url_field = QLineEdit()
        self.account_url_field.setPlaceholderText("輸入用戶名或完整URL")
        self.account_url_field.setStyleSheet("""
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
        """)
        url_layout.addWidget(self.account_url_field)
        
        add_layout.addLayout(url_layout)
        
        # 帳號備註輸入
        name_layout = QVBoxLayout()
        name_layout.setSpacing(6)
        
        name_label = QLabel("備註名稱（選填）")
        name_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7F8C8D;
                font-weight: 500;
            }
        """)
        name_layout.addWidget(name_label)
        
        self.account_username_field = QLineEdit()
        self.account_username_field.setPlaceholderText("選填：帳號備註或別名")
        self.account_username_field.setStyleSheet("""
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
        """)
        name_layout.addWidget(self.account_username_field)
        
        add_layout.addLayout(name_layout)
        
        # 按鈕區域
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        add_btn = QPushButton("新增帳號")
        add_btn.setFixedHeight(36)
        add_btn.setStyleSheet("""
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
        add_btn.clicked.connect(self.add_crawler_account)
        btn_layout.addWidget(add_btn)
        
        file_btn = QPushButton("從文件匯入")
        file_btn.setFixedHeight(36)
        file_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                padding: 0px 20px;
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
        file_btn.clicked.connect(self.browse_account_file)
        btn_layout.addWidget(file_btn)
        
        add_layout.addLayout(btn_layout)
        
        # 執行監控區域（可收折）- Apple簡約風格
        monitor_section = QWidget()
        monitor_section.setStyleSheet("""
            QWidget {
                background-color: #F8F9FA;
                border-radius: 8px;
                border: none;
            }
        """)
        monitor_layout = QVBoxLayout(monitor_section)
        monitor_layout.setContentsMargins(16, 12, 16, 12)
        monitor_layout.setSpacing(12)
        
        # 監控標題和收折按鈕
        monitor_header = QHBoxLayout()
        monitor_header.setSpacing(12)
        
        monitor_title = QLabel("執行監控")
        monitor_title.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #5f6368;
                padding: 0px;
            }
        """)
        monitor_header.addWidget(monitor_title)
        
        # 狀態摘要（收折時顯示）
        self.monitor_summary = QLabel("就緒")
        self.monitor_summary.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #9aa0a6;
                background-color: transparent;
                padding: 0px;
                border: none;
            }
        """)
        monitor_header.addWidget(self.monitor_summary)
        
        monitor_header.addStretch()
        
        # 收折/展開按鈕 - Apple風格
        self.monitor_toggle_btn = QPushButton("展開")
        self.monitor_toggle_btn.setFixedSize(45, 24)
        self.monitor_toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #5f6368;
                border: 1px solid #e8eaed;
                border-radius: 4px;
                font-size: 10px;
                font-weight: 500;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #f1f3f4;
                border-color: #dadce0;
                color: #3c4043;
            }
            QPushButton:pressed {
                background-color: #e8eaed;
                border-color: #dadce0;
            }
        """)
        self.monitor_toggle_btn.clicked.connect(self.toggle_monitor_section)
        monitor_header.addWidget(self.monitor_toggle_btn)
        
        monitor_layout.addLayout(monitor_header)
        
        # 詳細監控區域（可收折）- 無邊框設計
        self.monitor_details_widget = QWidget()
        self.monitor_details_widget.setStyleSheet("""
            QWidget {
                background-color: transparent;
                border: none;
            }
        """)
        monitor_details_layout = QVBoxLayout(self.monitor_details_widget)
        monitor_details_layout.setContentsMargins(0, 8, 0, 0)
        monitor_details_layout.setSpacing(12)
        
        # 進度條 - 簡約設計
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 4px;
                background-color: #f1f3f4;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #1E6E5F;
                border-radius: 4px;
            }
        """)
        monitor_details_layout.addWidget(self.progress_bar)
        
        # 狀態標籤 - 簡化設計
        self.status_label = QLabel("就緒")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #5f6368;
                padding: 6px 0px;
                background-color: transparent;
                border: none;
            }
        """)
        monitor_details_layout.addWidget(self.status_label)
        
        # 日誌區域 - 無邊框簡約設計
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(180)
        self.detail_text.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                border: none;
                border-radius: 8px;
                font-size: 11px;
                color: #3c4043;
                padding: 12px;
                font-family: 'SF Mono', 'Monaco', 'Menlo', 'Consolas', monospace;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 4px;
                border: none;
                border-radius: 2px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(95, 99, 104, 0.3);
                border-radius: 2px;
                min-height: 20px;
                margin: 0px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(95, 99, 104, 0.5);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        monitor_details_layout.addWidget(self.detail_text)
        
        # 預設收合
        self.monitor_details_widget.setVisible(False)
        self.monitor_collapsed = True
        
        monitor_layout.addWidget(self.monitor_details_widget)
        add_layout.addWidget(monitor_section)
        add_layout.addStretch()
        
        # 右側：帳號列表區域（佔更多空間）
        list_section = QWidget()
        list_section.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
            }
        """)
        list_layout = QVBoxLayout(list_section)
        list_layout.setContentsMargins(20, 20, 20, 20)
        list_layout.setSpacing(16)
        
        # 列表標題和操作
        list_header = QHBoxLayout()
        list_header.setSpacing(16)
        
        list_title = QLabel("爬蟲帳號列表")
        list_title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: 600;
                color: #2C3E50;
                padding: 0px;
            }
        """)
        list_header.addWidget(list_title)
        
        list_header.addStretch()
        
        # 快速操作按鈕
        clear_list_btn = QPushButton("清空列表")
        clear_list_btn.setFixedHeight(32)
        clear_list_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #E74C3C;
                border: 1px solid #E0E0E0;
                border-radius: 5px;
                font-size: 13px;
                font-weight: 500;
                padding: 0px 16px;
            }
            QPushButton:hover {
                background-color: #FEF2F2;
                border-color: #E74C3C;
            }
            QPushButton:pressed {
                background-color: #FEE2E2;
                border-color: #E74C3C;
            }
        """)
        clear_list_btn.clicked.connect(self.refresh_accounts_list)
        list_header.addWidget(clear_list_btn)
        
        import_default_btn = QPushButton("匯入預設")
        import_default_btn.setFixedHeight(32)
        import_default_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 5px;
                font-size: 13px;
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
        import_default_btn.clicked.connect(self.import_default_accounts)
        list_header.addWidget(import_default_btn)
        
        test_btn = QPushButton("測試爬蟲")
        test_btn.setFixedHeight(32)
        test_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 5px;
                font-size: 13px;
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
        test_btn.clicked.connect(self.test_crawler)
        list_header.addWidget(test_btn)
        
        list_layout.addLayout(list_header)
        
        # 帳號表格
        self.accounts_table = QTableWidget(0, 5)
        self.accounts_table.setHorizontalHeaderLabels(["用戶名", "類別", "成功率", "爬取次數", "操作"])
        
        # 隱藏行號
        self.accounts_table.verticalHeader().setVisible(False)
        
        self.accounts_table.setStyleSheet("""
            QTableWidget {
                background-color: #FAFAFA;
                border: none;
                border-radius: 6px;
                gridline-color: #F0F0F0;
                font-size: 14px;
                color: #2C3E50;
                selection-background-color: #E8F4F8;
            }
            QTableWidget::item {
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid #F0F0F0;
                background-color: transparent;
            }
            QTableWidget::item:selected {
                background-color: #E8F4F8;
                color: #2C3E50;
            }
            QHeaderView::section {
                background-color: #F8F9FA;
                color: #7F8C8D;
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid #E8E8E8;
                font-size: 14px;
                font-weight: 600;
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
        
        # 設置表格樣式
        header = self.accounts_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Fixed)  # 固定操作列寬度
        
        # 設置操作列的固定寬度
        self.accounts_table.setColumnWidth(4, 90)
        
        # 設置表格行高為55px，與按鈕容器匹配
        self.accounts_table.verticalHeader().setDefaultSectionSize(55)
        
        self.accounts_table.cellDoubleClicked.connect(self.show_account_detail)
        list_layout.addWidget(self.accounts_table)
        
        # 底部控制按鈕
        bottom_controls = QHBoxLayout()
        bottom_controls.setSpacing(12)
        
        bottom_controls.addStretch()
        
        self.start_crawl_btn = QPushButton("開始爬蟲")
        self.start_crawl_btn.setFixedHeight(40)
        self.start_crawl_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E6E5F;
                color: white;
                border: none;
                border-radius: 8px;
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
            QPushButton:disabled {
                background-color: #E5E5EA;
                color: #8E8E93;
            }
        """)
        self.start_crawl_btn.clicked.connect(self.start_crawling)
        bottom_controls.addWidget(self.start_crawl_btn)
        
        self.stop_crawl_btn = QPushButton("停止爬蟲")
        self.stop_crawl_btn.setFixedHeight(40)
        self.stop_crawl_btn.setStyleSheet("""
            QPushButton {
                background-color: #E74C3C;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 600;
                padding: 0px 30px;
            }
            QPushButton:hover {
                background-color: #EC7063;
            }
            QPushButton:pressed {
                background-color: #C0392B;
            }
            QPushButton:disabled {
                background-color: #E5E5EA;
                color: #8E8E93;
            }
        """)
        self.stop_crawl_btn.clicked.connect(self.stop_crawling)
        self.stop_crawl_btn.setEnabled(False)
        self.stop_crawl_btn.setVisible(False)
        bottom_controls.addWidget(self.stop_crawl_btn)
        
        # 🆕 NEW: 獨立媒體下載按鈕
        self.download_media_btn = QPushButton("下載爆文媒體")
        self.download_media_btn.setFixedHeight(40)
        self.download_media_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #1E6E5F;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 500;
                padding: 0px 20px;
            }
            QPushButton:hover {
                background-color: #F8F9FA;
                border-color: #1E6E5F;
            }
            QPushButton:pressed {
                background-color: #F3F4F6;
                border-color: #1E6E5F;
            }
            QPushButton:disabled {
                background-color: #E5E5EA;
                color: #8E8E93;
                border-color: #E0E0E0;
            }
        """)
        self.download_media_btn.clicked.connect(self.start_media_download)
        self.download_media_btn.setToolTip("基於已爬取的數據，單獨下載爆文媒體檔案（不重新爬取）")
        bottom_controls.addWidget(self.download_media_btn)
        
        list_layout.addLayout(bottom_controls)
        
        # 設置左右比例 (1:2)
        content_layout.addWidget(add_section, 1)
        content_layout.addWidget(list_section, 2)
        
        accounts_layout.addLayout(content_layout)
        
        return accounts_widget
    
    def toggle_monitor_section(self):
        """切換執行監控區域的展開/收合狀態"""
        self.monitor_collapsed = not self.monitor_collapsed
        
        if self.monitor_collapsed:
            # 收合狀態
            self.monitor_details_widget.setVisible(False)
            self.monitor_toggle_btn.setText("展開")
        else:
            # 展開狀態
            self.monitor_details_widget.setVisible(True)
            self.monitor_toggle_btn.setText("收合")
    
    def toggle_params_settings(self):
        """切換爬蟲參數設定的展開/收合狀態"""
        self.params_settings_collapsed = not self.params_settings_collapsed
        
        if self.params_settings_collapsed:
            # 收合狀態
            self.params_details_widget.setVisible(False)
            self.params_toggle_btn.setText("設定")
        else:
            # 展開狀態
            self.params_details_widget.setVisible(True)
            self.params_toggle_btn.setText("收合")
    
    def update_params_summary(self):
        """更新參數摘要顯示"""
        post_limit = self.post_limit_field.value() if hasattr(self, 'post_limit_field') else 20
        min_likes = self.min_likes_field.value() if hasattr(self, 'min_likes_field') else 1000
        batch_limit = self.batch_account_limit_field.value() if hasattr(self, 'batch_account_limit_field') else 10
        
        summary_text = f"{post_limit}篇/帳號 | {min_likes}讚+ | {batch_limit}個/批"
        if hasattr(self, 'params_summary'):
            self.params_summary.setText(summary_text)
    
    def load_initial_data(self):
        """載入初始數據"""
        # 更新帳號表格
        self.update_accounts_table()
    
    def refresh_accounts_list(self):
        """清空UI帳號列表 - 只清空表格顯示，不影響資料庫"""
        try:
            self.add_crawler_log("正在清空UI帳號列表...")
            
            # 只清空表格內容，不動資料庫
            self.accounts_table.setRowCount(0)
            
            self.add_crawler_log("UI帳號列表已清空")
            
            # 更新狀態標籤
            self.status_label.setText("UI帳號列表已清空")
            
        except Exception as e:
            error_msg = f"清空UI帳號列表時出錯: {str(e)}"
            self.add_crawler_log(error_msg)
            QMessageBox.critical(self, "錯誤", error_msg)
    
    def update_accounts_table(self):
        """更新帳號表格"""
        try:
            # 清空現有數據
            self.accounts_table.setRowCount(0)
            
            accounts = []
            
            # 嘗試使用資料庫帳號管理器
            if self.account_manager:
                try:
                    if hasattr(self.account_manager, 'get_accounts'):
                        # 使用CrawlerAccountManager
                        db_accounts = self.account_manager.get_accounts()
                        self.add_crawler_log(f"從CrawlerAccountManager讀取到 {len(db_accounts)} 個帳號")
                        
                        for account in db_accounts:
                            # 確保account是字典格式
                            if isinstance(account, dict):
                                accounts.append({
                                    'username': account.get('username', ''),
                                    'category': account.get('category', ''),
                                    'success_rate': account.get('success_rate', 0.0),
                                    'crawl_count': account.get('crawl_count', 0),
                                    'is_active': account.get('is_active', True),
                                    'added_at': account.get('added_at', ''),
                                    'last_crawled_at': account.get('last_crawled_at', ''),
                                    'notes': account.get('notes', '')
                                })
                            else:
                                # 如果是字符串，轉換為字典格式
                                username = str(account)
                                accounts.append({
                                    'username': username,
                                    'category': '',
                                    'success_rate': 0.0,
                                    'crawl_count': 0,
                                    'is_active': True,
                                    'added_at': '',
                                    'last_crawled_at': '',
                                    'notes': ''
                                })
                    elif hasattr(self.account_manager, 'get_all_accounts'):
                        # 使用core AccountManager
                        simple_accounts = self.account_manager.get_all_accounts()
                        self.add_crawler_log(f"從core AccountManager讀取到 {len(simple_accounts)} 個帳號")
                        
                        for account in simple_accounts:
                            # 確保account是字典格式
                            if isinstance(account, dict):
                                accounts.append({
                                    'username': account.get('username', ''),
                                    'category': '',
                                    'success_rate': 0.0,
                                    'crawl_count': 0,
                                    'is_active': True,
                                    'url': account.get('url', '')
                                })
                            else:
                                # 如果是字符串，轉換為字典格式
                                username = str(account)
                                accounts.append({
                                    'username': username,
                                    'category': '',
                                    'success_rate': 0.0,
                                    'crawl_count': 0,
                                    'is_active': True,
                                    'url': f"https://www.threads.net/@{username}"
                                })
                except Exception as e:
                    self.add_crawler_log(f"從帳號管理器讀取失敗: {e}")
                    import traceback
                    traceback.print_exc()
            
            # 如果沒有帳號，嘗試從檔案讀取（備用方案）
            if not accounts:
                accounts = self.load_accounts_from_file()
                self.add_crawler_log(f"從檔案讀取到 {len(accounts)} 個帳號")
            
            # 填充表格
            for i, account in enumerate(accounts):
                self.accounts_table.insertRow(i)
                
                # 確保account是字典格式
                if isinstance(account, dict):
                    username = account.get('username', '')
                    category = account.get('category', '')
                    success_rate = account.get('success_rate', 0.0)
                    crawl_count = account.get('crawl_count', 0)
                else:
                    # 如果不是字典，將其視為用戶名
                    username = str(account)
                    category = ''
                    success_rate = 0.0
                    crawl_count = 0
                
                # 創建表格項目並設定字體
                username_item = QTableWidgetItem(username)
                username_item.setFont(self.standard_font)
                
                category_item = QTableWidgetItem(category)
                category_item.setFont(self.standard_font)
                
                success_rate_item = QTableWidgetItem(f"{success_rate:.1%}")
                success_rate_item.setFont(self.standard_font)
                
                crawl_count_item = QTableWidgetItem(str(crawl_count))
                crawl_count_item.setFont(self.standard_font)
                
                self.accounts_table.setItem(i, 0, username_item)
                self.accounts_table.setItem(i, 1, category_item)
                self.accounts_table.setItem(i, 2, success_rate_item)
                self.accounts_table.setItem(i, 3, crawl_count_item)
                
                # 操作按鈕 - 重新設計
                delete_btn = QPushButton("刪除")
                delete_btn.setFixedSize(60, 32)  # 調整尺寸適應新的內邊距
                delete_btn.setStyleSheet(self.delete_button_style)
                delete_btn.clicked.connect(self._create_delete_handler(username))
                
                # 創建按鈕容器 - 移除白底背景，與表格背景一致
                btn_widget = QWidget()
                btn_widget.setFixedSize(80, 50)  # 調整容器尺寸
                btn_widget.setStyleSheet("""
                    QWidget {
                        background-color: transparent;
                        border: none;
                    }
                """)
                btn_layout = QHBoxLayout(btn_widget)
                btn_layout.setContentsMargins(0, 0, 0, 0)  # 移除所有邊距
                btn_layout.setAlignment(Qt.AlignCenter)
                btn_layout.addWidget(delete_btn)
                
                self.accounts_table.setCellWidget(i, 4, btn_widget)
                
        except Exception as e:
            error_msg = f"更新帳號表格時出錯: {e}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            self.add_crawler_log(error_msg)
    
    def _create_delete_handler(self, username):
        """創建刪除處理函數，避免Lambda閉包問題"""
        def handler():
            self.delete_account_by_username(username)
        return handler
    
    def delete_account_by_username(self, username):
        """從UI列表刪除帳號（不影響資料庫）"""
        reply = QMessageBox.question(
            self, "確認刪除", f"確定要從列表中移除帳號 '{username}' 嗎？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # 只從表格中刪除，不動資料庫
                for row in range(self.accounts_table.rowCount()):
                    username_item = self.accounts_table.item(row, 0)
                    if username_item and username_item.text() == username:
                        self.accounts_table.removeRow(row)
                        self.add_crawler_log(f"已從UI列表移除帳號: {username}")
                        break
                
                # 更新狀態
                self.status_label.setText(f"已移除帳號 {username}，目前列表有 {self.accounts_table.rowCount()} 個帳號")
                
            except Exception as e:
                error_msg = f"移除帳號時出錯: {str(e)}"
                self.add_crawler_log(error_msg)
                QMessageBox.critical(self, "錯誤", error_msg)
    
    def load_accounts_from_file(self):
        """從檔案載入帳號列表（備用方案）"""
        accounts = []
        accounts_file = "data/crawler_accounts.txt"
        
        if os.path.exists(accounts_file):
            try:
                with open(accounts_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            if '\t' in line:
                                username, url = line.split('\t', 1)
                            else:
                                username = line
                                url = f"https://www.threads.net/@{username}"
                            
                            accounts.append({
                                'username': username,
                                'category': '',  # 空類別
                                'success_rate': 0.0,  # 初始成功率
                                'crawl_count': 0,  # 初始爬取次數
                                'is_active': True,
                                'url': url,
                                'status': '就緒',
                                'added_at': '',
                                'last_crawled_at': '',
                                'notes': ''
                            })
            except Exception as e:
                print(f"讀取帳號檔案時出錯: {e}")
        
        return accounts
    
    def add_crawler_account(self):
        """新增爬蟲帳號到UI列表（不存入資料庫）"""
        url = self.account_url_field.text().strip()
        username = self.account_username_field.text().strip()
        
        if not url and not username:
            QMessageBox.warning(self, "警告", "請輸入帳號URL或用戶名")
            return
        
        # 從URL提取用戶名
        if url and not username:
            if "@" in url:
                username = url.split("@")[-1].rstrip("/")
            else:
                QMessageBox.warning(self, "警告", "無法從URL提取用戶名，請手動輸入")
                return
        
        # 如果只有用戶名，構建URL
        if username and not url:
            url = f"https://www.threads.net/@{username}"
        
        try:
            # 檢查UI表格中是否已存在
            exists_in_ui = False
            for row in range(self.accounts_table.rowCount()):
                existing_username = self.accounts_table.item(row, 0)
                if existing_username and existing_username.text() == username:
                    exists_in_ui = True
                    break
            
            if exists_in_ui:
                QMessageBox.warning(self, "警告", f"帳號 '{username}' 已在列表中")
                return
            
            # 直接添加到UI表格
            row = self.accounts_table.rowCount()
            self.accounts_table.insertRow(row)
            
            username_item = QTableWidgetItem(username)
            username_item.setFont(self.standard_font)
            
            category_item = QTableWidgetItem("臨時")
            category_item.setFont(self.standard_font)
            
            success_rate_item = QTableWidgetItem("0.0%")
            success_rate_item.setFont(self.standard_font)
            
            crawl_count_item = QTableWidgetItem("0")
            crawl_count_item.setFont(self.standard_font)
            
            self.accounts_table.setItem(row, 0, username_item)
            self.accounts_table.setItem(row, 1, category_item)
            self.accounts_table.setItem(row, 2, success_rate_item)
            self.accounts_table.setItem(row, 3, crawl_count_item)
            
            # 添加刪除按鈕 - 統一格式，與匯入預設帳號保持一致
            delete_btn = QPushButton("刪除")
            delete_btn.setStyleSheet(self.delete_button_style)
            delete_btn.clicked.connect(self._create_delete_handler(username))
            
            # 創建按鈕容器 - 統一格式，與匯入預設帳號保持一致
            btn_widget = QWidget()
            btn_widget.setStyleSheet("""
                QWidget {
                    background-color: transparent;
                    border: none;
                }
            """)
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(10, 2, 10, 2)  # 統一使用與匯入預設帳號相同的邊距
            btn_layout.setAlignment(Qt.AlignCenter)
            btn_layout.addWidget(delete_btn)
            
            self.accounts_table.setCellWidget(row, 4, btn_widget)
            
            # 清空輸入欄位
            self.account_url_field.clear()
            self.account_username_field.clear()
            
            self.add_crawler_log(f"已新增帳號到UI列表: {username}")
            QMessageBox.information(self, "成功", f"已新增帳號到列表: {username}")
            
            # 更新狀態
            self.status_label.setText(f"已新增帳號，目前列表有 {self.accounts_table.rowCount()} 個帳號")
            
        except Exception as e:
            error_msg = f"新增帳號時出錯: {str(e)}"
            self.add_crawler_log(error_msg)
            QMessageBox.critical(self, "錯誤", error_msg)
    
    def browse_account_file(self):
        """瀏覽並匯入帳號檔案到UI列表"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "選擇帳號檔案", "", "文本檔案 (*.txt);;所有檔案 (*.*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                imported_count = 0
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '\t' in line:
                            username, url = line.split('\t', 1)
                        else:
                            username = line
                            url = f"https://www.threads.net/@{username}"
                        
                        # 檢查UI表格中是否已存在
                        exists_in_ui = False
                        for row in range(self.accounts_table.rowCount()):
                            existing_username = self.accounts_table.item(row, 0)
                            if existing_username and existing_username.text() == username:
                                exists_in_ui = True
                                break
                        
                        if not exists_in_ui:
                            # 添加到UI表格
                            row = self.accounts_table.rowCount()
                            self.accounts_table.insertRow(row)
                            
                            username_item = QTableWidgetItem(username)
                            username_item.setFont(self.standard_font)
                            
                            category_item = QTableWidgetItem("匯入")
                            category_item.setFont(self.standard_font)
                            
                            success_rate_item = QTableWidgetItem("0.0%")
                            success_rate_item.setFont(self.standard_font)
                            
                            crawl_count_item = QTableWidgetItem("0")
                            crawl_count_item.setFont(self.standard_font)
                            
                            self.accounts_table.setItem(row, 0, username_item)
                            self.accounts_table.setItem(row, 1, category_item)
                            self.accounts_table.setItem(row, 2, success_rate_item)
                            self.accounts_table.setItem(row, 3, crawl_count_item)
                            
                            # 添加刪除按鈕 - 統一格式，與匯入預設帳號保持一致
                            delete_btn = QPushButton("刪除")
                            delete_btn.setStyleSheet(self.delete_button_style)
                            delete_btn.clicked.connect(self._create_delete_handler(username))
                            
                            # 創建按鈕容器 - 統一格式，與匯入預設帳號保持一致
                            btn_widget = QWidget()
                            btn_widget.setStyleSheet("""
                                QWidget {
                                    background-color: transparent;
                                    border: none;
                                }
                            """)
                            btn_layout = QHBoxLayout(btn_widget)
                            btn_layout.setContentsMargins(10, 2, 10, 2)  # 統一使用與匯入預設帳號相同的邊距
                            btn_layout.setAlignment(Qt.AlignCenter)
                            btn_layout.addWidget(delete_btn)
                            
                            self.accounts_table.setCellWidget(row, 4, btn_widget)
                            
                            imported_count += 1
                            self.add_crawler_log(f"已匯入帳號到UI列表: {username}")
                
                if imported_count > 0:
                    QMessageBox.information(self, "成功", f"已匯入 {imported_count} 個帳號到列表")
                    self.status_label.setText(f"已匯入 {imported_count} 個帳號，目前列表有 {self.accounts_table.rowCount()} 個帳號")
                else:
                    QMessageBox.information(self, "提示", "所有帳號都已在列表中")
                
            except Exception as e:
                error_msg = f"匯入帳號檔案時出錯: {str(e)}"
                self.add_crawler_log(error_msg)
                QMessageBox.critical(self, "錯誤", error_msg)
    
    def show_account_detail(self, row, column):
        """顯示帳號詳情"""
        username_item = self.accounts_table.item(row, 0)
        category_item = self.accounts_table.item(row, 1)
        success_rate_item = self.accounts_table.item(row, 2)
        crawl_count_item = self.accounts_table.item(row, 3)
        
        if username_item:
            username = username_item.text()
            category = category_item.text() if category_item else ''
            success_rate_text = success_rate_item.text() if success_rate_item else '0.0%'
            crawl_count = crawl_count_item.text() if crawl_count_item else '0'
            
            # 構建詳細帳號數據
            account_data = {
                'username': username,
                'url': f"https://www.threads.net/@{username}",
                'category': category,
                'status': '活躍' if category else '未知',
                'success_rate': float(success_rate_text.replace('%', '')) / 100.0 if success_rate_text.endswith('%') else 0.0,
                'crawl_count': int(crawl_count) if crawl_count.isdigit() else 0,
                'added_at': '',
                'last_crawled_at': '',
                'notes': ''
            }
            
            # 如果有帳號管理器，嘗試獲取更詳細的信息
            if self.account_manager and hasattr(self.account_manager, 'get_accounts'):
                try:
                    accounts = self.account_manager.get_accounts()
                    for account in accounts:
                        if isinstance(account, dict) and account.get('username') == username:
                            account_data.update(account)
                            break
                except Exception as e:
                    print(f"獲取帳號詳細信息失敗: {e}")
            
            # 顯示詳情對話框
            dialog = AccountDetailDialog(
                account_data=account_data, 
                account_manager=self.account_manager,
                parent=self
            )
            dialog.exec_()
    
    def import_default_accounts(self):
        """匯入預設帳號 - 直接從資料庫讀取到UI表格"""
        try:
            self.add_crawler_log("開始從資料庫匯入預設帳號到UI列表...")
            
            # 直接從資料庫讀取所有帳號及統計數據
            default_accounts = []
            
            # 方法1：直接使用CrawlerAccountManager（最可靠）
            try:
                from crawlers.account_manager import CrawlerAccountManager
                crawler_manager = CrawlerAccountManager()
                db_accounts = crawler_manager.get_accounts()
                crawler_manager.close()
                
                self.add_crawler_log(f"直接從CrawlerAccountManager讀取到 {len(db_accounts)} 個帳號")
                
                for account in db_accounts:
                    if isinstance(account, dict):
                        username = account.get('username', '')
                        success_rate = account.get('success_rate', 0.0)
                        crawl_count = account.get('crawl_count', 0)
                        category = account.get('category', '預設')
                        
                        if username:
                            self.add_crawler_log(f"讀取帳號 {username}: 成功率={success_rate:.1%}, 爬取次數={crawl_count}, 類別={category}")
                            default_accounts.append({
                                'username': username,
                                'category': category,
                                'success_rate': success_rate,
                                'crawl_count': crawl_count
                            })
                            
            except Exception as e:
                self.add_crawler_log(f"CrawlerAccountManager讀取失敗: {e}")
                
            # 方法2：如果方法1失敗，嘗試直接查詢資料庫（備用方案）
            if not default_accounts:
                try:
                    import sqlite3
                    db_paths = ["threads_viral_db.sqlite", "database/threads_viral_db.sqlite"]
                    
                    for db_path in db_paths:
                        if os.path.exists(db_path):
                            self.add_crawler_log(f"嘗試直接查詢資料庫: {db_path}")
                            
                            conn = sqlite3.connect(db_path)
                            cursor = conn.cursor()
                            
                            # 查詢所有帳號及統計數據
                            cursor.execute('''
                                SELECT username, category, success_rate, crawl_count, is_active
                                FROM crawler_accounts
                                WHERE is_active = 1
                                ORDER BY crawl_count DESC, success_rate DESC
                            ''')
                            
                            rows = cursor.fetchall()
                            conn.close()
                            
                            self.add_crawler_log(f"從資料庫直接查詢到 {len(rows)} 個帳號")
                            
                            for row in rows:
                                username, category, success_rate, crawl_count, is_active = row
                                if username:
                                    self.add_crawler_log(f"查詢帳號 {username}: 成功率={success_rate:.1%}, 爬取次數={crawl_count}, 類別={category or '預設'}")
                                    default_accounts.append({
                                        'username': username,
                                        'category': category or '預設',
                                        'success_rate': success_rate or 0.0,
                                        'crawl_count': crawl_count or 0
                                    })
                            break
                            
                except Exception as e:
                    self.add_crawler_log(f"直接查詢資料庫失敗: {e}")
                    import traceback
                    traceback.print_exc()
            
            # 方法3：如果前兩個方法都失敗，嘗試從帳號管理器讀取（最後備用）
            if not default_accounts and self.account_manager:
                try:
                    self.add_crawler_log("嘗試從現有帳號管理器讀取...")
                    
                    if hasattr(self.account_manager, 'get_accounts'):
                        # 使用CrawlerAccountManager
                        db_accounts = self.account_manager.get_accounts()
                        self.add_crawler_log(f"從現有CrawlerAccountManager讀取到 {len(db_accounts)} 個帳號")
                        
                        for account in db_accounts:
                            if isinstance(account, dict):
                                username = account.get('username', '')
                                success_rate = account.get('success_rate', 0.0)
                                crawl_count = account.get('crawl_count', 0)
                                category = account.get('category', '預設')
                                
                                if username:
                                    default_accounts.append({
                                        'username': username,
                                        'category': category,
                                        'success_rate': success_rate,
                                        'crawl_count': crawl_count
                                    })
                                    
                    elif hasattr(self.account_manager, 'get_all_accounts'):
                        # core AccountManager - 需要額外獲取統計數據
                        simple_accounts = self.account_manager.get_all_accounts()
                        self.add_crawler_log(f"從core AccountManager讀取到 {len(simple_accounts)} 個帳號（需要獲取統計數據）")
                        
                        # 如果core AccountManager返回了帳號，但我們需要統計數據
                        if simple_accounts:
                            # 嘗試從CrawlerAccountManager獲取統計數據
                            try:
                                from crawlers.account_manager import CrawlerAccountManager
                                crawler_manager = CrawlerAccountManager()
                                crawler_accounts = crawler_manager.get_accounts()
                                crawler_manager.close()
                                
                                # 創建統計數據字典
                                stats_dict = {}
                                for acc in crawler_accounts:
                                    if isinstance(acc, dict):
                                        stats_dict[acc.get('username', '')] = {
                                            'success_rate': acc.get('success_rate', 0.0),
                                            'crawl_count': acc.get('crawl_count', 0),
                                            'category': acc.get('category', '預設')
                                        }
                                
                                self.add_crawler_log(f"獲取到 {len(stats_dict)} 個帳號的統計數據")
                                
                                for account in simple_accounts:
                                    if isinstance(account, dict):
                                        username = account.get('username', '')
                                    else:
                                        username = str(account)
                                        
                                    if username:
                                        # 使用統計數據或默認值
                                        stats = stats_dict.get(username, {
                                            'success_rate': 0.0,
                                            'crawl_count': 0,
                                            'category': '預設'
                                        })
                                        
                                        self.add_crawler_log(f"匯入帳號 {username}: 成功率={stats['success_rate']:.1%}, 爬取次數={stats['crawl_count']}")
                                        
                                        default_accounts.append({
                                            'username': username,
                                            'category': stats['category'],
                                            'success_rate': stats['success_rate'],
                                            'crawl_count': stats['crawl_count']
                                        })
                                        
                            except Exception as e:
                                self.add_crawler_log(f"無法獲取統計數據: {e}")
                                # 使用默認值
                                for account in simple_accounts:
                                    if isinstance(account, dict):
                                        username = account.get('username', '')
                                    else:
                                        username = str(account)
                                        
                                    if username:
                                        default_accounts.append({
                                            'username': username,
                                            'category': '預設',
                                            'success_rate': 0.0,
                                            'crawl_count': 0
                                        })
                                        
                except Exception as e:
                    self.add_crawler_log(f"從現有帳號管理器讀取失敗: {e}")
                    import traceback
                    traceback.print_exc()
            
            # 如果所有方法都失敗，使用內建帳號
            if not default_accounts:
                builtin_accounts = ["meta", "instagram", "zuck", "threads"]
                for username in builtin_accounts:
                    default_accounts.append({
                        'username': username,
                        'category': '內建',
                        'success_rate': 0.0,
                        'crawl_count': 0
                    })
                self.add_crawler_log(f"使用內建預設帳號：{len(builtin_accounts)} 個")
            
            # 添加統計總結
            self.add_crawler_log(f"總共準備匯入 {len(default_accounts)} 個帳號")
            if default_accounts:
                has_stats = sum(1 for acc in default_accounts if acc['crawl_count'] > 0)
                self.add_crawler_log(f"其中 {has_stats} 個帳號有爬取統計數據")
            
            # 加入到UI表格（不重複）
            imported_count = 0
            for account in default_accounts:
                username = account['username']
                
                # 檢查UI表格中是否已存在
                exists_in_ui = False
                for row in range(self.accounts_table.rowCount()):
                    existing_username = self.accounts_table.item(row, 0)
                    if existing_username and existing_username.text() == username:
                        exists_in_ui = True
                        break
                
                if not exists_in_ui:
                    # 添加到UI表格
                    row = self.accounts_table.rowCount()
                    self.accounts_table.insertRow(row)
                    
                    username_item = QTableWidgetItem(username)
                    username_item.setFont(self.standard_font)
                    
                    category_item = QTableWidgetItem(account['category'])
                    category_item.setFont(self.standard_font)
                    
                    success_rate_item = QTableWidgetItem(f"{account['success_rate']:.1%}")
                    success_rate_item.setFont(self.standard_font)
                    
                    crawl_count_item = QTableWidgetItem(str(account['crawl_count']))
                    crawl_count_item.setFont(self.standard_font)
                    
                    self.accounts_table.setItem(row, 0, username_item)
                    self.accounts_table.setItem(row, 1, category_item)
                    self.accounts_table.setItem(row, 2, success_rate_item)
                    self.accounts_table.setItem(row, 3, crawl_count_item)
                    
                    # 添加刪除按鈕
                    delete_btn = QPushButton("刪除")
                    delete_btn.setStyleSheet(self.delete_button_style)
                    delete_btn.clicked.connect(self._create_delete_handler(username))
                    
                    # 創建按鈕容器 - 移除白底背景，與表格背景一致
                    btn_widget = QWidget()
                    btn_widget.setStyleSheet("""
                        QWidget {
                            background-color: transparent;
                            border: none;
                        }
                    """)
                    btn_layout = QHBoxLayout(btn_widget)
                    btn_layout.setContentsMargins(10, 2, 10, 2)  # 左右增加，上下減少
                    btn_layout.setAlignment(Qt.AlignCenter)
                    btn_layout.addWidget(delete_btn)
                    
                    self.accounts_table.setCellWidget(row, 4, btn_widget)
                    
                    imported_count += 1
                    self.add_crawler_log(f"✅ 已匯入: {username} (成功率: {account['success_rate']:.1%}, 次數: {account['crawl_count']})")
            
            if imported_count > 0:
                QMessageBox.information(self, "成功", f"已匯入 {imported_count} 個預設帳號到列表")
                self.status_label.setText(f"已匯入 {imported_count} 個預設帳號，目前列表有 {self.accounts_table.rowCount()} 個帳號")
                self.add_crawler_log(f"🎉 匯入完成！共匯入 {imported_count} 個帳號")
            else:
                QMessageBox.information(self, "提示", "所有預設帳號都已在列表中")
                self.add_crawler_log("ℹ️ 所有帳號都已在列表中，無需重複匯入")
                
        except Exception as e:
            error_msg = f"匯入預設帳號時出錯: {str(e)}"
            self.add_crawler_log(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "錯誤", error_msg)
    
    def test_crawler(self):
        """測試爬蟲功能"""
        if self.accounts_table.rowCount() == 0:
            QMessageBox.warning(self, "警告", "請先添加要測試的帳號")
            return
        
        # 獲取第一個帳號進行測試
        first_username = self.accounts_table.item(0, 0).text()
        
        self.add_crawler_log("開始測試爬蟲功能...")
        self.add_crawler_log(f"測試帳號: {first_username}")
        
        try:
            # 測試爬蟲核心模組導入
            from core.workflow import run_crawler_workflow
            self.add_crawler_log("✅ 爬蟲工作流模組導入成功")
            
            # 測試爬蟲模組導入
            from crawlers.threads_crawler import run_crawler_pipeline
            self.add_crawler_log("✅ 爬蟲核心模組導入成功")
            
            # 測試帳號管理器
            if self.account_manager:
                self.add_crawler_log("✅ 帳號管理器已初始化")
            else:
                self.add_crawler_log("⚠️ 帳號管理器未初始化")
            
            # 測試資料庫連接
            if self.db_manager:
                self.add_crawler_log("✅ 資料庫管理器已初始化")
            else:
                self.add_crawler_log("⚠️ 資料庫管理器未初始化")
            
            # 檢查必要的依賴
            try:
                import playwright
                self.add_crawler_log("✅ Playwright 已安裝")
            except ImportError:
                self.add_crawler_log("❌ Playwright 未安裝")
            
            # 檢查資料庫文件
            db_files = ["threads_viral_db.sqlite", "database/threads_viral_db.sqlite"]
            db_exists = False
            for db_file in db_files:
                if os.path.exists(db_file):
                    self.add_crawler_log(f"✅ 找到資料庫文件: {db_file}")
                    db_exists = True
                    break
            
            if not db_exists:
                self.add_crawler_log("⚠️ 未找到資料庫文件")
            
            self.add_crawler_log("爬蟲測試完成")
            
            # 顯示測試結果摘要
            QMessageBox.information(
                self, "測試完成", 
                "爬蟲測試已完成，請查看詳細日誌。\n"
                "如果所有項目顯示 ✅，表示爬蟲功能可正常使用。"
            )
            
        except Exception as e:
            error_msg = f"測試過程中出錯: {str(e)}"
            self.add_crawler_log(f"❌ {error_msg}")
            QMessageBox.critical(self, "測試失敗", error_msg)
    
    def get_current_accounts_list(self):
        """獲取當前表格中顯示的帳號列表 - 確保爬蟲使用正確的帳號"""
        accounts = []
        for row in range(self.accounts_table.rowCount()):
            username_item = self.accounts_table.item(row, 0)
            if username_item:
                username = username_item.text()
                accounts.append({
                    'username': username,
                    'url': f"https://www.threads.net/@{username}"
                })
        
        return accounts
    
    def start_crawling(self):
        """開始爬蟲"""
        try:
            # 檢查是否有帳號
            accounts = self.get_current_accounts_list()
            if not accounts:
                QMessageBox.warning(self, "警告", "請先添加爬蟲帳號")
                return
            
            # 🆕 NEW: 大規模爬取智能建議
            account_count = len(accounts)
            batch_size = self.batch_account_limit_field.value() if self.batch_account_limit_field else 10
            
            if account_count > 200:
                # 超大規模爬取警告
                suggested_batch = min(15, batch_size)
                warning_msg = f"""🚨 檢測到超大規模爬取（{account_count}個帳號）

💡 建議設定：
• 批量大小：{suggested_batch}（當前：{batch_size}）
• 篇數/帳號：10-15篇（當前：{self.post_limit_field.value()}）
• 預估時間：{account_count * 8 // 60}分鐘

⚠️ 注意事項：
• 請確保電腦有充足內存（建議8GB+）
• 爬取過程中避免運行其他重量級程序
• 建議分批執行，每次100-150個帳號

是否要自動調整為建議設定？"""
                
                reply = QMessageBox.question(
                    self, "大規模爬取建議", warning_msg,
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
                )
                
                if reply == QMessageBox.Cancel:
                    return
                elif reply == QMessageBox.Yes:
                    # 自動調整設定
                    self.batch_account_limit_field.setValue(suggested_batch)
                    if self.post_limit_field.value() > 15:
                        self.post_limit_field.setValue(15)
                    self.add_crawler_log(f"✅ 已自動調整為建議設定：批量{suggested_batch}，篇數{self.post_limit_field.value()}")
                    
            elif account_count > 100:
                # 中規模爬取提醒
                suggested_batch = min(25, batch_size)
                info_msg = f"""📊 中規模爬取（{account_count}個帳號）

💡 建議設定：
• 批量大小：{suggested_batch}（當前：{batch_size}）
• 預估時間：{account_count * 6 // 60}分鐘

是否要調整批量大小？"""
                
                reply = QMessageBox.question(
                    self, "中規模爬取建議", info_msg,
                    QMessageBox.Yes | QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    self.batch_account_limit_field.setValue(suggested_batch)
                    self.add_crawler_log(f"✅ 已調整批量大小為：{suggested_batch}")
            
            elif account_count > 50 and batch_size > 30:
                # 批次過大警告
                QMessageBox.warning(
                    self, "批次設定警告", 
                    f"當前批量設定（{batch_size}）對於{account_count}個帳號可能過大，\n"
                    f"建議調整為25以下，避免系統過載。"
                )
            
            # 檢查是否已經有爬蟲在運行
            if self.crawler_thread and self.crawler_thread.isRunning():
                QMessageBox.warning(self, "警告", "爬蟲已在運行中")
                return
            
            # 更新所有相關按鈕狀態
            self.start_crawl_btn.setEnabled(False)
            self.stop_crawl_btn.setEnabled(True)
            self.stop_crawl_btn.setVisible(True)  # 顯示停止按鈕
            
            # 顯示進度條
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            # 更新狀態
            self.update_crawler_status("準備開始爬取...")
            self.add_crawler_log(f"開始爬取 {len(accounts)} 個帳號")
            
            # 獲取爬取參數
            post_limit = self.post_limit_field.value() if self.post_limit_field else 20
            min_likes = self.min_likes_field.value() if self.min_likes_field else 1000
            batch_size = self.batch_account_limit_field.value() if self.batch_account_limit_field else 10
            
            # 嘗試啟動真實爬蟲執行緒
            try:
                from ui.modules.crawler_thread import CrawlerThread
                self.crawler_thread = CrawlerThread(
                    accounts=accounts,
                    post_limit=post_limit,
                    min_likes=min_likes,
                    batch_account_limit=batch_size
                )
                
                # 連接信號
                self.crawler_thread.update_progress.connect(self.update_crawler_progress)
                self.crawler_thread.update_status.connect(self.update_crawler_status)
                self.crawler_thread.update_detail.connect(self.update_crawler_detail)
                self.crawler_thread.crawling_finished.connect(self.on_crawling_finished)
                # 🆕 NEW: 連接媒體下載請求信號
                self.crawler_thread.media_download_requested.connect(self.on_auto_media_download_requested)
                
                # 啟動執行緒
                self.crawler_thread.start()
                
            except ImportError as e:
                self.add_crawler_log(f"無法導入爬蟲執行緒模組: {e}")
                # 使用模擬爬取
                self.simulate_crawling()
            except Exception as e:
                self.add_crawler_log(f"啟動爬蟲執行緒時出錯: {e}")
                # 重置按鈕狀態
                self.reset_crawler_buttons()
                QMessageBox.critical(self, "錯誤", f"啟動爬蟲時出錯: {str(e)}")
                
        except Exception as e:
            error_msg = f"啟動爬蟲時出錯: {str(e)}"
            self.add_crawler_log(error_msg)
            QMessageBox.critical(self, "錯誤", error_msg)
            
            # 重置按鈕狀態
            self.reset_crawler_buttons()
    
    def reset_crawler_buttons(self):
        """重置爬蟲按鈕狀態"""
        self.start_crawl_btn.setEnabled(True)
        self.stop_crawl_btn.setEnabled(False)
        self.stop_crawl_btn.setVisible(False)  # 隱藏停止按鈕
        
        # 🆕 NEW: 重置媒體下載按鈕狀態
        if hasattr(self, 'download_media_btn'):
            self.download_media_btn.setEnabled(True)
            self.download_media_btn.setText("下載爆文媒體")
    
    def simulate_crawling(self):
        """模擬爬取過程"""
        self.update_crawler_status("模擬爬取中...")
        
        # 模擬進度更新
        progress = 0
        
        def update_progress():
            nonlocal progress
            progress += 10
            self.update_crawler_progress(progress)
            self.add_crawler_log(f"已完成 {progress}%")
            
            if progress >= 100:
                self.on_crawling_finished(True, None, {"總計": "模擬完成"})
            else:
                QTimer.singleShot(1000, update_progress)
        
        QTimer.singleShot(500, update_progress)
    
    def stop_crawling(self):
        """停止爬取 - 強化版本"""
        try:
            self.add_crawler_log("🛑 用戶請求停止爬取...")
            
            if self.crawler_thread and self.crawler_thread.isRunning():
                self.add_crawler_log("正在停止爬蟲執行緒...")
                
                # 更新UI狀態為停止中
                self.update_crawler_status("正在停止爬蟲，請稍候...")
                
                # 禁用停止按鈕，防止重複點擊
                self.stop_crawl_btn.setEnabled(False)
                
                # 調用執行緒的停止方法
                self.crawler_thread.stop()
                
                # 等待執行緒結束（最多等待5秒）
                if self.crawler_thread.wait(5000):  # 5秒超時
                    self.add_crawler_log("✅ 爬蟲執行緒已成功停止")
                else:
                    self.add_crawler_log("⚠️ 爬蟲執行緒未能在5秒內停止，將強制終止")
                    
                    # 強制終止
                    self.crawler_thread.terminate()
                    if self.crawler_thread.wait(2000):  # 再等2秒
                        self.add_crawler_log("✅ 爬蟲執行緒已被強制終止")
                    else:
                        self.add_crawler_log("❌ 無法終止爬蟲執行緒")
                
                # 清理執行緒引用
                self.crawler_thread = None
                
            else:
                self.add_crawler_log("⚠️ 沒有正在運行的爬蟲執行緒")
                # 直接調用完成回調
                self.on_crawling_finished(False, None, {"錯誤": "沒有正在運行的爬蟲"})
                
        except Exception as e:
            error_msg = f"停止爬蟲時出錯: {str(e)}"
            self.add_crawler_log(f"❌ {error_msg}")
            print(error_msg)
            import traceback
            traceback.print_exc()
            
            # 確保UI狀態被重置
            self.on_crawling_finished(False, None, {"錯誤": error_msg})
    
    def update_crawler_progress(self, value):
        """更新爬蟲進度"""
        self.progress_bar.setValue(value)
    
    def update_crawler_status(self, message):
        """更新爬蟲狀態"""
        self.status_label.setText(message)
        # 同時更新監控摘要
        if hasattr(self, 'monitor_summary'):
            self.monitor_summary.setText(message)
    
    def update_crawler_detail(self, detail_data):
        """更新爬蟲詳細資訊"""
        if isinstance(detail_data, dict):
            detail_text = "\n".join([f"{k}: {v}" for k, v in detail_data.items()])
        else:
            detail_text = str(detail_data)
        
        self.add_crawler_log(detail_text)
    
    def on_crawling_finished(self, success, temp_file=None, result_summary=None):
        """爬取完成回調 - 顯示詳細監控報告（包含媒體下載統計）"""
        # 重置按鈕狀態
        self.reset_crawler_buttons()
        
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText("爬取完成")
            self.add_crawler_log("=" * 50)
            self.add_crawler_log("🎉 爬取完成！監控報告如下：")
            self.add_crawler_log("=" * 50)
            
            if result_summary and isinstance(result_summary, dict):
                # 顯示詳細統計報告
                self.add_crawler_log("📊 爬取統計報告：")
                
                # 基本信息
                accounts_count = result_summary.get('accounts_count', 0)
                self.add_crawler_log(f"   爬取帳號數量：{accounts_count} 個")
                
                # 帖子統計
                total_posts = result_summary.get('total_posts_crawled', 0)
                viral_posts = result_summary.get('viral_posts_crawled', 0)
                new_posts = result_summary.get('new_posts', total_posts)
                new_viral = result_summary.get('new_viral_posts', viral_posts)
                
                self.add_crawler_log(f"   📝 共爬取帖子：{total_posts} 篇")
                self.add_crawler_log(f"   🔥 其中爆文：{viral_posts} 篇")
                self.add_crawler_log(f"   ✨ 新帖子：{new_posts} 篇")
                self.add_crawler_log(f"   💥 新爆文：{new_viral} 篇")
                
                # 爆文比例
                if total_posts > 0:
                    viral_ratio = (viral_posts / total_posts) * 100
                    self.add_crawler_log(f"   📈 爆文比例：{viral_ratio:.1f}%")
                
                # 🆕 NEW: 媒體下載統計報告
                media_stats = result_summary.get('media_download_stats', {})
                if media_stats:
                    self.add_crawler_log("")
                    self.add_crawler_log("🖼️ 媒體下載報告：")
                    
                    viral_with_media = media_stats.get('viral_posts_with_media', 0)
                    total_media_files = media_stats.get('total_media_files', 0)
                    successful_downloads = media_stats.get('successful_downloads', 0)
                    failed_downloads = media_stats.get('failed_downloads', 0)
                    existing_files = media_stats.get('existing_files', 0)
                    
                    self.add_crawler_log(f"   📁 有媒體的爆文：{viral_with_media} 篇")
                    self.add_crawler_log(f"   🖼️ 媒體檔案總數：{total_media_files} 個")
                    self.add_crawler_log(f"   ✅ 成功下載：{successful_downloads} 個")
                    self.add_crawler_log(f"   ❌ 下載失敗：{failed_downloads} 個")
                    self.add_crawler_log(f"   📦 已存在檔案：{existing_files} 個")
                    
                    # 下載成功率
                    if total_media_files > 0:
                        download_success_rate = (successful_downloads / total_media_files) * 100
                        self.add_crawler_log(f"   📊 下載成功率：{download_success_rate:.1f}%")
                    
                    # 媒體下載效率
                    media_duration = media_stats.get('download_duration_seconds', 0)
                    if media_duration > 0 and successful_downloads > 0:
                        files_per_second = successful_downloads / media_duration
                        self.add_crawler_log(f"   ⚡ 下載效率：{files_per_second:.2f} 檔案/秒")
                    
                    # 檔案大小統計
                    total_size_mb = media_stats.get('total_size_mb', 0)
                    if total_size_mb > 0:
                        if total_size_mb >= 1024:
                            total_size_gb = total_size_mb / 1024
                            self.add_crawler_log(f"   💾 下載容量：{total_size_gb:.2f} GB")
                        else:
                            self.add_crawler_log(f"   💾 下載容量：{total_size_mb:.2f} MB")
                
                # 時間統計
                crawl_duration = result_summary.get('crawl_duration', 'N/A')
                start_time = result_summary.get('start_time', 'N/A')
                end_time = result_summary.get('end_time', 'N/A')
                
                self.add_crawler_log("")
                self.add_crawler_log("⏰ 時間統計：")
                self.add_crawler_log(f"   總爬取時間：{crawl_duration}")
                self.add_crawler_log(f"   開始時間：{start_time}")
                self.add_crawler_log(f"   結束時間：{end_time}")
                
                # 資料庫統計
                total_in_db = result_summary.get('total_posts_in_db', 0)
                viral_in_db = result_summary.get('total_viral_in_db', 0)
                min_likes = result_summary.get('min_likes_threshold', 1000)
                
                self.add_crawler_log("")
                self.add_crawler_log("📚 資料庫統計：")
                self.add_crawler_log(f"   資料庫總帖子數：{total_in_db} 篇")
                self.add_crawler_log(f"   資料庫總爆文數：{viral_in_db} 篇")
                self.add_crawler_log(f"   爆文判定標準：≥ {min_likes} 讚")
                
                # 效率統計
                duration_seconds = result_summary.get('duration_seconds', 0)
                if duration_seconds > 0 and total_posts > 0:
                    posts_per_minute = (total_posts / duration_seconds) * 60
                    self.add_crawler_log(f"   ⚡ 爬取效率：{posts_per_minute:.1f} 篇/分鐘")
                
                # 🆕 NEW: 媒體處理效率統計
                if media_stats and media_stats.get('successful_downloads', 0) > 0:
                    total_crawl_duration = duration_seconds
                    if total_crawl_duration > 0:
                        media_per_minute = (media_stats.get('successful_downloads', 0) / total_crawl_duration) * 60
                        self.add_crawler_log(f"   📸 媒體處理效率：{media_per_minute:.1f} 檔案/分鐘")
                
                self.add_crawler_log("=" * 50)
                
                # 創建簡潔的狀態訊息
                media_summary = ""
                if media_stats and media_stats.get('successful_downloads', 0) > 0:
                    media_summary = f"，下載 {media_stats.get('successful_downloads', 0)} 個媒體檔案"
                
                status_msg = f"爬取完成！共 {total_posts} 篇帖子（{viral_posts} 篇爆文）{media_summary}，耗時 {crawl_duration}"
                self.update_crawler_status(status_msg)
                
            else:
                # 處理舊格式或簡單格式的結果摘要
                if result_summary:
                    for key, value in result_summary.items():
                        self.add_crawler_log(f"   {key}: {value}")
                else:
                    self.add_crawler_log("   爬取完成，但無詳細統計數據")
            
            # 通知父組件刷新數據
            if self.parent and hasattr(self.parent, 'refresh_dashboard_stats'):
                self.parent.refresh_dashboard_stats()
                
        else:
            self.update_crawler_status("爬取失敗或被取消")
            self.add_crawler_log("=" * 50)
            self.add_crawler_log("❌ 爬取失敗或被取消")
            
            if result_summary and isinstance(result_summary, dict):
                error_msg = result_summary.get('error', '未知錯誤')
                self.add_crawler_log(f"   錯誤信息：{error_msg}")
            
            self.add_crawler_log("=" * 50)
    
    def on_accounts_updated(self):
        """帳號統計更新回調 - 刷新帳號表格以顯示最新統計數據"""
        try:
            self.add_crawler_log("🔄 刷新帳號統計數據...")
            self.update_accounts_table()
            self.add_crawler_log("✅ 帳號統計數據已更新")
        except Exception as e:
            self.add_crawler_log(f"❌ 刷新帳號統計失敗: {e}")
    
    def add_crawler_log(self, message):
        """添加爬蟲日誌"""
        if self.detail_text:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.detail_text.append(f"[{timestamp}] {message}")
            
            # 自動滾動到底部
            scrollbar = self.detail_text.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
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
        
        # 單純左右鍵：也切換主標籤頁（爬蟲頁面沒有子分頁）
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
    
    def keyPressEvent(self, event):
        """處理快捷鍵"""
        if event.key() == Qt.Key_F5:  # F5 刷新帳號列表
            self.update_accounts_table()
        elif event.key() == Qt.Key_F9:  # F9 開始爬蟲
            if self.start_crawl_btn.isEnabled():
                self.start_crawling()
        elif event.key() == Qt.Key_Escape:  # ESC 停止爬蟲
            if self.stop_crawl_btn.isEnabled():
                self.stop_crawling()
        else:
            super().keyPressEvent(event)
    
    def start_media_download(self):
        """啟動獨立的媒體下載功能"""
        try:
            # 檢查是否有爆文數據
            if not self.db_manager:
                QMessageBox.warning(self, "警告", "資料庫管理器未初始化，無法下載媒體")
                return
            
            # 獲取當前設定的最低讚數
            min_likes = self.min_likes_field.value() if hasattr(self, 'min_likes_field') else 1000
            
            # 檢查資料庫中是否有爆文
            try:
                from database.models import ThreadsDatabase
                db = ThreadsDatabase()
                viral_posts = db.get_viral_posts(min_likes=min_likes)
                
                if not viral_posts:
                    QMessageBox.information(self, "提示", 
                        f"資料庫中沒有找到讚數 >= {min_likes} 的爆文\n\n"
                        f"請先執行爬蟲獲取數據，或調整最低讚數設定")
                    return
                
                # 統計有媒體的爆文數量
                posts_with_media = []
                for post in viral_posts:
                    media_urls = post.get('media_urls', [])
                    if isinstance(media_urls, str) and media_urls.strip():
                        try:
                            import json
                            media_urls = json.loads(media_urls)
                        except:
                            media_urls = [url.strip() for url in media_urls.split(',') if url.strip()]
                    
                    if media_urls:
                        posts_with_media.append(post)
                
                if not posts_with_media:
                    QMessageBox.information(self, "提示", 
                        f"找到 {len(viral_posts)} 個爆文，但都沒有媒體檔案\n\n"
                        f"沒有可下載的媒體")
                    return
                
                # 詢問用戶確認
                reply = QMessageBox.question(self, "確認下載", 
                    f"找到 {len(viral_posts)} 個爆文，其中 {len(posts_with_media)} 個有媒體檔案\n\n"
                    f"最低讚數門檻：{min_likes}\n"
                    f"預估媒體檔案數量：約 {len(posts_with_media) * 2} 個\n\n"
                    f"確定要開始下載媒體嗎？",
                    QMessageBox.Yes | QMessageBox.No)
                
                if reply != QMessageBox.Yes:
                    return
                
            except Exception as e:
                QMessageBox.critical(self, "錯誤", f"檢查爆文數據時出錯：{e}")
                return
            
            # 啟動媒體下載執行緒
            self.start_media_download_thread(min_likes)
            
        except Exception as e:
            QMessageBox.critical(self, "錯誤", f"啟動媒體下載時出錯：{e}")
            import traceback
            traceback.print_exc()
    
    def start_media_download_thread(self, min_likes):
        """啟動媒體下載執行緒"""
        try:
            from PyQt5.QtCore import QThread, pyqtSignal
            import time
            
            class MediaDownloadThread(QThread):
                """媒體下載執行緒"""
                progress_updated = pyqtSignal(str)  # 進度信號
                finished = pyqtSignal(bool, dict)   # 完成信號
                
                def __init__(self, min_likes):
                    super().__init__()
                    self.min_likes = min_likes
                    self.is_running = True
                
                def run(self):
                    """執行媒體下載"""
                    try:
                        self.progress_updated.emit("初始化媒體下載器...")
                        
                        from core.media_manager import get_media_manager
                        from database.models import ThreadsDatabase
                        
                        # 初始化
                        db = ThreadsDatabase()
                        media_manager = get_media_manager(db_manager=db)
                        
                        self.progress_updated.emit(f"開始下載讚數 >= {self.min_likes} 的爆文媒體...")
                        
                        # 執行下載
                        start_time = time.time()
                        result = media_manager.process_viral_posts_media(min_likes=self.min_likes)
                        end_time = time.time()
                        
                        # 加入時間統計
                        result['duration_seconds'] = int(end_time - start_time)
                        result['duration_minutes'] = f"{(end_time - start_time) / 60:.1f}"
                        
                        self.progress_updated.emit("媒體下載完成！")
                        self.finished.emit(True, result)
                        
                    except Exception as e:
                        self.progress_updated.emit(f"媒體下載失敗：{e}")
                        self.finished.emit(False, {'error': str(e)})
                        import traceback
                        traceback.print_exc()
                
                def stop(self):
                    self.is_running = False
            
            # 創建並啟動執行緒
            self.media_download_thread = MediaDownloadThread(min_likes)
            self.media_download_thread.progress_updated.connect(self.on_media_download_progress)
            self.media_download_thread.finished.connect(self.on_media_download_finished)
            
            # 更新按鈕狀態
            self.download_media_btn.setEnabled(False)
            self.download_media_btn.setText("下載中...")
            
            # 啟動執行緒
            self.media_download_thread.start()
            
            self.add_crawler_log("=" * 40)
            self.add_crawler_log("開始獨立媒體下載...")
            self.add_crawler_log("=" * 40)
            
        except Exception as e:
            QMessageBox.critical(self, "錯誤", f"啟動媒體下載執行緒時出錯：{e}")
    
    def on_media_download_progress(self, message):
        """媒體下載進度回調"""
        self.add_crawler_log(message)
    
    def on_media_download_finished(self, success, result):
        """媒體下載完成回調"""
        # 重置按鈕狀態
        self.download_media_btn.setEnabled(True)
        self.download_media_btn.setText("下載爆文媒體")
        
        if success:
            processed_posts = result.get('processed', 0)
            success_count = result.get('success', 0)
            failed_count = result.get('failed', 0)
            existing_count = result.get('existing', 0)
            total_files = result.get('total_media_files', 0)
            duration = result.get('duration_minutes', '0')
            
            # 🆕 NEW: 分別統計圖片和影片
            images_new = result.get('images_downloaded', 0)
            videos_new = result.get('videos_downloaded', 0)
            images_existing = result.get('images_existing', 0)
            videos_existing = result.get('videos_existing', 0)
            
            self.add_crawler_log("=" * 40)
            self.add_crawler_log("媒體下載完成！統計報告：")
            self.add_crawler_log(f"   處理爆文數量：{processed_posts} 篇")
            self.add_crawler_log(f"   總媒體檔案：{total_files} 個")
            self.add_crawler_log(f"   新成功下載：{success_count} 個（圖片: {images_new}, 影片: {videos_new}）")
            self.add_crawler_log(f"   已存在檔案：{existing_count} 個（圖片: {images_existing}, 影片: {videos_existing}）")
            self.add_crawler_log(f"   下載失敗：{failed_count} 個檔案")
            self.add_crawler_log(f"   耗時：{duration} 分鐘")
            
            # 🆕 NEW: 媒體類型分布統計
            if total_files > 0:
                skip_rate = (existing_count / total_files) * 100
                self.add_crawler_log(f"   去重效率：{skip_rate:.1f}% 檔案已存在")
                
                total_images = images_new + images_existing
                total_videos = videos_new + videos_existing
                if total_images > 0 or total_videos > 0:
                    image_ratio = (total_images / (total_images + total_videos)) * 100
                    video_ratio = (total_videos / (total_images + total_videos)) * 100
                    self.add_crawler_log(f"   媒體分布：{image_ratio:.1f}% 圖片，{video_ratio:.1f}% 影片")
            
            if success_count > 0:
                self.add_crawler_log(f"   下載效率：{success_count / float(duration or 1):.1f} 檔案/分鐘")
            
            self.add_crawler_log("=" * 40)
            
            # 🆕 NEW: 更詳細的完成對話框
            summary_msg = f"媒體下載完成！\n\n"
            summary_msg += f"處理 {processed_posts} 個爆文\n"
            summary_msg += f"總計 {total_files} 個媒體檔案\n"
            
            if images_new > 0 or videos_new > 0:
                summary_msg += f"新下載 {success_count} 個檔案\n"
                if images_new > 0:
                    summary_msg += f"  → 圖片: {images_new} 個\n"
                if videos_new > 0:
                    summary_msg += f"  → 影片: {videos_new} 個\n"
            
            if existing_count > 0:
                summary_msg += f"跳過 {existing_count} 個已存在檔案\n"
                if images_existing > 0:
                    summary_msg += f"  → 圖片: {images_existing} 個\n"
                if videos_existing > 0:
                    summary_msg += f"  → 影片: {videos_existing} 個\n"
            
            if failed_count > 0:
                summary_msg += f"失敗 {failed_count} 個檔案\n"
                
            summary_msg += f"耗時 {duration} 分鐘"
            
            QMessageBox.information(self, "下載完成", summary_msg)
        else:
            error_msg = result.get('error', '未知錯誤')
            self.add_crawler_log(f"媒體下載失敗：{error_msg}")
            QMessageBox.critical(self, "下載失敗", f"媒體下載失敗：\n{error_msg}")
    
    def on_auto_media_download_requested(self, min_likes):
        """處理自動媒體下載請求 - 爬蟲完成後自動觸發"""
        try:
            self.add_crawler_log(f"📸 收到自動媒體下載請求，讚數門檻: {min_likes}")
            self.add_crawler_log("🚀 開始自動媒體下載...")
            
            # 更新狀態
            self.update_crawler_status(f"正在下載讚數≥{min_likes}的爆文媒體...")
            
            # 調用現有的媒體下載方法
            self.start_media_download_thread(min_likes)
            
        except Exception as e:
            error_msg = f"自動媒體下載失敗: {str(e)}"
            self.add_crawler_log(f"❌ {error_msg}")
            print(error_msg)
            import traceback
            traceback.print_exc()

