#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 爬蟲帳號管理模組
提供帳號的資料庫存儲、導入導出和管理功能
"""

import os
import csv
import json
import sqlite3
import threading
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("account_manager")

class CrawlerAccountManager:
    def __init__(self, db_path: str = "threads_viral_db.sqlite"):
        """初始化帳號管理器"""
        self.db_path = db_path
        # 添加線程本地存儲
        self._local = threading.local()
        self.create_tables()
        
    def _get_connection(self):
        """獲取線程本地的資料庫連接"""
        if not hasattr(self._local, 'conn'):
            self._local.conn = sqlite3.connect(self.db_path)
        return self._local.conn
        
    def create_tables(self):
        """創建爬蟲帳號表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 創建爬蟲帳號表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS crawler_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            category TEXT,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_crawled_at TIMESTAMP,
            success_rate REAL DEFAULT 0.0,
            crawl_count INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1,
            notes TEXT
        )
        ''')
        
        conn.commit()
    
    def add_account(self, username: str, category: str = None, notes: str = None) -> bool:
        """添加單個爬蟲帳號"""
        if not username:
            logger.error("帳號名稱不能為空")
            return False
            
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
            INSERT OR IGNORE INTO crawler_accounts (username, category, notes)
            VALUES (?, ?, ?)
            ''', (username, category, notes))
            conn.commit()
            
            # 檢查是否已插入（影響的行數>0）
            if cursor.rowcount > 0:
                logger.info(f"成功添加帳號: {username}")
                return True
            else:
                logger.warning(f"帳號 {username} 已存在，未添加")
                return False
        except Exception as e:
            logger.error(f"添加帳號 {username} 時出錯: {e}")
            return False
    
    def add_accounts_batch(self, accounts: List[Dict]) -> int:
        """批量添加爬蟲帳號，返回成功添加的數量"""
        if not accounts:
            return 0
            
        added_count = 0
        for account in accounts:
            username = account.get("username")
            if username and self.add_account(
                username,
                account.get("category"),
                account.get("notes")
            ):
                added_count += 1
                
        logger.info(f"批量添加帳號完成，成功添加 {added_count}/{len(accounts)} 個帳號")
        return added_count
    
    def update_account(self, username: str, **kwargs) -> bool:
        """更新帳號信息"""
        if not username:
            return False
            
        # 構建更新語句
        update_fields = []
        params = []
        
        for key, value in kwargs.items():
            if key in ["category", "notes", "is_active", "last_crawled_at"]:
                update_fields.append(f"{key} = ?")
                params.append(value)
        
        if not update_fields:
            logger.warning("沒有提供有效的更新字段")
            return False
            
        update_sql = f'''
        UPDATE crawler_accounts
        SET {", ".join(update_fields)}
        WHERE username = ?
        '''
        params.append(username)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(update_sql, params)
            conn.commit()
            
            if cursor.rowcount > 0:
                logger.info(f"成功更新帳號: {username}")
                return True
            else:
                logger.warning(f"帳號 {username} 不存在，無法更新")
                return False
        except Exception as e:
            logger.error(f"更新帳號 {username} 時出錯: {e}")
            return False
    
    def update_crawl_stats(self, username: str, success: bool) -> bool:
        """更新帳號的爬取統計數據"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # 先獲取當前統計數據
            cursor.execute('''
            SELECT crawl_count, success_rate
            FROM crawler_accounts
            WHERE username = ?
            ''', (username,))
            
            result = cursor.fetchone()
            if not result:
                logger.warning(f"帳號 {username} 不存在，無法更新統計")
                return False
                
            current_count, current_rate = result
            
            # 計算新的成功率
            new_count = current_count + 1
            if success:
                # 成功率 = (舊成功率 * 舊次數 + 1) / 新次數
                new_rate = (current_rate * current_count + 1) / new_count
            else:
                # 成功率 = (舊成功率 * 舊次數) / 新次數
                new_rate = (current_rate * current_count) / new_count if new_count > 0 else 0
            
            # 更新統計數據
            cursor.execute('''
            UPDATE crawler_accounts
            SET crawl_count = ?,
                success_rate = ?,
                last_crawled_at = ?
            WHERE username = ?
            ''', (new_count, new_rate, datetime.now().isoformat(), username))
            
            conn.commit()
            logger.info(f"更新帳號 {username} 統計: 次數 {new_count}, 成功率 {new_rate:.2%}")
            return True
            
        except Exception as e:
            logger.error(f"更新帳號 {username} 統計數據時出錯: {e}")
            return False
    
    def delete_account(self, username: str) -> bool:
        """刪除帳號"""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('DELETE FROM crawler_accounts WHERE username = ?', (username,))
            conn.commit()
            
            if cursor.rowcount > 0:
                logger.info(f"成功刪除帳號: {username}")
                return True
            else:
                logger.warning(f"帳號 {username} 不存在，無法刪除")
                return False
        except Exception as e:
            logger.error(f"刪除帳號 {username} 時出錯: {e}")
            return False
    
    def get_accounts(self, category: Optional[str] = None, 
                     active_only: bool = True, 
                     min_success_rate: float = 0.0,
                     limit: int = 1000) -> List[Dict]:
        """獲取爬蟲帳號列表，可按類別、活躍狀態和成功率篩選"""
        query = '''
        SELECT id, username, category, added_at, 
               last_crawled_at, success_rate, crawl_count,
               is_active, notes
        FROM crawler_accounts
        WHERE success_rate >= ?
        '''
        
        params = [min_success_rate]
        
        if active_only:
            query += " AND is_active = 1"
            
        if category:
            query += " AND category = ?"
            params.append(category)
            
        query += " ORDER BY success_rate DESC, last_crawled_at ASC LIMIT ?"
        params.append(limit)
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            accounts = []
            for row in cursor.fetchall():
                accounts.append({
                    "id": row[0],
                    "username": row[1],
                    "category": row[2],
                    "added_at": row[3],
                    "last_crawled_at": row[4],
                    "success_rate": row[5],
                    "crawl_count": row[6],
                    "is_active": bool(row[7]),
                    "notes": row[8]
                })
                
            return accounts
        except Exception as e:
            logger.error(f"獲取帳號列表時出錯: {e}")
            return []
    
    def get_account_usernames(self, category: Optional[str] = None, 
                             active_only: bool = True,
                             min_success_rate: float = 0.0,
                             limit: int = 1000) -> List[str]:
        """只獲取帳號名稱，不包含其他資訊"""
        accounts = self.get_accounts(
            category=category,
            active_only=active_only,
            min_success_rate=min_success_rate,
            limit=limit
        )
        return [account["username"] for account in accounts]
    
    def import_from_file(self, file_path: str) -> int:
        """從文件導入帳號列表"""
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return 0
            
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            accounts = []
            
            # 根據文件類型讀取
            if file_ext == ".txt":
                # 純文本文件，一行一個帳號
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        username = line.strip()
                        if username and not username.startswith("#"):
                            accounts.append({"username": username})
                            
            elif file_ext == ".csv":
                # CSV文件，可包含更多信息
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if "username" in row and row["username"]:
                            accounts.append(row)
                            
            elif file_ext == ".json":
                # JSON文件，可包含完整信息
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        accounts = data
                    
            # 導入帳號
            return self.add_accounts_batch(accounts)
            
        except Exception as e:
            logger.error(f"從文件 {file_path} 導入帳號時出錯: {e}")
            return 0
    
    def export_to_file(self, file_path: str, category: Optional[str] = None, 
                      active_only: bool = True, format: str = "txt") -> bool:
        """導出帳號到文件"""
        accounts = self.get_accounts(category=category, active_only=active_only)
        
        if not accounts:
            logger.warning("沒有帳號可導出")
            return False
            
        try:
            # 確保目標目錄存在
            os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
            
            # 根據格式導出
            if format.lower() == "txt":
                with open(file_path, 'w', encoding='utf-8') as f:
                    for account in accounts:
                        f.write(f"{account['username']}\n")
                        
            elif format.lower() == "csv":
                with open(file_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=["username", "category", "added_at", 
                                                          "success_rate", "crawl_count", "notes"])
                    writer.writeheader()
                    for account in accounts:
                        writer.writerow({
                            "username": account["username"],
                            "category": account["category"],
                            "added_at": account["added_at"],
                            "success_rate": account["success_rate"],
                            "crawl_count": account["crawl_count"],
                            "notes": account["notes"]
                        })
                        
            elif format.lower() == "json":
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(accounts, f, ensure_ascii=False, indent=2)
                    
            logger.info(f"成功導出 {len(accounts)} 個帳號到 {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"導出帳號到文件 {file_path} 時出錯: {e}")
            return False
    
    def close(self):
        """關閉資料庫連接"""
        if hasattr(self._local, 'conn'):
            try:
                self._local.conn.close()
                delattr(self._local, 'conn')
            except Exception as e:
                logger.error(f"關閉資料庫連接時出錯: {e}")
            
    def __del__(self):
        """析構函數"""
        try:
            self.close()
        except Exception:
            pass  # 忽略析構時的錯誤

# 實用函數
def get_accounts_for_crawling(category: Optional[str] = None, limit: int = 100) -> List[str]:
    """獲取用於爬蟲的帳號列表"""
    manager = CrawlerAccountManager()
    accounts = manager.get_account_usernames(
        category=category,
        active_only=True,
        min_success_rate=0.3,  # 只選擇成功率超過30%的帳號
        limit=limit
    )
    manager.close()
    return accounts

def load_accounts_from_file(file_path: str) -> List[str]:
    """從文件載入帳號列表 - 只讀取不新增到資料庫"""
    file_accounts = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                username = line.strip()
                if username and not username.startswith("#"):
                    file_accounts.append(username)
    except Exception as e:
        logger.error(f"讀取帳號文件時出錯: {e}")
        return []
    
    # 只返回文件中的帳號，不再自動導入到資料庫
    logger.info(f"從文件讀取到 {len(file_accounts)} 個帳號（未新增到資料庫）")
    return file_accounts
