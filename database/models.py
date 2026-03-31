#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 資料庫模型和操作
提供資料庫連接和CRUD操作
"""

import os
import json
import sqlite3
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
import time
import random

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("threads_database")

class ThreadsDatabase:
    def __init__(self, db_path: str = "threads_viral_db.sqlite"):
        """初始化資料庫連接"""
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.create_tables()
        
    def create_tables(self):
        """創建必要的資料表，僅當表不存在時創建"""
        cursor = self.conn.cursor()
        
        # 創建原始帖子表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id TEXT PRIMARY KEY,
            username TEXT,
            text TEXT,
            created_at TEXT,
            published_on INTEGER,
            like_count INTEGER,
            reply_count INTEGER,
            repost_count INTEGER,
            share_count INTEGER,
            media_urls TEXT,
            added_time TEXT,
            hashtags TEXT,
            is_deleted INTEGER DEFAULT 0,
            is_favorite INTEGER DEFAULT 0
        )
        ''')
        
        # 創建爆款帖子表（破千讚）
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS viral_posts (
            id TEXT PRIMARY KEY,
            post_id TEXT,
            filter_date TEXT,
            original_engagement INTEGER,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # 創建篩選後帖子表（適合品牌的破千讚文）
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS brand_viral_posts (
            id TEXT PRIMARY KEY,
            post_id TEXT,
            filter_date TEXT,
            brand TEXT,
            relevance_score INTEGER,
            short_reason TEXT,
            topics_hit TEXT,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # 創建最終修改帖子表（適合發的文）
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS polished_posts (
            id TEXT PRIMARY KEY,
            post_id TEXT,
            original_text TEXT,
            polished_text TEXT,
            brand TEXT,
            created_at TEXT,
            status TEXT DEFAULT 'draft',
            scheduled_at TEXT,
            published INTEGER DEFAULT 0,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # 創建標籤表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT,
            tag TEXT,
            created_at TEXT,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # 創建內容庫表（用於儲存已保存的內容）
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS content_library (
            id TEXT PRIMARY KEY,
            text TEXT,
            category TEXT,
            created_at TEXT,
            status TEXT DEFAULT 'draft',
            quality_score INTEGER DEFAULT 0,
            source_post_id TEXT,
            brand_id TEXT
        )
        ''')
        
        # 🆕 NEW: 創建已刪除文章黑名單表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS deleted_posts_blacklist (
            post_id TEXT PRIMARY KEY,        -- 被刪除的文章ID
            username TEXT,                   -- 原作者用戶名
            like_count INTEGER,              -- 原讚數
            deleted_at TEXT,                 -- 刪除時間
            reason TEXT,                     -- 刪除原因（可選）
            original_text TEXT               -- 原文內容摘要（前100字）
        )
        ''')
        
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
        
        # 🆕 NEW: 創建媒體文件表 (MediaManager支援)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS media_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT NOT NULL,
            original_url TEXT NOT NULL,
            local_path TEXT,
            file_type TEXT,
            file_size INTEGER,
            mime_type TEXT,
            download_status TEXT DEFAULT 'pending',
            download_time TEXT,
            file_hash TEXT,
            thumbnail_path TEXT,
            metadata TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # 檢查 brand_viral_posts 表是否有 short_reason 欄位，如果沒有則添加
        cursor.execute("PRAGMA table_info(brand_viral_posts)")
        columns = cursor.fetchall()
        column_names = [column[1] for column in columns]
        
        if "short_reason" not in column_names:
            logger.info("正在向 brand_viral_posts 表添加 short_reason 欄位")
            cursor.execute('''
            ALTER TABLE brand_viral_posts ADD COLUMN short_reason TEXT
            ''')
        
        # 檢查 brand_viral_posts 表是否有 topics_hit 欄位，如果沒有則添加
        if "topics_hit" not in column_names:
            logger.info("正在向 brand_viral_posts 表添加 topics_hit 欄位")
            cursor.execute('''
            ALTER TABLE brand_viral_posts ADD COLUMN topics_hit TEXT
            ''')
        
        # 🔧 FIX: 檢查 posts 表是否有完整的欄位結構
        cursor.execute("PRAGMA table_info(posts)")
        posts_columns = cursor.fetchall()
        posts_column_names = [column[1] for column in posts_columns]
        
        # 需要的欄位列表
        required_posts_columns = [
            ('published_on', 'INTEGER'),
            ('reply_count', 'INTEGER'),
            ('repost_count', 'INTEGER'),
            ('share_count', 'INTEGER'),
            ('added_time', 'TEXT'),
            ('is_deleted', 'INTEGER DEFAULT 0'),
            ('is_favorite', 'INTEGER DEFAULT 0')
        ]
        
        # 添加缺少的欄位
        for col_name, col_type in required_posts_columns:
            if col_name not in posts_column_names:
                logger.info(f"正在向 posts 表添加 {col_name} 欄位")
                cursor.execute(f'''
                ALTER TABLE posts ADD COLUMN {col_name} {col_type}
                ''')
        
        self.conn.commit()
    
    def add_post(self, post: Dict) -> Dict:
        """添加一個帖子到資料庫 - 完全按照原版表結構，增加智能媒體下載觸發"""
        cursor = self.conn.cursor()
        post_id = post.get("id", "")
        
        # 檢查貼文是否已存在
        cursor.execute("SELECT id, like_count FROM posts WHERE id = ?", (post_id,))
        existing_post = cursor.fetchone()
        
        # 🆕 NEW: 檢查是否已有完整的媒體文件，避免重複下載
        has_complete_media = False
        media_urls_list = post.get("media_urls", [])
        
        if existing_post and media_urls_list:
            # 檢查媒體庫中是否已有完整且成功下載的媒體
            existing_media = self.get_media_files(post_id=post_id, download_status='completed')
            actually_exist_count = 0
            
            # 🔧 IMPROVE: 嚴格檢查 - 必須download_status='completed' 且檔案實際存在
            for media in existing_media:
                local_path = media.get('local_path', '')
                download_status = media.get('download_status', '')
                
                # 🆕 NEW: 三重檢查 - 狀態、路徑、實際檔案
                if (download_status == 'completed' and 
                    local_path and 
                    os.path.exists(local_path)):
                    actually_exist_count += 1
            
            # 🔧 IMPROVE: 只有當實際成功下載的媒體數量 >= 預期媒體數量時，才標記為完整
            if actually_exist_count >= len(media_urls_list):
                has_complete_media = True
                print(f"🛡️ 貼文 {post_id} 已有完整媒體 ({actually_exist_count}/{len(media_urls_list)})，採用保護性更新")
            else:
                # 🆕 NEW: 處理邊緣狀況 - 媒體記錄存在但不完整
                all_media_records = self.get_media_files(post_id=post_id)  # 獲取所有媒體記錄
                incomplete_records = len(all_media_records) - actually_exist_count
                
                if incomplete_records > 0:
                    print(f"⚠️ 貼文 {post_id} 有 {incomplete_records} 個不完整媒體記錄，將進行完整更新並重新下載")
                else:
                    print(f"📥 貼文 {post_id} 媒體不完整 ({actually_exist_count}/{len(media_urls_list)})，將進行完整更新")
        
        # 🔧 IMPROVE: 根據媒體完整性決定更新策略
        if has_complete_media:
            # 🛡️ 保護性更新：只更新數值型欄位，保留現有的媒體網址
            cursor.execute('''
            UPDATE posts SET 
                like_count = ?, reply_count = ?, repost_count = ?, share_count = ?,
                added_time = ?, is_deleted = ?, is_favorite = ?
            WHERE id = ?
            ''', (
                post.get("like_count", 0),
                post.get("reply_count", 0),
                post.get("repost_count", 0),
                post.get("share_count", 0),
                datetime.now().isoformat(),
                post.get("is_deleted", 0),
                post.get("is_favorite", 0),
                post_id
            ))
            print(f"🛡️ 保護性更新貼文 {post_id}：更新數值，保留媒體網址")
        else:
            # 🔄 完整更新：正常的INSERT OR REPLACE
            media_urls = ""
            if "media_urls" in post and post["media_urls"]:
                if isinstance(post["media_urls"], list):
                    media_urls = json.dumps(post["media_urls"])
                else:
                    media_urls = json.dumps(post["media_urls"])
            
            cursor.execute('''
            INSERT OR REPLACE INTO posts (
                id, username, text, created_at, published_on, 
                like_count, reply_count, repost_count, share_count,
                media_urls, added_time, hashtags, is_deleted, is_favorite
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                post.get("id", ""),
                post.get("username", ""),
                post.get("text", ""),
                post.get("created_at", ""),
                post.get("published_on", 0),
                post.get("like_count", 0),
                post.get("reply_count", 0),
                post.get("repost_count", 0),
                post.get("share_count", 0),
                media_urls,
                datetime.now().isoformat(),
                json.dumps(post.get("hashtags", [])),
                post.get("is_deleted", 0),
                post.get("is_favorite", 0)
            ))
            print(f"🔄 完整更新貼文 {post_id}：更新所有欄位包含媒體網址")
        
        # 檢查狀態變化
        status_changed = False
        became_viral = False
        is_viral_now = post.get("like_count", 0) >= 1000
        
        if existing_post:
            old_like_count = existing_post[1]
            old_is_viral = old_like_count >= 1000
            
            if is_viral_now and not old_is_viral:
                became_viral = True
                status_changed = True
                print(f"🎯 貼文 {post_id} 首次成為爆文！讚數：{old_like_count} -> {post.get('like_count', 0)}")
        else:
            # 新貼文，如果已經是爆文則標記為首次成為爆文
            if is_viral_now:
                became_viral = True
                status_changed = True
                print(f"🆕 新貼文 {post_id} 已是爆文！讚數：{post.get('like_count', 0)}")

        # 如果是爆款貼文（破千讚），添加到爆款表
        if is_viral_now:
            cursor.execute('''
            INSERT OR IGNORE INTO viral_posts (
                id, post_id, filter_date, original_engagement
            ) VALUES (?, ?, ?, ?)
            ''', (
                f"viral_{post.get('id', '')}",
                post.get("id", ""),
                datetime.now().isoformat(),
                post.get("like_count", 0)
            ))

        # 🆕 NEW: 智能媒體下載觸發邏輯（修正版）
        needs_media_download = False
        download_reason = ""
        
        if media_urls_list and is_viral_now:
            if has_complete_media:
                # 已有完整媒體，不需要下載
                needs_media_download = False
                print(f"✅ 爆文 {post_id} 媒體已完整，跳過下載")
            elif became_viral:
                # 首次成為爆文，一定要下載媒體
                needs_media_download = True
                download_reason = "status_change"
                print(f"🎯 標記下載：首次成為爆文")
            else:
                # 已經是爆文，但媒體不完整，需要下載
                existing_media = self.get_media_files(post_id=post_id, download_status='completed')
                completed_count = len(existing_media)
                
                # 檢查檔案是否真的存在
                actually_exist_count = 0
                for media in existing_media:
                    local_path = media.get('local_path', '')
                    if local_path and os.path.exists(local_path):
                        actually_exist_count += 1
                
                if actually_exist_count < len(media_urls_list):
                    needs_media_download = True
                    download_reason = "incomplete"
                    print(f"🎯 標記下載：媒體不完整 ({actually_exist_count}/{len(media_urls_list)})")
                else:
                    print(f"✅ 爆文 {post_id} 媒體已完整 ({actually_exist_count}/{len(media_urls_list)})，跳過")
        
        self.conn.commit()
        
        # 🆕 NEW: 返回詳細狀態信息
        return {
            "success": True,
            "status_changed": status_changed,
            "became_viral": became_viral,
            "needs_media_download": needs_media_download,
            "download_reason": download_reason,
            "media_count": len(media_urls_list),
            "post_id": post_id,
            "protected_update": has_complete_media  # 🆕 NEW: 標記是否為保護性更新
        }
    
    def add_batch_posts(self, posts: List[Dict]) -> int:
        """批量添加帖子到資料庫，返回成功添加的數量 - 增強版，支援智能媒體下載觸發"""
        if not posts:
            return 0
            
        saved_count = 0
        posts_need_media_download = []  # 🆕 NEW: 收集需要下載媒體的帖子
        
        for post in posts:
            result = self.add_post(post)
            
            if isinstance(result, dict) and result.get('success'):
                saved_count += 1
                
                # 🆕 NEW: 收集需要媒體下載的帖子
                if result.get('needs_media_download'):
                    posts_need_media_download.append({
                        'post': post,
                        'reason': result.get('download_reason'),
                        'became_viral': result.get('became_viral'),
                        'media_count': result.get('media_count', 0),
                        'post_id': result.get('post_id')
                    })
            elif result:  # 向後兼容舊的布爾返回值
                saved_count += 1
        
        # 🆕 NEW: 如果有帖子需要下載媒體，記錄到實例變量供外部調用
        if posts_need_media_download:
            self._pending_media_downloads = posts_need_media_download
            print(f"📥 批量處理完成：{len(posts_need_media_download)} 個帖子需要下載媒體")
            for item in posts_need_media_download:
                post_id = item['post_id']
                reason = item['reason']
                media_count = item['media_count']
                print(f"   - {post_id}: {reason} ({media_count} 個媒體)")
        else:
            self._pending_media_downloads = []
                
        return saved_count
    
    def get_pending_media_downloads(self) -> List[Dict]:
        """獲取待下載媒體的帖子列表"""
        return getattr(self, '_pending_media_downloads', [])
    
    def clear_pending_media_downloads(self):
        """清除待下載媒體的帖子列表"""
        self._pending_media_downloads = []
    
    def add_filtered_post(self, post: Dict, brand: str, relevance_score: int, short_reason: str = "", topics_hit: List[str] = None) -> bool:
        """添加一個篩選後的帖子"""
        cursor = self.conn.cursor()
        
        # 將 topics_hit 列表轉換為 JSON 字串
        topics_hit_json = json.dumps(topics_hit, ensure_ascii=False) if topics_hit else None
        
        cursor.execute('''
        INSERT OR REPLACE INTO brand_viral_posts (
            id, post_id, filter_date, brand, relevance_score, short_reason, topics_hit
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            f"filter_{brand}_{post.get('id', '')}",
            post.get("id", ""),
            datetime.now().isoformat(),
            brand,
            relevance_score,
            short_reason,
            topics_hit_json
        ))
        
        self.conn.commit()
        return True
    
    def save_brand_analysis(self, post_id: str, brand: str, relevance_score: int, short_reason: str = "", full_analysis: str = "", topics_hit: List[str] = None) -> bool:
        """保存品牌調性分析結果，作為add_filtered_post的簡易封裝
        
        Args:
            post_id: 帖子ID
            brand: 品牌ID
            relevance_score: 契合度分數（0-100）
            short_reason: 簡短分析理由
            full_analysis: 完整分析內容（可選，目前未使用）
            topics_hit: 命中的主題列表，以 JSON 字串格式儲存
            
        Returns:
            bool: 是否成功保存
        """
        # 先獲取完整的帖子信息
        post = self.get_post_by_id(post_id)
        if not post:
            logging.error(f"保存品牌分析結果失敗：找不到ID為 {post_id} 的帖子")
            return False
            
        # 調用已有的添加篩選帖子方法
        return self.add_filtered_post(post, brand, relevance_score, short_reason, topics_hit)
    
    def add_polished_post(self, post: Dict, polished_text: str, brand: str) -> bool:
        """添加一個最終修改的帖子"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
        INSERT OR REPLACE INTO polished_posts (
            id, post_id, original_text, polished_text, brand, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            f"polish_{post.get('id', '')}",
            post.get("id", ""),
            post.get("text", ""),
            polished_text,
            brand,
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
        return True
    
    def add_tag_to_post(self, post_id: str, tag: str) -> bool:
        """為帖子添加標籤"""
        cursor = self.conn.cursor()
        
        # 添加標籤
        cursor.execute('''
        INSERT INTO tags (post_id, tag, created_at)
        VALUES (?, ?, ?)
        ''', (
            post_id,
            tag,
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
        return True
    
    def get_post_tags(self, post_id: str) -> List[str]:
        """獲取帖子的所有標籤"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT tag FROM tags WHERE post_id = ?', (post_id,))
        return [row[0] for row in cursor.fetchall()]
    
    def get_posts(self, limit: int = 100) -> List[Dict]:
        """獲取近期帖子列表 - 完全按照原版表結構"""
        cursor = self.conn.cursor()
        cursor.execute('''
        SELECT id, username, text, created_at, published_on, 
               like_count, reply_count, repost_count, share_count, 
               media_urls, added_time, hashtags
        FROM posts
        ORDER BY added_time DESC
        LIMIT ?
        ''', (limit,))
        
        posts = []
        for row in cursor.fetchall():
            media_urls = json.loads(row[9]) if row[9] else []
            hashtags = json.loads(row[11]) if row[11] else []
            
            posts.append({
                "id": row[0],
                "username": row[1],
                "text": row[2],
                "created_at": row[3],
                "published_on": row[4],
                "like_count": row[5],
                "reply_count": row[6],
                "repost_count": row[7],
                "share_count": row[8],
                "media_urls": media_urls,
                "added_time": row[10],
                "hashtags": hashtags
            })
        
        return posts
    
    def get_viral_posts(self, min_likes: int = 1000, limit: int = None) -> List[Dict]:
        """獲取爆款帖子列表，可指定最低讚數門檻 - 完全按照原版表結構"""
        cursor = self.conn.cursor()
        
        # 構建SQL查詢，根據是否有limit決定是否添加LIMIT子句
        if limit is not None and limit > 0:
            sql = '''
            SELECT p.id, p.username, p.text, p.created_at, p.published_on,
                   p.like_count, p.reply_count, p.repost_count, p.share_count,
                   p.media_urls, p.added_time, v.filter_date, v.original_engagement, p.hashtags
            FROM posts p
            JOIN viral_posts v ON p.id = v.post_id
            WHERE p.like_count >= ?
            ORDER BY v.original_engagement DESC
            LIMIT ?
            '''
            cursor.execute(sql, (min_likes, limit))
        else:
            # 不限制結果數量
            sql = '''
            SELECT p.id, p.username, p.text, p.created_at, p.published_on,
                   p.like_count, p.reply_count, p.repost_count, p.share_count,
                   p.media_urls, p.added_time, v.filter_date, v.original_engagement, p.hashtags
            FROM posts p
            JOIN viral_posts v ON p.id = v.post_id
            WHERE p.like_count >= ?
            ORDER BY v.original_engagement DESC
            '''
            cursor.execute(sql, (min_likes,))
        
        viral_posts = []
        for row in cursor.fetchall():
            media_urls = json.loads(row[9]) if row[9] else []
            hashtags = json.loads(row[13]) if row[13] else []
            
            viral_posts.append({
                "id": row[0],
                "username": row[1],
                "text": row[2],
                "created_at": row[3],
                "published_on": row[4],
                "like_count": row[5],
                "reply_count": row[6],
                "repost_count": row[7],
                "share_count": row[8],
                "media_urls": media_urls,
                "added_time": row[10],
                "filter_date": row[11],
                "original_engagement": row[12],
                "hashtags": hashtags
            })
        
        return viral_posts
    
    def get_unfiltered_viral_posts(self, brand_id: str, min_likes: int = 1000, limit: int = None) -> List[Dict]:
        """獲取尚未被指定品牌篩選過的爆文列表，或篩選過但分析出錯的文章
        
        Args:
            brand_id: 品牌ID
            min_likes: 最低讚數門檻
            limit: 返回的最大數量，None表示無限制
            
        Returns:
            List[Dict]: 未被篩選過的爆文列表以及篩選失敗的爆文
            
        Notes:
            此方法會同時返回兩類文章：
            1. 從未被指定品牌篩選過的爆文
            2. 之前被篩選但分析失敗的爆文（short_reason包含「出錯」、「失敗」、「error」等字樣）
            這樣可以確保分析失敗的文章有機會被重新分析
        """
        cursor = self.conn.cursor()
        
        # 不再限制查詢結果數量，以確保所有爆文都可以被分析
        limit_clause = f"LIMIT {limit}" if limit is not None and limit > 0 else ""
        
        # 查詢所有爆文，排除已經被指定品牌成功篩選過的
        # 這裡的子查詢篩選出那些已經分析過且沒有出錯的文章
        cursor.execute(f'''
        SELECT p.id, p.username, p.text, p.created_at, p.published_on,
               p.like_count, p.reply_count, p.repost_count, p.share_count,
               p.media_urls, p.added_time, v.filter_date, v.original_engagement, p.hashtags
        FROM posts p
        JOIN viral_posts v ON p.id = v.post_id
        WHERE p.like_count >= ?
        AND p.id NOT IN (
            SELECT post_id FROM brand_viral_posts 
            WHERE brand = ? 
            AND short_reason NOT LIKE '%出錯%' 
            AND short_reason NOT LIKE '%失敗%'
            AND short_reason NOT LIKE '%error%'
            AND short_reason NOT LIKE '%Error%'
        )
        ORDER BY v.original_engagement DESC
        {limit_clause}
        ''', (min_likes, brand_id))
        
        viral_posts = []
        for row in cursor.fetchall():
            media_urls = json.loads(row[9]) if row[9] else []
            hashtags = json.loads(row[13]) if row[13] else []
            
            viral_posts.append({
                "id": row[0],
                "username": row[1],
                "text": row[2],
                "created_at": row[3],
                "published_on": row[4],
                "like_count": row[5],
                "reply_count": row[6],
                "repost_count": row[7],
                "share_count": row[8],
                "media_urls": media_urls,
                "added_time": row[10],
                "filter_date": row[11],
                "original_engagement": row[12],
                "hashtags": hashtags
            })
        
        return viral_posts
    
    def get_filtered_posts(self, brand: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """獲取篩選後的帖子列表，如果指定品牌則只返回該品牌的帖子"""
        cursor = self.conn.cursor()
        
        if brand:
            cursor.execute('''
            SELECT p.id, p.username, p.text, p.created_at, p.published_on,
                   p.like_count, p.reply_count, p.repost_count, p.share_count,
                   p.media_urls, p.added_time, b.filter_date, b.relevance_score,
                   b.short_reason, p.hashtags, b.topics_hit
            FROM posts p
            JOIN brand_viral_posts b ON p.id = b.post_id
            WHERE b.brand = ?
            ORDER BY b.relevance_score DESC
            LIMIT ?
            ''', (brand, limit))
        else:
            cursor.execute('''
            SELECT p.id, p.username, p.text, p.created_at, p.published_on,
                   p.like_count, p.reply_count, p.repost_count, p.share_count,
                   p.media_urls, p.added_time, b.filter_date, b.relevance_score,
                   b.short_reason, b.brand, p.hashtags, b.topics_hit
            FROM posts p
            JOIN brand_viral_posts b ON p.id = b.post_id
            ORDER BY b.filter_date DESC
            LIMIT ?
            ''', (limit,))
        
        filtered_posts = []
        for row in cursor.fetchall():
            media_urls = json.loads(row[9]) if row[9] else []
            hashtags = json.loads(row[14] if brand else row[15]) if row[14 if brand else 15] else []
            
            # 處理 topics_hit 欄位
            topics_hit_index = 15 if brand else 16
            topics_hit = []
            if row[topics_hit_index]:
                try:
                    topics_hit = json.loads(row[topics_hit_index])
                except (json.JSONDecodeError, TypeError):
                    topics_hit = []
            
            filtered_posts.append({
                "id": row[0],
                "username": row[1],
                "text": row[2],
                "created_at": row[3],
                "published_on": row[4],
                "like_count": row[5],
                "reply_count": row[6],
                "repost_count": row[7],
                "share_count": row[8],
                "media_urls": media_urls,
                "added_time": row[10],
                "filter_date": row[11],
                "relevance_score": row[12],
                "short_reason": row[13],
                "brand": brand if brand else row[14],
                "hashtags": hashtags,
                "topics_hit": topics_hit
            })
        
        return filtered_posts
    
    def get_brand_matching_posts(self, brand: str, min_score: int = 70, limit: int = 100) -> List[Dict]:
        """獲取符合品牌調性（高分）的爆文
        
        Args:
            brand: 品牌ID
            min_score: 最低評分門檻（預設70分）
            limit: 返回的最大數量
            
        Returns:
            List[Dict]: 符合品牌調性的爆文列表
        """
        cursor = self.conn.cursor()
        
        cursor.execute('''
        SELECT p.id, p.username, p.text, p.created_at, p.published_on,
               p.like_count, p.reply_count, p.repost_count, p.share_count,
               p.media_urls, p.added_time, b.filter_date, b.relevance_score,
               b.short_reason, p.hashtags, b.topics_hit
        FROM posts p
        JOIN brand_viral_posts b ON p.id = b.post_id
        WHERE b.brand = ? AND b.relevance_score >= ?
        ORDER BY b.relevance_score DESC
        LIMIT ?
        ''', (brand, min_score, limit))
        
        matching_posts = []
        for row in cursor.fetchall():
            media_urls = json.loads(row[9]) if row[9] else []
            hashtags = json.loads(row[14]) if row[14] else []
            
            # 處理 topics_hit 欄位
            topics_hit = []
            if row[15]:
                try:
                    topics_hit = json.loads(row[15])
                except (json.JSONDecodeError, TypeError):
                    topics_hit = []
            
            matching_posts.append({
                "id": row[0],
                "username": row[1],
                "text": row[2],
                "created_at": row[3],
                "published_on": row[4],
                "like_count": row[5],
                "reply_count": row[6],
                "repost_count": row[7],
                "share_count": row[8],
                "media_urls": media_urls,
                "added_time": row[10],
                "filter_date": row[11],
                "relevance_score": row[12],
                "short_reason": row[13],
                "brand": brand,
                "hashtags": hashtags,
                "topics_hit": topics_hit
            })
        
        return matching_posts
    
    def get_polished_posts(self, brand: Optional[str] = None, status: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """獲取最終修改的帖子列表"""
        cursor = self.conn.cursor()
        
        query = '''
        SELECT p.id, p.username, pl.original_text, pl.polished_text, pl.brand,
               pl.created_at, pl.status, pl.scheduled_at, pl.published, pl.id as polish_id
        FROM polished_posts pl
        JOIN posts p ON pl.post_id = p.id
        '''
        
        params = []
        where_clauses = []
        
        if brand:
            where_clauses.append("pl.brand = ?")
            params.append(brand)
        
        if status:
            where_clauses.append("pl.status = ?")
            params.append(status)
        
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        
        query += " ORDER BY pl.created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        
        polished_posts = []
        for row in cursor.fetchall():
            polished_posts.append({
                "id": row[0],
                "username": row[1],
                "original_text": row[2],
                "polished_text": row[3],
                "brand": row[4],
                "created_at": row[5],
                "status": row[6],
                "scheduled_at": row[7],
                "published": bool(row[8]),
                "polish_id": row[9]
            })
        
        return polished_posts
    
    def update_polished_post_status(self, polish_id: str, status: str, scheduled_at: Optional[str] = None) -> bool:
        """更新已修改帖子的狀態"""
        cursor = self.conn.cursor()
        
        if scheduled_at:
            cursor.execute('''
            UPDATE polished_posts SET status = ?, scheduled_at = ? WHERE id = ?
            ''', (status, scheduled_at, polish_id))
        else:
            cursor.execute('''
            UPDATE polished_posts SET status = ? WHERE id = ?
            ''', (status, polish_id))
        
        self.conn.commit()
        return cursor.rowcount > 0
    
    def close(self):
        """關閉資料庫連接"""
        if self.conn:
            self.conn.close()
    
    def get_all_content(self):
        """獲取所有內容"""
        cursor = self.conn.cursor()
        
        # 獲取爆文統計
        cursor.execute('SELECT COUNT(*) FROM posts')
        total_posts = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM viral_posts')
        viral_posts = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM brand_viral_posts')
        filtered_posts = cursor.fetchone()[0]
        
        # 獲取高讚爆文
        cursor.execute('''
        SELECT p.text, p.like_count, p.username
        FROM posts p
        JOIN viral_posts v ON p.id = v.post_id
        ORDER BY p.like_count DESC
        LIMIT 5
        ''')
        
        top_posts = []
        for row in cursor.fetchall():
            top_posts.append({
                "text": row[0],
                "like_count": row[1],
                "username": row[2]
            })
        
        return {
            "total_posts": total_posts,
            "viral_posts": viral_posts,
            "filtered_posts": filtered_posts,
            "top_posts": top_posts
        }
    
    def get_all_topics(self) -> List[str]:
        """獲取所有主題"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT DISTINCT tag FROM tags')
        
        # 假設每個標籤都是一個主題
        topics = []
        for row in cursor.fetchall():
            topics.append(row[0])
        
        # 如果沒有足夠的主題，添加一些默認主題
        if len(topics) < 5:
            default_topics = ["內在覺察", "關係反思", "自然連結", "生活哲學", "心靈成長"]
            topics.extend([t for t in default_topics if t not in topics])
        
        return topics
    
    def get_all_frameworks(self) -> list:
        """獲取所有內容框架"""
        # 框架通常是靜態定義的，這裡返回一些常用框架
        frameworks = [
            "詩意列表式",
            "自然比喻鏡像型",
            "冷知識＋內在洞察型",
            "提問反思框架",
            "對比啟發式"
        ]
        
        return frameworks
    
    def execute_query(self, query: str, params: list = None) -> List[Dict]:
        """執行自定義查詢"""
        if params is None:
            params = []
            
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        
        result = []
        column_names = [description[0] for description in cursor.description]
        
        for row in cursor.fetchall():
            row_dict = {}
            for i, name in enumerate(column_names):
                row_dict[name] = row[i]
            result.append(row_dict)
            
        return result
    
    def get_statistics(self) -> Dict:
        """獲取資料庫統計數據"""
        stats = {}
        cursor = self.conn.cursor()
        
        # 所有帖子數量
        cursor.execute('SELECT COUNT(*) FROM posts')
        stats["total_posts"] = cursor.fetchone()[0]
        
        # 爆款帖子數量
        cursor.execute('SELECT COUNT(*) FROM viral_posts')
        stats["viral_posts"] = cursor.fetchone()[0]
        
        # 篩選後帖子數量
        cursor.execute('SELECT COUNT(*) FROM brand_viral_posts')
        stats["filtered_posts"] = cursor.fetchone()[0]
        
        # 最終修改帖子數量
        cursor.execute('SELECT COUNT(*) FROM polished_posts')
        stats["polished_posts"] = cursor.fetchone()[0]
        
        # 品牌數量
        cursor.execute('SELECT COUNT(DISTINCT brand) FROM brand_viral_posts')
        stats["brands"] = cursor.fetchone()[0]
        
        # 最新更新時間
        cursor.execute('SELECT MAX(added_time) FROM posts')
        stats["last_update"] = cursor.fetchone()[0]
        
        return stats
    
    def get_post_by_id(self, post_id: str) -> Optional[Dict]:
        """根據ID獲取帖子詳情"""
        cursor = self.conn.cursor()
        
        # 獲取基本帖子信息
        cursor.execute('''
        SELECT id, username, text, created_at, published_on, 
               like_count, reply_count, repost_count, share_count, 
               media_urls, added_time, hashtags
        FROM posts
        WHERE id = ?
        ''', (post_id,))
        
        row = cursor.fetchone()
        if not row:
            return None
            
        media_urls = json.loads(row[9]) if row[9] else []
        hashtags = json.loads(row[11]) if row[11] else []
        
        post_data = {
            "id": row[0],
            "username": row[1],
            "text": row[2],
            "created_at": row[3],
            "published_on": row[4],
            "like_count": row[5],
            "reply_count": row[6],
            "repost_count": row[7],
            "share_count": row[8],
            "media_urls": media_urls,
            "added_time": row[10],
            "hashtags": hashtags,
            "is_viral": False,
            "viral_info": None,
            "brand_relevance": []
        }
        
        # 檢查是否為爆款帖子
        cursor.execute('''
        SELECT filter_date, original_engagement
        FROM viral_posts
        WHERE post_id = ?
        ''', (post_id,))
        
        viral_row = cursor.fetchone()
        if viral_row:
            post_data["is_viral"] = True
            post_data["viral_info"] = {
                "filter_date": viral_row[0],
                "original_engagement": viral_row[1]
            }
        
        # 檢查品牌相關性
        cursor.execute('''
        SELECT brand, relevance_score, short_reason, filter_date, topics_hit
        FROM brand_viral_posts
        WHERE post_id = ?
        ''', (post_id,))
        
        brand_rows = cursor.fetchall()
        if brand_rows:
            for brand_row in brand_rows:
                # 處理 topics_hit 欄位
                topics_hit = []
                if brand_row[4]:
                    try:
                        topics_hit = json.loads(brand_row[4])
                    except (json.JSONDecodeError, TypeError):
                        topics_hit = []
                
                post_data["brand_relevance"].append({
                    "brand": brand_row[0],
                    "relevance_score": brand_row[1],
                    "short_reason": brand_row[2],
                    "filter_date": brand_row[3],
                    "topics_hit": topics_hit
                })
        
        # 獲取標籤
        post_data["tags"] = self.get_post_tags(post_id)
        
        return post_data
    
    def add_content_to_library(self, content_data: Dict) -> str:
        """添加內容到內容庫"""
        cursor = self.conn.cursor()
        
        # 生成隨機ID
        content_id = f"content_{int(time.time())}_{random.randint(1000, 9999)}"
        
        cursor.execute('''
        INSERT INTO content_library (
            id, text, category, created_at, status, quality_score, source_post_id, brand_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            content_id,
            content_data.get("text", ""),
            content_data.get("category", "general"),
            datetime.now().isoformat(),
            content_data.get("status", "draft"),
            content_data.get("quality_score", 0),
            content_data.get("source_post_id", ""),
            content_data.get("brand_id", "")
        ))
        
        self.conn.commit()
        return content_id
    
    def get_content_from_library(self, limit: int = 100) -> List[Dict]:
        """從內容庫獲取內容"""
        cursor = self.conn.cursor()
        cursor.execute('''
        SELECT id, text, category, created_at, status, quality_score, source_post_id, brand_id
        FROM content_library
        ORDER BY created_at DESC
        LIMIT ?
        ''', (limit,))
        
        contents = []
        for row in cursor.fetchall():
            contents.append({
                "id": row[0],
                "text": row[1],
                "category": row[2],
                "created_at": row[3],
                "status": row[4],
                "quality_score": row[5],
                "source_post_id": row[6],
                "brand_id": row[7]
            })
        
        return contents

    def get_crawler_accounts(self, category: str = None, active_only: bool = True, limit: int = 100) -> List[Dict]:
        """獲取爬蟲帳號列表"""
        # 確保表存在
        self.init_crawler_accounts_table()
        
        query = '''
        SELECT id, username, category, added_at, 
               last_crawled_at, success_rate, crawl_count,
               is_active, notes
        FROM crawler_accounts
        WHERE 1=1
        '''
        
        params = []
        
        if active_only:
            query += " AND is_active = 1"
            
        if category:
            query += " AND category = ?"
            params.append(category)
            
        query += " ORDER BY success_rate DESC, last_crawled_at ASC LIMIT ?"
        params.append(limit)
        
        cursor = self.conn.cursor()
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

    def get_crawler_account_usernames(self, category: str = None, active_only: bool = True, limit: int = 100) -> List[str]:
        """只獲取爬蟲帳號的用戶名列表"""
        accounts = self.get_crawler_accounts(category=category, active_only=active_only, limit=limit)
        return [account["username"] for account in accounts]

    def add_crawler_account(self, username: str, category: str = None, notes: str = None) -> bool:
        """添加爬蟲帳號"""
        # 確保表存在
        self.init_crawler_accounts_table()
        
        if not username:
            return False
        
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
            INSERT OR IGNORE INTO crawler_accounts (username, category, notes)
            VALUES (?, ?, ?)
            ''', (username, category, notes))
            self.conn.commit()
            
            return cursor.rowcount > 0
        except Exception:
            return False

    def update_crawler_account_stats(self, username: str, success: bool) -> bool:
        """更新爬蟲帳號的統計數據"""
        # 確保表存在
        self.init_crawler_accounts_table()
        
        cursor = self.conn.cursor()
        
        try:
            # 先獲取當前統計數據
            cursor.execute('''
            SELECT crawl_count, success_rate
            FROM crawler_accounts
            WHERE username = ?
            ''', (username,))
            
            result = cursor.fetchone()
            if not result:
                # 如果帳號不存在，則添加
                return self.add_crawler_account(username)
            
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
            
            self.conn.commit()
            return True
            
        except Exception:
            return False

    def get_connection(self):
        """🆕 NEW: 提供與DatabaseManager兼容的連接方法"""
        return self.conn
    
    # 🆕 NEW: MediaManager 整合方法
    def add_media_file(self, post_id: str, original_url: str, local_path: str = None, 
                      file_type: str = None, file_size: int = None, 
                      download_status: str = 'pending') -> bool:
        """添加媒體文件記錄"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
            INSERT INTO media_files (
                post_id, original_url, local_path, file_type, 
                file_size, download_status, download_time
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                post_id, original_url, local_path, file_type,
                file_size, download_status, 
                datetime.now().isoformat() if download_status == 'completed' else None
            ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"添加媒體文件記錄失敗: {e}")
            return False
    
    def get_media_files(self, post_id: str = None, download_status: str = None) -> List[Dict]:
        """獲取媒體文件記錄"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("PRAGMA table_info(media_files)")
            column_info = cursor.fetchall()
            column_names = [col[1] for col in column_info]
            
            query = "SELECT * FROM media_files WHERE 1=1"
            params = []
            
            if post_id:
                query += " AND post_id = ?"
                params.append(post_id)
            
            if download_status:
                query += " AND download_status = ?"
                params.append(download_status)
            
            query += " ORDER BY created_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # 手動轉換為字典列表
            result = []
            for row in rows:
                row_dict = {}
                for i, col_name in enumerate(column_names):
                    row_dict[col_name] = row[i] if i < len(row) else None
                result.append(row_dict)
            
            return result
        except Exception as e:
            logger.error(f"獲取媒體文件記錄失敗: {e}")
            return []
    
    def update_media_download_status(self, media_id: int, status: str, 
                                   local_path: str = None, file_size: int = None) -> bool:
        """更新媒體文件下載狀態"""
        try:
            cursor = self.conn.cursor()
            update_fields = ["download_status = ?", "download_time = ?"]
            params = [status, datetime.now().isoformat()]
            
            if local_path:
                update_fields.append("local_path = ?")
                params.append(local_path)
            
            if file_size:
                update_fields.append("file_size = ?")
                params.append(file_size)
            
            params.append(media_id)
            
            cursor.execute(f'''
            UPDATE media_files 
            SET {", ".join(update_fields)}
            WHERE id = ?
            ''', params)
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"更新媒體文件狀態失敗: {e}")
            return False
    
    def get_local_media_path(self, post_id: str, original_url: str) -> str:
        """獲取本地媒體文件路徑"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
            SELECT local_path FROM media_files 
            WHERE post_id = ? AND original_url = ? AND download_status = 'completed'
            LIMIT 1
            ''', (post_id, original_url))
            
            result = cursor.fetchone()
            if result and result[0]:
                return result[0]
            return None
        except Exception as e:
            logger.error(f"獲取本地媒體路徑失敗: {e}")
            return None

def extract_hashtags(text: str) -> List[str]:
    """從文本中提取hashtags"""
    if not text:
        return []
    
    words = text.split()
    hashtags = []
    
    for word in words:
        if word.startswith('#'):
            hashtags.append(word[1:])
    
    return hashtags

def extract_tags_from_posts(db: ThreadsDatabase, force_update: bool = False) -> int:
    """從所有帖子中提取標籤並更新到數據庫，返回更新的帖子數量"""
    cursor = db.conn.cursor()
    
    # 獲取所有帖子
    cursor.execute('SELECT id, text FROM posts')
    posts = cursor.fetchall()
    
    count = 0
    for post_id, text in posts:
        hashtags = extract_hashtags(text)
        for tag in hashtags:
            try:
                db.add_tag_to_post(post_id, tag)
                count += 1
            except:
                pass  # 忽略已存在的標籤
    
    return count

def init_crawler_accounts_table(db: ThreadsDatabase) -> bool:
    """確保爬蟲帳號表存在"""
    cursor = db.conn.cursor()
    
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
    
    db.conn.commit()
    return True
