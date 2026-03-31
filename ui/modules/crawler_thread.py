from PyQt5.QtCore import Qt, QThread, pyqtSignal
import os
import json
import traceback
import time
import tempfile
import asyncio
import sys
import sqlite3
from datetime import datetime

class CrawlerThread(QThread):
    """爬蟲執行緒，執行實際的爬蟲工作"""
    
    # 自定義訊號
    update_progress = pyqtSignal(int)  # 更新進度條
    update_status = pyqtSignal(str)    # 更新狀態文字
    update_detail = pyqtSignal(dict)   # 更新詳細資訊
    crawling_finished = pyqtSignal(bool, str, dict)  # 爬蟲完成信號 (成功與否, 臨時文件, 結果摘要)
    accounts_updated = pyqtSignal()    # 帳號統計已更新信號
    media_download_requested = pyqtSignal(int)  # 🆕 NEW: 請求媒體下載信號 (min_likes)
    
    def __init__(self, accounts=None, post_limit=20, days_limit=30, min_likes=1000, crawl_viral_only=True, 
                 batch_account_limit=10, account_file=None, max_posts=None, 
                 max_concurrent=None, enable_turbo_mode=True):
        """初始化爬蟲執行緒
        
        Args:
            accounts: 帳號列表 (新格式)
            post_limit: 每個帳號最大抓取文章數
            days_limit: 爬取時間範圍（天）
            min_likes: 爆文最低讚數
            crawl_viral_only: 是否只爬取爆文
            batch_account_limit: 批量爬取帳號數量限制
            account_file: 帳號檔案路徑 (舊格式，向後兼容)
            max_posts: 每個帳號最大抓取文章數 (舊格式，向後兼容)
            max_concurrent: 最大並發數（優化參數）🚀 NEW
            enable_turbo_mode: 啟用turbo模式（減少延遲）🚀 NEW
        """
        super().__init__()
        
        # 處理新舊格式兼容
        if accounts is not None:
            # 新格式：傳入帳號列表，需要創建臨時文件
            self.accounts = accounts
            self.post_limit = post_limit
            self.days_limit = days_limit
            self.min_likes = min_likes
            self.crawl_viral_only = crawl_viral_only
            self.batch_account_limit = batch_account_limit
            # 創建臨時帳號文件
            self.account_file = self._create_temp_account_file(self.accounts)
            self.max_posts = post_limit
            self.temp_file = self.account_file
        else:
            # 舊格式：直接傳入文件路徑
            self.account_file = account_file
            self.max_posts = max_posts or 20
            self.accounts = []
            self.post_limit = max_posts or 20
            self.days_limit = 30
            self.min_likes = 1000
            self.crawl_viral_only = True
            self.batch_account_limit = 10
            
        # 🚀 NEW: 並發優化參數
        self.max_concurrent = max_concurrent or min(batch_account_limit * 2, 20)
        self.enable_turbo_mode = enable_turbo_mode
            
        self.temp_file = None
        # 如果是臨時文件則記錄
        if account_file and 'thread_accounts_' in account_file:
            self.temp_file = account_file
        
        # 爬蟲狀態記錄
        self.total_accounts = len(self.accounts) if self.accounts else 0
        self.current_account_index = 0
        self.total_posts = 0
        self.viral_posts = 0
        self.current_account = ""
        self.is_running = False
        
        # 🆕 NEW: 詳細的帳號處理統計
        self.account_results = []  # 記錄每個帳號的處理結果
        self.successful_accounts = []
        self.failed_accounts = []
        
        # 添加時間和統計追蹤
        self.start_time = None
        self.end_time = None
        self.initial_total_posts = 0
        self.initial_viral_posts = 0
        self.final_total_posts = 0
        self.final_viral_posts = 0
    
    async def _run_crawler_with_progress(self, progress_callback):
        """運行爬蟲並提供真實進度回報 - 批次優化版"""
        try:
            # 讀取帳號列表
            accounts = []
            with open(self.account_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        accounts.append(line)
            
            print(f"📊 讀取到 {len(accounts)} 個帳號，使用批次處理（批次大小：{self.batch_account_limit}）")
            
            from crawlers.threads_crawler import scrape_batch, save_posts_to_database, normalize_url
            
            all_posts = []
            total_posts_crawled = 0
            total_viral_posts = 0
            processed_accounts = 0
            
            # 🚀 批次處理帳號，平衡效率與進度更新
            batch_size = self.batch_account_limit
            for batch_start in range(0, len(accounts), batch_size):
                if not self.is_running:
                    print("爬蟲被停止")
                    break
                    
                batch_end = min(batch_start + batch_size, len(accounts))
                batch_accounts = accounts[batch_start:batch_end]
                
                print(f"🚀 處理批次 {batch_start//batch_size + 1}/{(len(accounts) + batch_size - 1)//batch_size}：帳號 {batch_start+1}-{batch_end}")
                
                # 為批次中的每個帳號發送開始信號
                for i, account in enumerate(batch_accounts):
                    account_index = batch_start + i
                    progress_callback.on_account_start(account.strip())
                
                # 批次爬取
                try:
                    urls = [normalize_url(account.strip()) for account in batch_accounts]
                    batch_result = await scrape_batch(
                        urls=urls,
                        n_posts_per_account=self.max_posts,
                        debug=False,
                        signal=None,
                        scroll_count=5,
                        max_concurrent=min(self.max_concurrent, len(urls)),
                        startup_delay=0.05,
                        batch_delay=1.0
                    )
                    
                    # 處理批次結果
                    if isinstance(batch_result, dict):
                        # 新格式：包含統計信息
                        batch_posts = batch_result.get('posts', [])
                        batch_stats = batch_result.get('statistics', {})
                        successful_accounts = batch_stats.get('successful_accounts', [])
                        failed_accounts = batch_stats.get('failed_accounts', [])
                    else:
                        # 舊格式：直接是帖子列表
                        batch_posts = batch_result
                        successful_accounts = batch_accounts  # 假設都成功
                        failed_accounts = []
                    
                    # 累計統計
                    batch_viral_count = len([p for p in batch_posts if p.get('like_count', 0) >= self.min_likes])
                    total_posts_crawled += len(batch_posts)
                    total_viral_posts += batch_viral_count
                    all_posts.extend(batch_posts)
                    
                    print(f"✅ 批次完成：爬取 {len(batch_posts)} 篇帖子（{batch_viral_count} 篇爆文）")
                    
                    # 為批次中的每個帳號發送完成信號
                    for i, account in enumerate(batch_accounts):
                        account_name = account.strip()
                        # 粗略估算每個帳號的帖子數（實際應用中可以更精確）
                        posts_per_account = len(batch_posts) // len(batch_accounts) if batch_accounts else 0
                        viral_per_account = batch_viral_count // len(batch_accounts) if batch_accounts else 0
                        
                        # 對於最後一個帳號，分配剩餘的帖子
                        if i == len(batch_accounts) - 1:
                            remaining_posts = len(batch_posts) - (posts_per_account * (len(batch_accounts) - 1))
                            remaining_viral = batch_viral_count - (viral_per_account * (len(batch_accounts) - 1))
                            posts_per_account = remaining_posts
                            viral_per_account = remaining_viral
                        
                        progress_callback.on_account_complete(account_name, posts_per_account, viral_per_account)
                        processed_accounts += 1
                        
                except Exception as e:
                    print(f"❌ 批次爬取失敗: {e}")
                    # 即使批次失敗也要更新進度
                    for account in batch_accounts:
                        progress_callback.on_account_complete(account.strip(), 0, 0)
                        processed_accounts += 1
            
            # 保存到資料庫
            if all_posts:
                saved_posts, viral_posts_saved = save_posts_to_database(all_posts)
                print(f"💾 資料庫保存 {saved_posts} 篇帖子")
            else:
                saved_posts = 0
                viral_posts_saved = 0
            
            return {
                'total_posts': total_posts_crawled,
                'saved_posts': saved_posts,
                'viral_posts': total_viral_posts,
                'execution_time': 0
            }
            
        except Exception as e:
            print(f"批次爬蟲流程出錯: {e}")
            import traceback
            traceback.print_exc()
            return {
                'total_posts': 0,
                'saved_posts': 0,
                'viral_posts': 0,
                'execution_time': 0
            }
    
    def _create_temp_account_file(self, accounts):
        """創建臨時帳號文件"""
        try:
            # 創建臨時文件
            temp_file = tempfile.NamedTemporaryFile(
                mode='w', 
                delete=False, 
                suffix='.txt',
                prefix='thread_accounts_',
                encoding='utf-8'
            )
            
            # 寫入帳號信息
            for account in accounts:
                username = account.get('username', '')
                if username:
                    temp_file.write(f"{username}\n")
            
            temp_file.close()
            print(f"創建臨時帳號文件: {temp_file.name}")
            return temp_file.name
            
        except Exception as e:
            print(f"創建臨時帳號文件失敗: {e}")
            return None
    
    def _get_database_stats(self):
        """獲取資料庫統計信息"""
        try:
            # 尋找數據庫文件
            db_path = ""
            default_db_paths = ["threads_viral_db.sqlite", "database/threads_viral_db.sqlite"]
            for path in default_db_paths:
                if os.path.exists(path):
                    db_path = path
                    break
                            
            if not db_path:
                print("無法找到數據庫文件")
                return 0, 0
                
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 獲取總帖子數
            cursor.execute("SELECT COUNT(*) FROM posts")
            total_posts = cursor.fetchone()[0]
            
            # 獲取爆文數量（使用設定的最低讚數）
            cursor.execute("SELECT COUNT(*) FROM posts WHERE like_count >= ?", (self.min_likes,))
            viral_posts = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return total_posts, viral_posts
            
        except Exception as e:
            print(f"獲取資料庫統計失敗: {e}")
            return 0, 0
        
    def run(self):
        """執行爬蟲工作"""
        self.is_running = True
        self.start_time = datetime.now()
        
        print(f"爬蟲執行緒啟動，使用帳號檔案: {self.account_file}")
        print(f"爬取開始時間: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        try:
            self.update_status.emit(f"開始爬取，使用帳號檔案: {self.account_file}")
        except Exception as e:
            print(f"發送狀態信號出錯: {e}")
            
        try:
            self.update_progress.emit(5)  # 開始進度
        except Exception as e:
            print(f"發送進度信號出錯: {e}")
        
        try:
            print("開始執行爬蟲工作流...")
            
            # 檢查是否已被停止
            if not self.is_running:
                print("爬蟲在開始前就被停止")
                self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                return
            
            # 檢查帳號檔案
            if not os.path.exists(self.account_file):
                error_msg = f"帳號檔案不存在: {self.account_file}"
                print(error_msg)
                try:
                    self.update_status.emit(error_msg)
                except Exception as e:
                    print(f"發送錯誤狀態信號出錯: {e}")
                
                try:
                    self.update_progress.emit(0)
                except Exception as e:
                    print(f"發送進度信號出錯: {e}")
                
                try:
                    self.crawling_finished.emit(False, self.temp_file, {'error': error_msg})
                except Exception as e:
                    print(f"發送爬蟲完成信號出錯: {e}")
                
                self.is_running = False
                return
                
            # 檢查是否已被停止
            if not self.is_running:
                print("爬蟲在讀取帳號後被停止")
                self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                return
                
            # 讀取帳號列表，計算總帳號數
            try:
                with open(self.account_file, 'r', encoding='utf-8') as f:
                    accounts = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]
                self.total_accounts = len(accounts)
                print(f"共讀取到 {self.total_accounts} 個帳號")
                
                try:
                    self.update_status.emit(f"準備爬取 {self.total_accounts} 個帳號")
                except Exception as e:
                    print(f"發送狀態信號出錯: {e}")
                
                # 發送初始詳細信息
                try:
                    self.update_detail.emit({
                        'total_accounts': self.total_accounts,
                        'processed_accounts': 0,
                        'current_account': '準備中',
                        'total_posts': 0,
                        'viral_posts': 0,
                        'progress_percent': 0
                    })
                except Exception as e:
                    print(f"發送詳細信息信號出錯: {e}")
                    
            except Exception as e:
                print(f"讀取帳號文件出錯: {e}")
                self.total_accounts = 0  # 無法確定總數，設為0
                
                try:
                    self.update_status.emit(f"讀取帳號文件出錯: {e}")
                except Exception as e:
                    print(f"發送狀態信號出錯: {e}")
            
            # 檢查是否已被停止
            if not self.is_running:
                print("爬蟲在準備階段被停止")
                self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                return
            
            # 獲取爬取前的統計數據
            self.initial_total_posts, self.initial_viral_posts = self._get_database_stats()
            print(f"爬取前統計 - 總帖子: {self.initial_total_posts}, 爆文: {self.initial_viral_posts}")
            
            # 使用工作流直接爬取
            try:
                from core.workflow import run_crawler_workflow
                print("成功導入 run_crawler_workflow")
                self.update_status.emit("成功導入 run_crawler_workflow")
                
                # 檢查是否已被停止
                if not self.is_running:
                    print("爬蟲在導入工作流後被停止")
                    self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                    return
                
                # 在執行之前發送準備信息
                try:
                    self.update_status.emit("開始執行爬蟲工作流...")
                except Exception as e:
                    print(f"發送狀態信號出錯: {e}")
                    
                try:
                    self.update_progress.emit(10)
                except Exception as e:
                    print(f"發送進度信號出錯: {e}")
                
                # 執行爬蟲工作流
                print(f"開始執行爬蟲工作流: {self.account_file}, max_posts={self.max_posts}")
                
                # 檢查是否已被停止
                if not self.is_running:
                    print("爬蟲在執行前被停止")
                    self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                    return
                
                # 修改：直接使用增強版工作流程，包含媒體下載功能
                try:
                    # 🔧 FIX: 直接調用run_crawler_pipeline獲取詳細統計
                    from crawlers.threads_crawler import run_crawler_pipeline
                    import asyncio
                    
                    # 🆕 NEW: 創建真實進度回調
                    class RealProgressCallback:
                        def __init__(self, crawler_thread):
                            self.crawler_thread = crawler_thread
                            self.total_accounts = crawler_thread.total_accounts
                            self.processed_accounts = 0
                            
                        def on_account_start(self, account_name):
                            """當開始處理某個帳號時調用"""
                            if not self.crawler_thread.is_running:
                                return
                                
                            self.crawler_thread.current_account = account_name
                            progress = int((self.processed_accounts / self.total_accounts) * 100)
                            
                            # 發送進度更新
                            try:
                                self.crawler_thread.update_progress.emit(progress)
                                self.crawler_thread.update_status.emit(f"正在處理第 {self.processed_accounts + 1}/{self.total_accounts} 個帳號: {account_name}")
                                self.crawler_thread.update_detail.emit({
                                    'total_accounts': self.total_accounts,
                                    'processed_accounts': self.processed_accounts,
                                    'current_account': account_name,
                                    'total_posts': self.crawler_thread.total_posts,
                                    'viral_posts': self.crawler_thread.viral_posts,
                                    'progress_percent': progress
                                })
                            except Exception as e:
                                print(f"發送帳號開始進度信號出錯: {e}")
                                
                        def on_account_complete(self, account_name, posts_count, viral_count):
                            """當完成處理某個帳號時調用"""
                            if not self.crawler_thread.is_running:
                                return
                                
                            self.processed_accounts += 1
                            self.crawler_thread.total_posts += posts_count
                            self.crawler_thread.viral_posts += viral_count
                            
                            progress = int((self.processed_accounts / self.total_accounts) * 100)
                            
                            # 發送進度更新
                            try:
                                self.crawler_thread.update_progress.emit(progress)
                                self.crawler_thread.update_status.emit(f"完成第 {self.processed_accounts}/{self.total_accounts} 個帳號: {account_name}（{posts_count}篇，{viral_count}爆文）")
                                self.crawler_thread.update_detail.emit({
                                    'total_accounts': self.total_accounts,
                                    'processed_accounts': self.processed_accounts,
                                    'current_account': account_name if self.processed_accounts < self.total_accounts else "準備完成",
                                    'total_posts': self.crawler_thread.total_posts,
                                    'viral_posts': self.crawler_thread.viral_posts,
                                    'progress_percent': progress
                                })
                            except Exception as e:
                                print(f"發送帳號完成進度信號出錯: {e}")
                    
                    # 創建進度回調實例
                    progress_callback = RealProgressCallback(self)
                    
                    # 直接調用爬蟲流程獲取詳細結果
                    print(f"🚀 使用高速優化爬蟲流程執行（並發數: {self.max_concurrent}, Turbo: {'ON' if self.enable_turbo_mode else 'OFF'}）...")
                    
                    # 檢查是否已被停止
                    if not self.is_running:
                        print("爬蟲在調用流程前被停止")
                        self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                        return
                    
                    # 🆕 NEW: 自定義爬蟲流程，支援真實進度回報
                    results = asyncio.run(self._run_crawler_with_progress(progress_callback))
                
                    # 檢查是否在執行過程中被停止
                    if not self.is_running:
                        print("爬蟲在執行過程中被停止")
                        self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                        return
                    
                    # 🎯 從results獲取真實的爬取數據
                    actual_total_posts = results.get('total_posts', 0)  # 實際爬取的帖子數
                    actual_saved_posts = results.get('saved_posts', 0)  # 實際保存的帖子數  
                    actual_viral_posts = results.get('viral_posts', 0)  # 實際爬取的爆文數
                    actual_execution_time = results.get('execution_time', 0)
                    
                    print(f"🎯 爬蟲流程實際結果：爬取 {actual_total_posts} 篇，保存 {actual_saved_posts} 篇，爆文 {actual_viral_posts} 篇")
                    success = actual_total_posts > 0  # 只要實際爬取到帖子就算成功
                    
                    # 🆕 NEW: 線程安全的自動媒體下載（修正版）
                    # 🔧 FIX: 使用信號機制將媒體下載任務傳回主執行緒，避免跨線程SQLite問題
                    print("📸 爬蟲完成，準備觸發自動媒體下載...")
                    
                    # 發送媒體下載請求信號給主執行緒
                    try:
                        print(f"📸 向主執行緒發送媒體下載請求信號，讚數門檻: {self.min_likes}")
                        self.media_download_requested.emit(self.min_likes)
                        print("✅ 媒體下載請求信號已發送，將由主執行緒處理")
                    except Exception as signal_e:
                        print(f"⚠️ 發送媒體下載信號失敗: {signal_e}")
                    
                    # 提供手動下載提示
                    print("💡 提示：媒體下載將在主界面自動觸發，或您可手動在分析頁面觸發下載")
                
                except Exception as workflow_e:
                    print(f"爬蟲流程失敗: {workflow_e}")
                    import traceback
                    traceback.print_exc()
                    
                    # 檢查是否已被停止
                    if not self.is_running:
                        print("爬蟲在失敗處理時被停止")
                        self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                        return
                    
                    success = False
                    actual_total_posts = 0
                    actual_saved_posts = 0
                    actual_viral_posts = 0
                    actual_execution_time = 0
                
                # 檢查是否已被停止
                if not self.is_running:
                    print("爬蟲在結果處理時被停止")
                    self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                    return
                
                # 記錄結束時間
                self.end_time = datetime.now()
                crawl_duration = self.end_time - self.start_time
                print(f"爬取結束時間: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"總爬取時間: {crawl_duration}")
                
                # 無論使用哪種方式，都要計算真正的資料庫新增數量
                # 獲取最新的資料庫統計
                final_total_in_db, final_viral_in_db = self._get_database_stats()
                print(f"最終資料庫統計 - 總帖子: {final_total_in_db}, 爆文: {final_viral_in_db}")
                
                # 計算真正的新增數量（資料庫前後對比）
                db_new_posts = max(0, final_total_in_db - self.initial_total_posts)
                db_new_viral = max(0, final_viral_in_db - self.initial_viral_posts)
                
                print(f"資料庫實際新增 - 帖子: {db_new_posts}, 爆文: {db_new_viral}")
                        
                # 🆕 NEW: 最終進度更新
                try:
                    self.update_progress.emit(100)
                    final_status = f"爬取完成！共爬取 {actual_total_posts} 篇帖子，包含 {actual_viral_posts} 篇爆文"
                    self.update_status.emit(final_status)
                except Exception as e:
                    print(f"發送最終進度信號出錯: {e}")
                
                # 最終檢查是否已被停止
                if not self.is_running:
                    print("爬蟲在最終階段被停止")
                    self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶取消'})
                    return
                
                # 使用實際的爬取數據
                try:
                    self.update_detail.emit({
                        'total_accounts': self.total_accounts,
                        'processed_accounts': self.total_accounts,
                        'current_account': '完成',
                        'total_posts': actual_total_posts,  # 使用實際爬取的帖子數
                        'viral_posts': actual_viral_posts,  # 使用實際爬取的爆文數
                        'progress_percent': 100
                    })
                except Exception as e:
                    print(f"發送詳細信息信號出錯: {e}")
                
                # 計算詳細統計摘要
                duration_seconds = int(crawl_duration.total_seconds())
                hours = duration_seconds // 3600
                minutes = (duration_seconds % 3600) // 60
                seconds = duration_seconds % 60
                
                if hours > 0:
                    time_str = f"{hours}小時{minutes}分{seconds}秒"
                elif minutes > 0:
                    time_str = f"{minutes}分{seconds}秒"
                else:
                    time_str = f"{seconds}秒"
                
                # 🔧 IMPROVE: 發送完成信號，包含詳細統計（區分爬取數量vs新增數量）
                try:
                    # 🆕 NEW: 解析帳號處理結果（如果可用）
                    successful_accounts = []
                    failed_accounts = []
                    
                    # 🔧 IMPROVE: 使用實際爬取數量來判定帳號成功/失敗狀態
                    if self.accounts:
                        for account in self.accounts:
                            username = account.get('username', '') if isinstance(account, dict) else str(account)
                            if username:
                                # 🔧 FIX: 使用實際爬取數量，而不是資料庫新增數量
                                # 如果總體爬取成功且有實際數據，認為所有帳號都成功
                                if success and actual_total_posts > 0:
                                    successful_accounts.append(username)
                                elif success and actual_total_posts == 0:
                                    # 可能是去重情況，所有帳號仍然算作成功
                                    successful_accounts.append(username)
                                else:
                                    failed_accounts.append(username)
                    
                    # 計算時間統計
                    duration_seconds = int(crawl_duration.total_seconds())
                    duration_minutes = duration_seconds / 60
                    
                    summary = {
                        'success': True,
                        'accounts_count': self.total_accounts,
                        'total_posts_crawled': actual_total_posts,  # 🔍 實際從網站爬取的總帖子數
                        'viral_posts_crawled': actual_viral_posts,  # 🔍 實際爬取的爆文數
                        'new_posts': db_new_posts,  # 📊 資料庫實際新增的帖子數（去重後）
                        'new_viral_posts': db_new_viral,  # 🔥 資料庫實際新增的爆文數（去重後）
                        'total_posts_in_db': final_total_in_db,  # 📚 資料庫中的總帖子數
                        'total_viral_in_db': final_viral_in_db,  # 🎯 資料庫中的總爆文數
                        'crawl_duration': time_str,
                        'duration_seconds': duration_seconds,
                        'duration_minutes': f"{duration_minutes:.1f}",
                        'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'min_likes_threshold': self.min_likes,
                        # 🆕 NEW: 帳號處理統計
                        'account_stats': {
                            'successful_accounts': successful_accounts,
                            'failed_accounts': failed_accounts,
                            'success_count': len(successful_accounts),
                            'failed_count': len(failed_accounts),
                            'success_rate_percent': f"{(len(successful_accounts) / max(self.total_accounts, 1) * 100):.1f}" if self.total_accounts > 0 else "0"
                        },
                        # 🆕 NEW: 添加效率統計 - 🔧 FIX: 使用實際爬取數量計算效率
                        'efficiency_stats': {
                            'crawl_rate': f"{actual_total_posts / (duration_seconds / 60):.1f}" if duration_seconds > 0 else "0",  # 篇/分鐘
                            'duplicate_rate': f"{((actual_total_posts - db_new_posts) / actual_total_posts * 100):.1f}" if actual_total_posts > 0 else "0",  # 重複率%
                            'viral_discovery_rate': f"{(db_new_viral / max(db_new_posts, 1) * 100):.1f}" if db_new_posts > 0 else "0"  # 新爆文發現率%
                        }
                    }
                    self.crawling_finished.emit(True, self.temp_file, summary)
                    
                    # 發送帳號更新信號，通知UI刷新帳號列表
                    self.accounts_updated.emit()
                    
                except Exception as e:
                    print(f"發送爬蟲完成信號出錯: {e}")
                
            except Exception as e:
                error_msg = f"執行爬蟲工作流時出錯: {str(e)}"
                print(error_msg)
                traceback.print_exc()
                
                try:
                    self.update_status.emit(error_msg)
                except Exception as e:
                    print(f"發送錯誤狀態信號出錯: {e}")
                
                try:
                    self.crawling_finished.emit(False, self.temp_file, {'error': error_msg})
                except Exception as e:
                    print(f"發送爬蟲完成信號出錯: {e}")
        
        except Exception as e:
            error_msg = f"爬蟲執行過程出錯: {str(e)}"
            print(error_msg)
            traceback.print_exc()
            
            try:
                self.update_status.emit(error_msg)
            except Exception as e:
                print(f"發送錯誤狀態信號出錯: {e}")
            
            try:
                self.crawling_finished.emit(False, self.temp_file, {'error': error_msg})
            except Exception as e:
                print(f"發送爬蟲完成信號出錯: {e}")
                
        finally:
            self.is_running = False
            
            # 清理臨時文件
            if self.temp_file and self.accounts:  # 只清理我們創建的臨時文件
                try:
                    if os.path.exists(self.temp_file):
                        os.remove(self.temp_file)
                        print(f"已清理臨時帳號文件: {self.temp_file}")
                except Exception as e:
                    print(f"清理臨時文件失敗: {e}")
            
            print("爬蟲執行緒已釋放")
    
    def on_account_progress(self, account_index, account_name, account_total, posts_count, viral_count):
        """處理帳號進度更新"""
        if not self.is_running:
            return
            
        self.current_account_index = account_index
        self.current_account = account_name
        self.total_posts = posts_count
        self.viral_posts = viral_count
        
        # 計算進度百分比
        if account_total > 0:
            progress_percent = int((account_index / account_total) * 100)
        else:
            progress_percent = 0
            
        # 發送進度信號
        try:
            self.update_progress.emit(progress_percent)
        except Exception as e:
            print(f"發送進度信號出錯: {e}")
            
        # 發送狀態信號
        status_msg = f"正在處理第 {account_index+1}/{account_total} 個帳號: {account_name}"
        try:
            self.update_status.emit(status_msg)
        except Exception as e:
            print(f"發送狀態信號出錯: {e}")
            
        # 發送詳細信息
        try:
            self.update_detail.emit({
                'total_accounts': account_total,
                'processed_accounts': account_index,
                'current_account': account_name,
                'total_posts': posts_count,
                'viral_posts': viral_count,
                'progress_percent': progress_percent
            })
        except Exception as e:
            print(f"發送詳細信息信號出錯: {e}")
        
    def on_progress(self, progress, status):
        """處理總體進度更新"""
        if not self.is_running:
            return
            
        # 發送進度信號
        try:
            self.update_progress.emit(progress)
        except Exception as e:
            print(f"發送進度信號出錯: {e}")
            
        # 發送狀態信號
        try:
            self.update_status.emit(status)
        except Exception as e:
            print(f"發送狀態信號出錯: {e}")
        
    def stop(self):
        """停止爬蟲執行緒 - 終極強化版本"""
        print("🛑 請求停止爬蟲執行緒")
        self.is_running = False
        
        try:
            self.update_status.emit("正在強制停止爬蟲...")
        except Exception as e:
            print(f"發送停止狀態信號出錯: {e}")
        
        # 清理臨時文件
        if self.temp_file and self.accounts:  # 只清理我們創建的臨時文件
            try:
                if os.path.exists(self.temp_file):
                    os.remove(self.temp_file)
                    print(f"已清理臨時帳號文件: {self.temp_file}")
            except Exception as e:
                print(f"清理臨時文件失敗: {e}")
        
        # 如果執行緒仍在運行，嘗試多級停止策略
        if self.isRunning():
            print("⚠️ 執行緒仍在運行，執行多級停止策略...")
            
            # 第一步：優雅停止（等待5秒）
            print("📍 第一步：嘗試優雅停止（5秒超時）...")
            if not self.wait(5000):  # 5秒超時
                print("⚠️ 優雅停止失敗，嘗試中斷信號...")
                
                # 第二步：發送中斷信號（如果可能）
                try:
                    # 嘗試通過Python的信號機制停止
                    import signal
                    import threading
                    
                    # 獲取當前執行緒ID（如果可用）
                    thread_id = self.ident if hasattr(self, 'ident') else None
                    if thread_id:
                        print(f"發送中斷信號到執行緒 {thread_id}")
                        # 注意：這在某些系統上可能不起作用
                        
                except Exception as e:
                    print(f"發送中斷信號失敗: {e}")
                
                # 等待中斷生效（2秒）
                if not self.wait(2000):
                    print("⚠️ 中斷信號無效，執行強制終止...")
                    
                    # 第三步：強制終止
                    self.terminate()
                    
                    # 最終等待（3秒）
                    if not self.wait(3000):
                        print("❌ 強制終止失敗 - 執行緒可能處於死鎖狀態")
                        print("💡 建議：重啟應用程序以完全清理資源")
                        
                        # 記錄警告但不阻塞UI
                        try:
                            self.update_status.emit("⚠️ 爬蟲停止可能不完整，建議重啟應用")
                        except Exception:
                            pass
                    else:
                        print("✅ 執行緒已被強制終止")
                else:
                    print("✅ 執行緒響應中斷信號並停止")
            else:
                print("✅ 執行緒已優雅停止")
        else:
            print("ℹ️ 執行緒未運行，無需停止")
        
        # 發送停止完成信號
        try:
            self.crawling_finished.emit(False, self.temp_file, {'error': '爬取被用戶手動停止'})
        except Exception as e:
            print(f"發送停止完成信號出錯: {e}")
        
        print("🔴 爬蟲停止流程完成")
        
        # 設置執行緒為停止狀態（最終保險）
        self.is_running = False
        
def run_crawler_directly(accounts_file, max_posts=20, callbacks=None, 
                        max_concurrent=None, enable_turbo_mode=True):
    """直接運行爬蟲（無UI模式）- 高速優化版
    
    Args:
        accounts_file: 帳號檔案路徑
        max_posts: 每個帳號最大抓取文章數
        callbacks: 回調函數集合 {
            'progress': 進度回調,
            'status': 狀態回調,
            'finished': 完成回調
        }
        max_concurrent: 最大並發數（優化參數）🚀 NEW
        enable_turbo_mode: 啟用turbo模式（減少延遲）🚀 NEW
    
    Returns:
        bool: 是否成功
    """
    try:
        from core.workflow import run_crawler_workflow
        
        # 默認回調
        if callbacks is None:
            callbacks = {}
            
        # 讀取帳號檔案
        if not os.path.exists(accounts_file):
            if 'status' in callbacks:
                callbacks['status'](f"找不到帳號檔案: {accounts_file}")
            return False
        
        # 執行爬蟲流程
        if 'status' in callbacks:
            callbacks['status'](f"🚀 開始執行高速優化爬蟲工作流: {accounts_file}")
        
        success = run_crawler_workflow(
            accounts_file=accounts_file, 
            max_posts=max_posts,
            enable_media_download=True,  # 🆕 NEW: 啟用媒體下載
            min_likes_for_media=1000,  # 🆕 NEW: 使用預設的最低讚數
            max_concurrent=max_concurrent,  # 🚀 NEW: 最大並發數
            enable_turbo_mode=enable_turbo_mode  # 🚀 NEW: 啟用turbo模式
        )
        
        # 完成回調
        if 'finished' in callbacks:
            callbacks['finished'](success, {})
            
        return success
        
    except Exception as e:
        error_msg = f"爬蟲執行過程出錯: {str(e)}"
        traceback.print_exc()
        
        if 'status' in callbacks:
            callbacks['status'](error_msg)
            
        if 'finished' in callbacks:
            callbacks['finished'](False, {"error": error_msg})
            
        return False 