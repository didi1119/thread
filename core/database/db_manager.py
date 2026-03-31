#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
資料庫管理器
負責管理與資料庫的交互，提供統一的資料存取介面
"""

import os
import sqlite3
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import json

# 配置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseManager:
    """資料庫管理器"""
    
    def __init__(self, db_path: str = "threads_viral_db.sqlite"):
        """
        初始化資料庫管理器
        
        Args:
            db_path: 資料庫文件路徑
        """
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
        # 檢查資料庫文件是否存在
        if not os.path.exists(db_path):
            logger.warning(f"資料庫文件不存在: {db_path}，將嘗試創建新資料庫")
        
        # 連接資料庫
        self.connect()
    
    def connect(self) -> bool:
        """
        連接到資料庫
        
        Returns:
            連接是否成功
        """
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # 使查詢結果可以通過列名訪問
            self.cursor = self.conn.cursor()
            logger.info(f"成功連接到資料庫: {self.db_path}")
            
            # 檢查資料庫結構
            self._check_and_create_tables()
            
            return True
        
        except Exception as e:
            logger.error(f"連接資料庫時出錯: {str(e)}", exc_info=True)
            self.conn = None
            self.cursor = None
            return False
    
    def _check_and_create_tables(self) -> None:
        """檢查並創建必要的資料表"""
        try:
            # 檢查posts表是否存在並更新結構
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='posts'")
            if not self.cursor.fetchone():
                logger.info("創建 posts 表")
                self.cursor.execute('''
                CREATE TABLE posts (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    text TEXT,
                    created_at TEXT,
                    like_count INTEGER DEFAULT 0,
                    media_urls TEXT,
                    hashtags TEXT,
                    crawled_at TEXT,
                    is_deleted INTEGER DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    reply_count INTEGER DEFAULT 0
                )
                ''')
            else:
                # 檢查並添加新欄位
                columns_to_add = [
                    ('crawled_at', 'TEXT'),
                    ('is_deleted', 'INTEGER DEFAULT 0'),
                    ('is_favorite', 'INTEGER DEFAULT 0'),
                    ('reply_count', 'INTEGER DEFAULT 0')
                ]
                
                for column_name, column_type in columns_to_add:
                    try:
                        self.cursor.execute(f"ALTER TABLE posts ADD COLUMN {column_name} {column_type}")
                        logger.info(f"正在向 posts 表添加 {column_name} 欄位")
                    except sqlite3.OperationalError as e:
                        if "duplicate column name" in str(e):
                            logger.debug(f"欄位 {column_name} 已存在")
                        else:
                            logger.error(f"添加欄位 {column_name} 時出錯: {e}")
            
            # 檢查viral_posts表是否存在
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='viral_posts'")
            if not self.cursor.fetchone():
                logger.info("創建 viral_posts 表")
                self.cursor.execute('''
                CREATE TABLE viral_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id TEXT NOT NULL,
                    filter_date TEXT NOT NULL,
                    original_engagement INTEGER NOT NULL,
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
                ''')
            
            # 檢查brand_viral_posts表是否存在
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='brand_viral_posts'")
            if not self.cursor.fetchone():
                logger.info("創建 brand_viral_posts 表")
                self.cursor.execute('''
                CREATE TABLE brand_viral_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    relevance_score INTEGER NOT NULL,
                    reason TEXT,
                    filter_date TEXT NOT NULL,
                    topics_hit TEXT,
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
                ''')
            
            # 🆕 NEW: 檢查polished_posts表是否存在
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='polished_posts'")
            if not self.cursor.fetchone():
                logger.info("創建 polished_posts 表")
                self.cursor.execute('''
                CREATE TABLE polished_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brand TEXT NOT NULL,
                    polished_text TEXT NOT NULL,
                    status TEXT DEFAULT 'draft',
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    generation_count INTEGER DEFAULT 1,
                    is_favorite INTEGER DEFAULT 0
                )
                ''')
            else:
                # 檢查並添加新欄位
                try:
                    self.cursor.execute("ALTER TABLE polished_posts ADD COLUMN is_favorite INTEGER DEFAULT 0")
                    logger.info("正在向 polished_posts 表添加 is_favorite 欄位")
                except sqlite3.OperationalError as e:
                    if "duplicate column name" in str(e):
                        logger.debug("欄位 is_favorite 已存在")
            
            # 🆕 NEW: 檢查deleted_posts_blacklist表是否存在
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='deleted_posts_blacklist'")
            if not self.cursor.fetchone():
                logger.info("創建 deleted_posts_blacklist 表")
                self.cursor.execute('''
                CREATE TABLE deleted_posts_blacklist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id TEXT NOT NULL,
                    username TEXT NOT NULL,
                    like_count INTEGER NOT NULL,
                    deleted_at TEXT NOT NULL,
                    deletion_reason TEXT NOT NULL,
                    content_summary TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                )
                ''')
            
            # 🆕 NEW: 檢查media_files表是否存在
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='media_files'")
            if not self.cursor.fetchone():
                logger.info("創建 media_files 表")
                self.cursor.execute('''
                CREATE TABLE media_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id TEXT NOT NULL,
                    original_url TEXT NOT NULL,
                    local_path TEXT,
                    file_type TEXT,
                    download_status TEXT DEFAULT 'pending',
                    download_attempts INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
                ''')
            
            self.conn.commit()
        
        except Exception as e:
            logger.error(f"檢查和創建資料表時出錯: {str(e)}", exc_info=True)
            raise
    
    def close(self) -> None:
        """關閉資料庫連接"""
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None
            logger.info("已關閉資料庫連接")
    
    def __del__(self) -> None:
        """析構函數，確保資料庫連接被關閉"""
        self.close()
    
    def get_connection(self) -> sqlite3.Connection:
        """
        獲取資料庫連接
        
        Returns:
            sqlite3.Connection: 資料庫連接對象
        """
        if not self.conn:
            self.connect()
        
        return self.conn
    
    def execute_query(self, query: str, params: list = None) -> List[Dict]:
        """
        🆕 NEW: 執行自定義查詢 - 與ThreadsDatabase接口兼容
        
        Args:
            query: SQL查詢語句
            params: 查詢參數列表
            
        Returns:
            查詢結果列表，每個元素是一個字典
        """
        if params is None:
            params = []
            
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return []
            
        try:
            self.cursor.execute(query, params)
            
            result = []
            column_names = [description[0] for description in self.cursor.description]
            
            for row in self.cursor.fetchall():
                row_dict = {}
                for i, name in enumerate(column_names):
                    row_dict[name] = row[i]
                result.append(row_dict)
                
            return result
            
        except Exception as e:
            logger.error(f"執行查詢時出錯: {str(e)}", exc_info=True)
            return []
    
    def add_post(self, post: Dict[str, Any]) -> bool:
        """
        添加單個帖子到資料庫
        
        Args:
            post: 帖子數據字典
        
        Returns:
            是否添加成功
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return False
        
        try:
            # 檢查帖子是否已存在
            self.cursor.execute("SELECT id FROM posts WHERE id = ?", (post['id'],))
            if self.cursor.fetchone():
                logger.debug(f"帖子已存在: {post['id']}")
                return True
            
            # 插入帖子數據
            self.cursor.execute('''
                INSERT INTO posts (id, username, text, created_at, like_count, media_urls, hashtags, crawled_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (
                post['id'],
                post['username'],
                post['text'],
                post.get('created_at'),
                post.get('likes', 0),
                ','.join(post.get('media_urls', [])),
                ','.join(post.get('hashtags', []))
            ))
            
            # 如果是爆文（讚數 > 1000），則添加到viral_posts表
            if post.get('likes', 0) > 1000:
                # 🆕 NEW: 檢查是否在已刪除文章黑名單中
                post_id = post['id']
                username = post.get('username', '')
                like_count = post.get('likes', 0)
                
                # 檢查黑名單
                self.cursor.execute('''
                    SELECT id FROM deleted_posts_blacklist 
                    WHERE (post_id = ? OR (username = ? AND like_count = ?))
                ''', (post_id, username, like_count))
                
                blacklist_entry = self.cursor.fetchone()
                if blacklist_entry:
                    logger.info(f"🚫 文章 {post_id} 在黑名單中，跳過添加到爆文庫 (用戶: {username}, 讚數: {like_count})")
                    # 仍然保存到posts表，但不添加到viral_posts表
                else:
                    # 不在黑名單中，正常添加到viral_posts表
                    self.cursor.execute('''
                        INSERT INTO viral_posts (post_id, filter_date, original_engagement)
                        VALUES (?, datetime('now'), ?)
                    ''', (post['id'], post.get('likes', 0)))
                    logger.debug(f"添加爆文: {post['id']}")
            
            self.conn.commit()
            return True
        
        except Exception as e:
            logger.error(f"添加帖子時出錯: {str(e)}", exc_info=True)
            return False
    
    def add_posts(self, posts: List[Dict[str, Any]]) -> int:
        """
        批量添加帖子到資料庫
        
        Args:
            posts: 帖子數據列表
        
        Returns:
            成功添加的帖子數量
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return 0
        
        success_count = 0
        try:
            for post in posts:
                if self.add_post(post):
                    success_count += 1
            
            logger.info(f"成功添加 {success_count}/{len(posts)} 篇帖子")
            return success_count
        
        except Exception as e:
            logger.error(f"批量添加帖子時出錯: {str(e)}", exc_info=True)
            self.conn.rollback()
            return success_count
    
    def get_posts(self, username: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        獲取帖子列表
        
        Args:
            username: 指定用戶名（可選）
            limit: 返回數量限制
            offset: 偏移量
        
        Returns:
            帖子列表
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return []
        
        try:
            query = "SELECT * FROM posts"
            params = []
            
            if username:
                query += " WHERE username = ?"
                params.append(username)
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            self.cursor.execute(query, params)
            
            # 轉換查詢結果為字典列表
            posts = []
            for row in self.cursor.fetchall():
                post = dict(row)
                
                # 處理列表類型的字段
                if post.get('media_urls'):
                    post['media_urls'] = post['media_urls'].split(',')
                else:
                    post['media_urls'] = []
                
                if post.get('hashtags'):
                    post['hashtags'] = post['hashtags'].split(',')
                else:
                    post['hashtags'] = []
                
                posts.append(post)
            
            return posts
        
        except Exception as e:
            logger.error(f"獲取帖子列表時出錯: {str(e)}", exc_info=True)
            return []
    
    def get_viral_posts(self, min_likes: int = 1000, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        獲取爆文列表
        
        Args:
            min_likes: 最低讚數
            limit: 返回數量限制
            offset: 偏移量
        
        Returns:
            爆文列表
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return []
        
        try:
            self.cursor.execute('''
                SELECT p.*, v.filter_date, v.original_engagement
                FROM viral_posts v
                JOIN posts p ON v.post_id = p.id
                WHERE p.like_count >= ?
                ORDER BY p.like_count DESC
                LIMIT ? OFFSET ?
            ''', (min_likes, limit, offset))
            
            # 轉換查詢結果為字典列表
            posts = []
            for row in self.cursor.fetchall():
                post = dict(row)
                
                # 處理列表類型的字段
                if post.get('media_urls'):
                    post['media_urls'] = post['media_urls'].split(',')
                else:
                    post['media_urls'] = []
                
                if post.get('hashtags'):
                    post['hashtags'] = post['hashtags'].split(',')
                else:
                    post['hashtags'] = []
                
                posts.append(post)
            
            return posts
        
        except Exception as e:
            logger.error(f"獲取爆文列表時出錯: {str(e)}", exc_info=True)
            return []
    
    def add_brand_viral_analysis(self, post_id: str, brand: str, relevance_score: int, reason: Optional[str] = None, topics_hit: Optional[List[str]] = None) -> bool:
        """
        添加品牌爆文分析結果
        
        Args:
            post_id: 帖子ID
            brand: 品牌名稱
            relevance_score: 契合度分數（0-100）
            reason: 分析理由（可選）
            topics_hit: 命中的主題列表（可選）
        
        Returns:
            是否添加成功
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return False
        
        try:
            # 將 topics_hit 列表轉換為 JSON 字串
            topics_hit_json = json.dumps(topics_hit, ensure_ascii=False) if topics_hit else None
            
            # 檢查該品牌是否已分析過此帖子
            self.cursor.execute('''
                SELECT id FROM brand_viral_posts
                WHERE post_id = ? AND brand = ?
            ''', (post_id, brand))
            
            if self.cursor.fetchone():
                # 更新現有分析
                self.cursor.execute('''
                    UPDATE brand_viral_posts
                    SET relevance_score = ?, reason = ?, topics_hit = ?, filter_date = datetime('now')
                    WHERE post_id = ? AND brand = ?
                ''', (relevance_score, reason, topics_hit_json, post_id, brand))
                logger.debug(f"更新品牌爆文分析: {post_id} 對品牌 {brand} 的契合度為 {relevance_score}")
            else:
                # 添加新分析
                self.cursor.execute('''
                    INSERT INTO brand_viral_posts (post_id, brand, relevance_score, reason, filter_date, topics_hit)
                    VALUES (?, ?, ?, ?, datetime('now'), ?)
                ''', (post_id, brand, relevance_score, reason, topics_hit_json))
                logger.debug(f"添加品牌爆文分析: {post_id} 對品牌 {brand} 的契合度為 {relevance_score}")
            
            self.conn.commit()
            return True
        
        except Exception as e:
            logger.error(f"添加品牌爆文分析時出錯: {str(e)}", exc_info=True)
            return False
    
    def get_brand_matching_posts(self, brand: str, min_score: int = 70, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        獲取符合品牌調性的爆文列表
        
        Args:
            brand: 品牌名稱
            min_score: 最低契合度分數
            limit: 返回數量限制
            offset: 偏移量
        
        Returns:
            符合調性的爆文列表
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return []
        
        try:
            self.cursor.execute('''
                SELECT p.*, b.relevance_score, b.reason, b.filter_date, b.topics_hit
                FROM brand_viral_posts b
                JOIN posts p ON b.post_id = p.id
                WHERE b.brand = ? AND b.relevance_score >= ?
                ORDER BY b.relevance_score DESC, p.like_count DESC
                LIMIT ? OFFSET ?
            ''', (brand, min_score, limit, offset))
            
            # 轉換查詢結果為字典列表
            posts = []
            for row in self.cursor.fetchall():
                post = dict(row)
                
                # 處理列表類型的字段
                if post.get('media_urls'):
                    post['media_urls'] = post['media_urls'].split(',')
                else:
                    post['media_urls'] = []
                
                if post.get('hashtags'):
                    post['hashtags'] = post['hashtags'].split(',')
                else:
                    post['hashtags'] = []
                
                # 處理 topics_hit 欄位
                if post.get('topics_hit'):
                    try:
                        post['topics_hit'] = json.loads(post['topics_hit'])
                    except (json.JSONDecodeError, TypeError):
                        post['topics_hit'] = []
                else:
                    post['topics_hit'] = []
                
                posts.append(post)
            
            return posts
        
        except Exception as e:
            logger.error(f"獲取符合品牌調性的爆文列表時出錯: {str(e)}", exc_info=True)
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        獲取資料庫統計信息
        
        Returns:
            統計信息字典
        """
        if not self.conn or not self.cursor:
            logger.error("未連接到資料庫")
            return {}
        
        try:
            stats = {}
            
            # 總帖子數
            self.cursor.execute("SELECT COUNT(*) FROM posts")
            stats['total_posts'] = self.cursor.fetchone()[0]
            
            # 爆文數
            self.cursor.execute("SELECT COUNT(*) FROM viral_posts")
            stats['viral_posts'] = self.cursor.fetchone()[0]
            
            # 品牌分析數
            self.cursor.execute("SELECT COUNT(*) FROM brand_viral_posts")
            stats['brand_analyses'] = self.cursor.fetchone()[0]
            
            # 各品牌的符合調性爆文數
            self.cursor.execute('''
                SELECT brand, COUNT(*) as count
                FROM brand_viral_posts
                WHERE relevance_score >= 70
                GROUP BY brand
            ''')
            
            stats['brand_matching_posts'] = {}
            for row in self.cursor.fetchall():
                stats['brand_matching_posts'][row[0]] = row[1]
            
            return stats
        
        except Exception as e:
            logger.error(f"獲取資料庫統計信息時出錯: {str(e)}", exc_info=True)
            return {}
    
    def get_recent_posts(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        獲取最近爬取的帖子
        
        Args:
            limit: 返回數量限制
        
        Returns:
            最近爬取的帖子列表
        """
        try:
            # 為了解決SQLite的多執行緒問題，創建新的連接
            import sqlite3
            import threading
            
            logger.debug(f"get_recent_posts被執行緒 {threading.current_thread().ident} 調用")
            
            # 使用上下文管理器確保連接正確關閉
            with sqlite3.connect(self.db_path) as temp_conn:
                # 啟用外鍵約束
                temp_conn.execute("PRAGMA foreign_keys = ON")
                
                # 讓字典可以訪問查詢結果
                temp_conn.row_factory = sqlite3.Row
                
                temp_cursor = temp_conn.cursor()
                
                # 按爬取時間排序，最新的排在前面
                temp_cursor.execute('''
                    SELECT * FROM posts
                    ORDER BY crawled_at DESC
                    LIMIT ?
                ''', (limit,))
                
                # 轉換查詢結果為字典列表
                posts = []
                for row in temp_cursor.fetchall():
                    post = dict(row)
                    
                    # 處理列表類型的字段
                    if post.get('media_urls'):
                        post['media_urls'] = post['media_urls'].split(',')
                    else:
                        post['media_urls'] = []
                    
                    if post.get('hashtags'):
                        post['hashtags'] = post['hashtags'].split(',')
                    else:
                        post['hashtags'] = []
                    
                    # 將like_count轉換為likes以保持一致性
                    post['likes'] = post.get('like_count', 0)
                    
                    posts.append(post)
                
                return posts
        
        except Exception as e:
            logger.error(f"獲取最近爬取的帖子時出錯: {str(e)}", exc_info=True)
            return []


# 單元測試代碼
if __name__ == "__main__":
    # 測試資料庫管理器功能
    db_path = "test_threads_db.sqlite"
    
    # 如果測試資料庫已存在，則刪除
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # 創建資料庫管理器
    db_manager = DatabaseManager(db_path)
    
    # 添加測試帖子
    test_posts = [
        {
            'id': 'test_1',
            'username': 'test_user1',
            'text': '這是一個測試帖子',
            'created_at': '2023-05-01 12:00:00',
            'likes': 1500,
            'media_urls': ['image1.jpg', 'image2.jpg'],
            'hashtags': ['#test', '#threads']
        },
        {
            'id': 'test_2',
            'username': 'test_user2',
            'text': '這是另一個測試帖子',
            'created_at': '2023-05-02 12:00:00',
            'likes': 800,
            'media_urls': [],
            'hashtags': ['#test']
        },
        {
            'id': 'test_3',
            'username': 'test_user1',
            'text': '這是第三個測試帖子',
            'created_at': '2023-05-03 12:00:00',
            'likes': 2000,
            'media_urls': ['image3.jpg'],
            'hashtags': ['#test', '#viral']
        }
    ]
    
    db_manager.add_posts(test_posts)
    
    # 添加品牌爆文分析
    db_manager.add_brand_viral_analysis('test_1', 'test_brand', 85, '契合度高，主題相關')
    db_manager.add_brand_viral_analysis('test_3', 'test_brand', 65, '契合度中等，風格不完全匹配')
    
    # 獲取統計信息
    stats = db_manager.get_statistics()
    print(f"資料庫統計信息: {stats}")
    
    # 獲取爆文列表
    viral_posts = db_manager.get_viral_posts()
    print(f"爆文數量: {len(viral_posts)}")
    for post in viral_posts:
        print(f"爆文 ID: {post['id']}, 讚數: {post['like_count']}")
    
    # 獲取符合品牌調性的爆文
    matching_posts = db_manager.get_brand_matching_posts('test_brand')
    print(f"符合調性的爆文數量: {len(matching_posts)}")
    for post in matching_posts:
        print(f"符合調性爆文 ID: {post['id']}, 契合度: {post['relevance_score']}")
    
    # 關閉資料庫連接
    db_manager.close()
    
    # 清理測試文件
    if os.path.exists(db_path):
        os.remove(db_path)

# 全局資料庫管理器實例
_db_manager_instance = None

def get_db_manager(db_path: str = "threads_viral_db.sqlite") -> DatabaseManager:
    """
    獲取資料庫管理器單例
    
    Args:
        db_path: 資料庫文件路徑
    
    Returns:
        資料庫管理器實例
    """
    global _db_manager_instance
    if _db_manager_instance is None:
        _db_manager_instance = DatabaseManager(db_path)
    return _db_manager_instance 