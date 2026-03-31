#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 資料庫結構更新腳本
用於更新資料庫結構以支援新功能
"""

import os
import sys
import sqlite3
import json
from typing import List, Dict
from datetime import datetime

# 當前資料庫結構版本
CURRENT_DB_VERSION = "1.2.0"  # 主版本.次版本.修訂號

def check_database_structure(db_path: str = "threads_viral_db.sqlite") -> Dict[str, bool]:
    """檢查資料庫結構是否完整"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 獲取所有表格
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        
        # 檢查各表是否存在
        required_tables = [
            "posts", "viral_posts", "brand_viral_posts", 
            "polished_posts", "tags", "content_library",
            "db_version"  # 新增版本表
        ]
        tables_status = {table: table in tables for table in required_tables}
        
        # 檢查posts表是否有hashtags欄位
        has_hashtags_column = False
        if "posts" in tables:
            cursor.execute("PRAGMA table_info(posts);")
            columns = [row[1] for row in cursor.fetchall()]
            has_hashtags_column = "hashtags" in columns
        
        # 檢查資料庫版本
        current_version = None
        if "db_version" in tables:
            cursor.execute("SELECT version FROM db_version ORDER BY update_time DESC LIMIT 1;")
            result = cursor.fetchone()
            if result:
                current_version = result[0]
        
        conn.close()
        
        return {
            "tables_status": tables_status,
            "has_hashtags_column": has_hashtags_column,
            "current_version": current_version
        }
    except Exception as e:
        print(f"檢查資料庫結構時出錯: {str(e)}")
        return {
            "tables_status": {},
            "has_hashtags_column": False,
            "current_version": None,
            "error": str(e)
        }

def create_new_database(db_path: str = "threads_viral_db.sqlite") -> bool:
    """創建新的資料庫文件及其結構"""
    try:
        print(f"創建新資料庫: {db_path}")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 創建所有必要的表
        # posts表
        cursor.execute('''
        CREATE TABLE posts (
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
            hashtags TEXT
        )
        ''')
        
        # viral_posts表
        cursor.execute('''
        CREATE TABLE viral_posts (
            id TEXT PRIMARY KEY,
            post_id TEXT,
            filter_date TEXT,
            original_engagement INTEGER,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # brand_viral_posts表
        cursor.execute('''
        CREATE TABLE brand_viral_posts (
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
        
        # polished_posts表
        cursor.execute('''
        CREATE TABLE polished_posts (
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
        
        # tags表
        cursor.execute('''
        CREATE TABLE tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT,
            tag TEXT,
            created_at TEXT,
            FOREIGN KEY (post_id) REFERENCES posts (id)
        )
        ''')
        
        # content_library表
        cursor.execute('''
        CREATE TABLE content_library (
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
        
        # 版本記錄表
        cursor.execute('''
        CREATE TABLE db_version (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version TEXT,
            update_time TEXT,
            description TEXT
        )
        ''')
        
        # 插入初始版本記錄
        cursor.execute('''
        INSERT INTO db_version (version, update_time, description)
        VALUES (?, ?, ?)
        ''', (CURRENT_DB_VERSION, datetime.now().isoformat(), "初始資料庫結構創建"))
        
        conn.commit()
        conn.close()
        
        print(f"成功創建資料庫，當前版本: {CURRENT_DB_VERSION}")
        return True
    except Exception as e:
        print(f"創建資料庫時出錯: {str(e)}")
        return False

def update_database_structure(db_path: str = "threads_viral_db.sqlite") -> bool:
    """更新資料庫結構"""
    try:
        print(f"開始更新資料庫 {db_path}")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 檢查posts表是否有hashtags欄位
        cursor.execute("PRAGMA table_info(posts);")
        columns = [row[1] for row in cursor.fetchall()]
        
        # 如果沒有hashtags欄位，添加它
        if "hashtags" not in columns:
            print("添加 hashtags 欄位到 posts 表...")
            cursor.execute("ALTER TABLE posts ADD COLUMN hashtags TEXT;")
            conn.commit()
            print("成功添加 hashtags 欄位")
        else:
            print("posts 表已有 hashtags 欄位")
        
        # 檢查 brand_viral_posts 表是否有 topics_hit 欄位
        cursor.execute("PRAGMA table_info(brand_viral_posts);")
        brand_columns = [row[1] for row in cursor.fetchall()]
        
        # 如果沒有 topics_hit 欄位，添加它
        if "topics_hit" not in brand_columns:
            print("添加 topics_hit 欄位到 brand_viral_posts 表...")
            cursor.execute("ALTER TABLE brand_viral_posts ADD COLUMN topics_hit TEXT;")
            conn.commit()
            print("成功添加 topics_hit 欄位")
        else:
            print("brand_viral_posts 表已有 topics_hit 欄位")
        
        # 檢查 content_library 是否有 brand_id 欄位
        cursor.execute("PRAGMA table_info(content_library);")
        columns = [row[1] for row in cursor.fetchall()]
        
        # 如果沒有 brand_id 欄位，添加它
        if "brand_id" not in columns:
            print("添加 brand_id 欄位到 content_library 表...")
            cursor.execute("ALTER TABLE content_library ADD COLUMN brand_id TEXT;")
            conn.commit()
            print("成功添加 brand_id 欄位")
        else:
            print("content_library 表已有 brand_id 欄位")
        
        # 檢查db_version表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='db_version';")
        exists = cursor.fetchone()
        
        if not exists:
            print("創建 db_version 表...")
            cursor.execute('''
            CREATE TABLE db_version (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT,
                update_time TEXT,
                description TEXT
            )
            ''')
            
            # 插入初始版本記錄
            cursor.execute('''
            INSERT INTO db_version (version, update_time, description)
            VALUES (?, ?, ?)
            ''', (CURRENT_DB_VERSION, datetime.now().isoformat(), "更新資料庫結構"))
            conn.commit()
            print("成功創建 db_version 表")
        else:
            # 檢查現有版本
            cursor.execute("SELECT version FROM db_version ORDER BY update_time DESC LIMIT 1;")
            result = cursor.fetchone()
            current_version = result[0] if result else "0.0.0"
            
            if current_version != CURRENT_DB_VERSION:
                # 這裡可以添加版本升級邏輯
                # 例如：從0.9.0升級到1.0.0可能需要添加新表或欄位
                
                # 記錄版本更新
                cursor.execute('''
                INSERT INTO db_version (version, update_time, description)
                VALUES (?, ?, ?)
                ''', (CURRENT_DB_VERSION, datetime.now().isoformat(), f"從 {current_version} 更新到 {CURRENT_DB_VERSION}"))
                conn.commit()
                print(f"資料庫版本從 {current_version} 更新到 {CURRENT_DB_VERSION}")
        
        conn.close()
        print("資料庫結構更新完成")
        return True
    except Exception as e:
        print(f"更新資料庫結構時出錯: {str(e)}")
        return False

def extract_hashtags(text: str) -> List[str]:
    """從文本中提取hashtags"""
    if not text:
        return []
    
    words = text.split()
    hashtags = []
    
    for word in words:
        if word.startswith('#'):
            # 移除可能的標點符號
            tag = word.rstrip('.,;:!?)"\'')
            if len(tag) > 1:  # 確保不只是一個 # 符號
                hashtags.append(tag[1:])  # 移除 # 符號
    
    return hashtags

def backup_database(db_path: str = "threads_viral_db.sqlite") -> bool:
    """備份資料庫"""
    try:
        backup_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{db_path}.backup_{backup_time}"
        
        # 簡單的文件複製備份
        import shutil
        shutil.copy2(db_path, backup_path)
        
        print(f"已將資料庫備份到 {backup_path}")
        return True
    except Exception as e:
        print(f"備份資料庫時出錯: {str(e)}")
        return False

def update_hashtags_for_existing_data(db_path: str = "threads_viral_db.sqlite") -> int:
    """更新現有帖子的hashtags欄位"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 獲取所有沒有hashtags的帖子
        cursor.execute("SELECT id, text FROM posts WHERE hashtags IS NULL AND text IS NOT NULL;")
        posts = cursor.fetchall()
        
        count = 0
        for post_id, text in posts:
            hashtags = extract_hashtags(text)
            if hashtags:
                hashtags_json = json.dumps(hashtags, ensure_ascii=False)
                cursor.execute("UPDATE posts SET hashtags = ? WHERE id = ?", (hashtags_json, post_id))
                count += 1
        
        conn.commit()
        conn.close()
        
        print(f"已更新 {count} 個帖子的hashtags")
        return count
    except Exception as e:
        print(f"更新hashtags時出錯: {str(e)}")
        return 0

def get_db_version_history(db_path: str = "threads_viral_db.sqlite") -> List[Dict]:
    """獲取資料庫版本歷史"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 檢查db_version表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='db_version';")
        exists = cursor.fetchone()
        
        if not exists:
            return []
        
        # 獲取版本歷史記錄
        cursor.execute("SELECT id, version, update_time, description FROM db_version ORDER BY update_time DESC;")
        history = [
            {"id": row[0], "version": row[1], "update_time": row[2], "description": row[3]}
            for row in cursor.fetchall()
        ]
        
        conn.close()
        return history
    except Exception as e:
        print(f"獲取資料庫版本歷史時出錯: {str(e)}")
        return []

def main():
    """主函數"""
    print("=" * 60)
    print("Thread 內容創作系統 - 資料庫結構更新工具")
    print("=" * 60)
    
    # 檢查當前資料庫結構
    print("檢查資料庫結構...")
    structure_info = check_database_structure()
    
    if "error" in structure_info:
        print(f"❌ 檢查資料庫時出錯：{structure_info['error']}")
        return
    
    print(f"📊 當前資料庫版本：{structure_info.get('current_version', '未知')}")
    print(f"🎯 目標版本：{CURRENT_DB_VERSION}")
    
    # 檢查表格狀態
    tables_status = structure_info.get("tables_status", {})
    print("\n📋 表格狀態：")
    for table, exists in tables_status.items():
        status = "✅" if exists else "❌"
        print(f"  {status} {table}")
    
    # 檢查特殊欄位
    print(f"\n🔧 特殊欄位狀態：")
    print(f"  posts.hashtags: {'✅' if structure_info.get('has_hashtags_column') else '❌'}")
    
    # 檢查 topics_hit 欄位
    try:
        conn = sqlite3.connect("threads_viral_db.sqlite")
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(brand_viral_posts);")
        columns = [row[1] for row in cursor.fetchall()]
        has_topics_hit = "topics_hit" in columns
        print(f"  brand_viral_posts.topics_hit: {'✅' if has_topics_hit else '❌'}")
        conn.close()
    except Exception as e:
        print(f"  brand_viral_posts.topics_hit: ❌ (檢查失敗: {e})")
        has_topics_hit = False
    
    # 決定是否需要更新
    needs_update = not all(tables_status.values()) or not structure_info.get('has_hashtags_column') or not has_topics_hit
    
    if needs_update:
        print(f"\n🔄 檢測到資料庫需要更新")
        
        # 詢問是否進行更新
        response = input("是否執行資料庫結構更新？(y/N): ").lower().strip()
        if response == 'y':
            # 備份資料庫
            print("\n📦 備份現有資料庫...")
            if backup_database():
                print("✅ 資料庫備份完成")
            else:
                print("❌ 資料庫備份失敗")
                response = input("是否繼續更新？(y/N): ").lower().strip()
                if response != 'y':
                    print("取消更新")
                    return
            
            # 執行更新
            print("\n🔧 執行資料庫結構更新...")
            if update_database_structure():
                print("✅ 資料庫結構更新完成")
                
                # 再次檢查結構
                print("\n🔍 驗證更新結果...")
                new_structure_info = check_database_structure()
                if not new_structure_info.get("tables_status", {}).get("brand_viral_posts", False):
                    print("❌ 驗證失敗：brand_viral_posts 表格仍然不存在")
                else:
                    # 檢查 topics_hit 欄位
                    try:
                        conn = sqlite3.connect("threads_viral_db.sqlite")
                        cursor = conn.cursor()
                        cursor.execute("PRAGMA table_info(brand_viral_posts);")
                        columns = [row[1] for row in cursor.fetchall()]
                        has_topics_hit_after = "topics_hit" in columns
                        conn.close()
                        
                        if has_topics_hit_after:
                            print("✅ topics_hit 欄位已成功添加到 brand_viral_posts 表格")
                        else:
                            print("❌ topics_hit 欄位添加失敗")
                    except Exception as e:
                        print(f"❌ 驗證 topics_hit 欄位時出錯: {e}")
                
            else:
                print("❌ 資料庫結構更新失敗")
        else:
            print("取消更新")
    else:
        print(f"\n✅ 資料庫結構已是最新版本 ({CURRENT_DB_VERSION})，包括 topics_hit 欄位")
    
    # 顯示版本歷史
    print("\n📖 版本歷史：")
    try:
        history = get_db_version_history()
        if history:
            for record in history[-5:]:  # 顯示最近5個版本
                print(f"  {record['version']} ({record['update_time'][:10]}) - {record['description']}")
        else:
            print("  無版本記錄")
    except Exception as e:
        print(f"  無法獲取版本歷史：{e}")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
