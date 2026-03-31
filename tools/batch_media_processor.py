#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
批量媒體處理工具
從資料庫中讀取爆文的媒體URL，正確解析後批量下載並更新資料庫
"""

import sys
import os
import json
import time
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime

# 添加父目錄到路徑
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import ThreadsDatabase
from core.media_manager import MediaManager

class BatchMediaProcessor:
    """批量媒體處理器"""
    
    def __init__(self):
        self.db = ThreadsDatabase()
        self.media_manager = MediaManager(db_manager=self.db)
        
    def parse_media_urls(self, media_urls_str: str) -> List[str]:
        """
        正確解析資料庫中的媒體URL字符串
        
        Args:
            media_urls_str: 從資料庫獲取的媒體URL字符串
            
        Returns:
            解析後的URL列表
        """
        if not media_urls_str or media_urls_str.strip() == '':
            return []
        
        try:
            # 去掉外層的雙引號（如果有）
            if media_urls_str.startswith('"') and media_urls_str.endswith('"'):
                media_urls_str = media_urls_str[1:-1]
            
            # 解析JSON
            media_urls = json.loads(media_urls_str)
            
            # 確保返回的是列表
            if isinstance(media_urls, list):
                # 過濾掉空URL
                return [url for url in media_urls if url and url.strip()]
            elif isinstance(media_urls, str):
                return [media_urls] if media_urls.strip() else []
            else:
                print(f"⚠️  未知的媒體URL格式: {type(media_urls)}")
                return []
                
        except json.JSONDecodeError as e:
            print(f"❌ JSON解析失敗: {e}")
            print(f"原始字符串: {media_urls_str[:200]}...")
            
            # 嘗試備用解析方法
            try:
                # 如果是逗號分隔的URL字符串
                if ',' in media_urls_str:
                    urls = [url.strip().strip('"\'') for url in media_urls_str.split(',')]
                    return [url for url in urls if url and 'http' in url]
                else:
                    # 單個URL
                    cleaned_url = media_urls_str.strip().strip('"\'')
                    return [cleaned_url] if cleaned_url and 'http' in cleaned_url else []
            except Exception as e2:
                print(f"❌ 備用解析也失敗: {e2}")
                return []
        
        except Exception as e:
            print(f"❌ 媒體URL解析出錯: {e}")
            return []
    
    def get_viral_posts_with_media(self, min_likes: int = 1000, limit: Optional[int] = None) -> List[Dict]:
        """
        獲取有媒體的爆文列表
        
        Args:
            min_likes: 最低讚數
            limit: 數量限制
            
        Returns:
            包含媒體的爆文列表
        """
        viral_posts = self.db.get_viral_posts(min_likes=min_likes, limit=limit)
        
        if not viral_posts:
            return []
        
        posts_with_media = []
        for post in viral_posts:
            media_urls_str = post.get('media_urls', '')
            
            if media_urls_str:
                # 解析媒體URL
                media_urls = self.parse_media_urls(media_urls_str)
                
                if media_urls:
                    post_info = {
                        'id': post['id'],
                        'username': post.get('username', ''),
                        'like_count': post.get('like_count', 0),
                        'text': post.get('text', '')[:100] + '...' if len(post.get('text', '')) > 100 else post.get('text', ''),
                        'media_urls': media_urls,
                        'media_count': len(media_urls)
                    }
                    posts_with_media.append(post_info)
        
        return posts_with_media
    
    def check_download_status(self, post_id: str, media_urls: List[str]) -> Dict[str, Any]:
        """
        檢查帖子的媒體下載狀態，並清理無效記錄
        
        Args:
            post_id: 帖子ID
            media_urls: 媒體URL列表
            
        Returns:
            下載狀態信息
        """
        existing_media = self.db.get_media_files(post_id=post_id)
        
        completed_media = [m for m in existing_media if m.get('download_status') == 'completed']
        failed_media = [m for m in existing_media if m.get('download_status') == 'failed']
        pending_media = [m for m in existing_media if m.get('download_status') == 'pending']
        
        # 🔧 FIX: 檢查檔案是否真的存在，清理無效記錄
        actually_exist = []
        invalid_records = []
        
        for media in completed_media:
            local_path = media.get('local_path', '')
            if local_path and os.path.exists(local_path):
                actually_exist.append(media)
            else:
                # 檔案不存在，標記為無效記錄
                invalid_records.append(media)
        
        # 🆕 NEW: 清理無效的媒體記錄
        if invalid_records:
            cursor = self.db.conn.cursor()
            for invalid_media in invalid_records:
                media_id = invalid_media.get('id')
                if media_id:
                    cursor.execute('DELETE FROM media_files WHERE id = ?', (media_id,))
            self.db.conn.commit()
            
            if len(invalid_records) > 0:
                print(f"   🧹 清理了 {len(invalid_records)} 個無效媒體記錄")
        
        return {
            'total_urls': len(media_urls),
            'completed': len(completed_media),
            'actually_exist': len(actually_exist),
            'failed': len(failed_media),
            'pending': len(pending_media),
            'invalid_cleaned': len(invalid_records),
            'need_download': len(media_urls) - len(actually_exist),
            'status': 'complete' if len(actually_exist) >= len(media_urls) else 'incomplete'
        }
    
    def process_single_post(self, post_info: Dict, dry_run: bool = True) -> Dict[str, Any]:
        """
        處理單個帖子的媒體下載
        
        Args:
            post_info: 帖子信息
            dry_run: 是否為測試模式
            
        Returns:
            處理結果
        """
        post_id = post_info['id']
        media_urls = post_info['media_urls']
        username = post_info['username']
        likes = post_info['like_count']
        
        # 🔧 SIMPLIFY: 簡化輸出
        
        # 檢查現有下載狀態
        status = self.check_download_status(post_id, media_urls)
        
        result = {
            'post_id': post_id,
            'username': username,
            'likes': likes,
            'total_media': len(media_urls),
            'before_download': status['actually_exist'],
            'need_download': status['need_download'],
            'downloaded': 0,
            'failed': 0,
            'success': False,
            'details': []
        }
        
        if status['status'] == 'complete':
            print(f"   ✅ {post_id[:10]}... ({status['actually_exist']}/{status['total_urls']} 媒體完整)")
            result['success'] = True
            return result
        
        if dry_run:
            print(f"   🔍 {post_id[:10]}... 需下載 {status['need_download']} 個媒體")
            result['would_download'] = status['need_download']
            return result
        
        # 實際下載
        print(f"   ⬇️  {post_id[:10]}... 下載 {status['need_download']} 個媒體...")
        
        try:
            download_results = self.media_manager.download_media_for_post(post_id, media_urls)
            
            for i, dl_result in enumerate(download_results):
                if dl_result.get('success'):
                    result['downloaded'] += 1
                else:
                    result['failed'] += 1
                
                result['details'].append(dl_result)
            
            result['success'] = result['downloaded'] > 0
            print(f"   📊 {post_id[:10]}... 完成: {result['downloaded']} 成功, {result['failed']} 失敗")
            
            # 添加延遲避免過於頻繁的請求
            time.sleep(0.5)
            
        except Exception as e:
            print(f"   ❌ {post_id[:10]}... 處理失敗: {str(e)[:50]}...")
            result['error'] = str(e)
        
        return result
    
    def batch_process(self, min_likes: int = 1000, limit: Optional[int] = None, 
                     dry_run: bool = True, max_concurrent: int = 3) -> Dict[str, Any]:
        """
        批量處理爆文媒體下載
        
        Args:
            min_likes: 最低讚數
            limit: 處理數量限制
            dry_run: 是否為測試模式
            max_concurrent: 最大併發數
            
        Returns:
            批量處理結果
        """
        print(f"\n{'='*50}")
        print(f"🚀 批量媒體處理 {'[測試]' if dry_run else '[執行]'}")
        print(f"{'='*50}")
        
        start_time = time.time()
        
        # 獲取需要處理的帖子
        posts_with_media = self.get_viral_posts_with_media(min_likes=min_likes, limit=limit)
        
        if not posts_with_media:
            print("📭 沒有找到需要處理的爆文媒體")
            return {
                'success': False, 
                'message': '沒有找到需要處理的爆文媒體',
                'processed': 0,
                'successful_posts': 0,
                'total_media_downloaded': 0,
                'total_media_failed': 0,
                'execution_time': 0
            }
        
        # 過濾出需要下載的帖子
        posts_need_download = []
        for post in posts_with_media:
            status = self.check_download_status(post['id'], post['media_urls'])
            if status['status'] != 'complete':
                posts_need_download.append(post)
        
        print(f"📋 發現 {len(posts_need_download)}/{len(posts_with_media)} 篇需要下載媒體")
        
        if not posts_need_download:
            print("✅ 所有爆文媒體都已完成")
            return {
                'success': True, 
                'message': '所有爆文媒體都已下載完成',
                'processed': len(posts_with_media),
                'successful_posts': len(posts_with_media),
                'total_media_downloaded': 0,
                'total_media_failed': 0,
                'execution_time': time.time() - start_time
            }
        
        # 批量處理結果
        batch_results = {
            'total_posts': len(posts_need_download),
            'processed': 0,
            'successful_posts': 0,
            'failed_posts': 0,
            'total_media_downloaded': 0,
            'total_media_failed': 0,
            'execution_time': 0,
            'details': []
        }
        
        # 逐個處理（避免併發問題）
        for i, post_info in enumerate(posts_need_download):
            print(f"\n📍 進度: {i+1}/{len(posts_need_download)}")
            
            try:
                result = self.process_single_post(post_info, dry_run=dry_run)
                batch_results['details'].append(result)
                batch_results['processed'] += 1
                
                if result.get('success'):
                    batch_results['successful_posts'] += 1
                    batch_results['total_media_downloaded'] += result.get('downloaded', 0)
                else:
                    batch_results['failed_posts'] += 1
                
                batch_results['total_media_failed'] += result.get('failed', 0)
                
            except Exception as e:
                print(f"❌ 處理帖子時出錯: {e}")
                batch_results['failed_posts'] += 1
            
            # 如果是測試模式且已處理足夠數量，提前結束
            if dry_run and batch_results['processed'] >= 5:
                print(f"\n🔍 測試模式：已處理 {batch_results['processed']} 個樣本，結束測試")
                break
        
        batch_results['execution_time'] = time.time() - start_time
        batch_results['success'] = batch_results['processed'] > 0  # 🆕 NEW: 添加success字段
        
        # 輸出結果總結
        print(f"\n{'='*50}")
        print(f"📊 批量媒體處理完成")
        print(f"{'='*50}")
        print(f"⏱️  執行時間: {batch_results['execution_time']:.2f} 秒")
        print(f"📋 處理帖子: {batch_results['processed']}/{batch_results['total_posts']}")
        print(f"✅ 成功帖子: {batch_results['successful_posts']}")
        print(f"❌ 失敗帖子: {batch_results['failed_posts']}")
        print(f"⬇️  下載媒體: {batch_results['total_media_downloaded']}")
        print(f"💥 失敗媒體: {batch_results['total_media_failed']}")
        
        # 🆕 NEW: 如果沒有成功處理任何帖子，設置錯誤訊息
        if batch_results['processed'] == 0:
            batch_results['message'] = '沒有成功處理任何帖子'
        elif batch_results['successful_posts'] == 0:
            batch_results['message'] = f'處理了 {batch_results["processed"]} 篇帖子，但都失敗了'
        else:
            batch_results['message'] = f'成功處理 {batch_results["successful_posts"]}/{batch_results["processed"]} 篇帖子'
        
        return batch_results
    
    def process_posts(self, posts_for_media: List[Dict], dry_run: bool = False) -> Dict[str, Any]:
        """
        為工作流程提供的專用媒體處理方法
        
        Args:
            posts_for_media: 需要處理媒體的帖子列表，格式為:
                [{'id': post_id, 'username': username, 'like_count': likes, 'media_urls': [url1, url2, ...]}]
            dry_run: 是否為測試模式
            
        Returns:
            處理結果統計
        """
        print(f"\n🎬 === 智能媒體下載處理 ===")
        print(f"模式: {'測試模式' if dry_run else '實際執行'}")
        print(f"待處理帖子: {len(posts_for_media)} 個")
        
        start_time = time.time()
        
        # 初始化結果統計
        results = {
            'total_posts': len(posts_for_media),
            'processed_posts': 0,
            'successful_posts': 0,
            'failed_posts': 0,
            'total_downloaded': 0,
            'total_failed': 0,
            'execution_time': 0,
            'details': []
        }
        
        if not posts_for_media:
            print("📭 沒有需要處理的帖子")
            return results
        
        # 逐個處理帖子
        for i, post_info in enumerate(posts_for_media):
            print(f"\n📍 進度: {i+1}/{len(posts_for_media)}")
            
            try:
                # 轉換為process_single_post需要的格式
                formatted_post = {
                    'id': post_info.get('id', ''),
                    'username': post_info.get('username', ''),
                    'like_count': post_info.get('like_count', 0),
                    'media_urls': post_info.get('media_urls', [])
                }
                
                # 處理單個帖子
                result = self.process_single_post(formatted_post, dry_run=dry_run)
                results['details'].append(result)
                results['processed_posts'] += 1
                
                if result.get('success'):
                    results['successful_posts'] += 1
                    results['total_downloaded'] += result.get('downloaded', 0)
                else:
                    results['failed_posts'] += 1
                
                results['total_failed'] += result.get('failed', 0)
                
            except Exception as e:
                print(f"❌ 處理帖子 {post_info.get('id', 'unknown')} 時出錯: {e}")
                results['failed_posts'] += 1
        
        results['execution_time'] = time.time() - start_time
        
        # 輸出結果總結
        print(f"\n{'='*50}")
        print(f"📊 智能媒體下載完成")
        print(f"{'='*50}")
        print(f"⏱️  執行時間: {results['execution_time']:.2f} 秒")
        print(f"📋 處理帖子: {results['processed_posts']}/{results['total_posts']}")
        print(f"✅ 成功帖子: {results['successful_posts']}")
        print(f"❌ 失敗帖子: {results['failed_posts']}")
        print(f"⬇️  下載媒體: {results['total_downloaded']}")
        print(f"💥 失敗媒體: {results['total_failed']}")
        
        return results
    
    def process_viral_posts_media(self, min_likes: int = 1000, dry_run: bool = False) -> Dict[str, Any]:
        """
        傳統方式：基於讚數門檻處理爆文媒體下載
        作為智能媒體下載的回退方案
        
        Args:
            min_likes: 最低讚數門檻
            dry_run: 是否為測試模式
            
        Returns:
            處理結果統計
        """
        print(f"\n📱 === 傳統媒體下載 (基於讚數門檻) ===")
        print(f"最低讚數: {min_likes}")
        print(f"模式: {'測試模式' if dry_run else '實際執行'}")
        
        # 使用 batch_process 方法處理
        batch_results = self.batch_process(
            min_likes=min_likes,
            limit=None,
            dry_run=dry_run,
            max_concurrent=3
        )
        
        # 轉換為相容的格式
        results = {
            'success': batch_results.get('success', False),
            'downloaded': batch_results.get('total_media_downloaded', 0),
            'failed': batch_results.get('total_media_failed', 0),
            'processed_posts': batch_results.get('successful_posts', 0),
            'total_posts': batch_results.get('total_posts', 0),
            'execution_time': batch_results.get('execution_time', 0),
            'message': batch_results.get('message', '傳統媒體下載完成')
        }
        
        print(f"📊 傳統下載結果:")
        print(f"   成功下載: {results['downloaded']} 個媒體")
        print(f"   失敗: {results['failed']} 個媒體")
        print(f"   處理帖子: {results['processed_posts']}/{results['total_posts']}")
        
        return results
    
    def repair_existing_media(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        修復現有的下載記錄問題
        
        Args:
            dry_run: 是否為測試模式
            
        Returns:
            修復結果
        """
        print(f"\n🔧 開始修復現有媒體下載記錄 {'[測試模式]' if dry_run else '[實際執行]'}")
        
        # 檢查資料庫中標記為完成但檔案不存在的記錄
        media_files = self.db.get_media_files(download_status='completed')
        
        repair_stats = {
            'total_records': len(media_files),
            'files_missing': 0,
            'files_corrupted': 0,
            'repaired': 0,
            'failed_repairs': 0
        }
        
        for media in media_files:
            local_path = media.get('local_path', '')
            media_id = media.get('id')
            post_id = media.get('post_id', '')
            original_url = media.get('original_url', '')
            
            if not os.path.exists(local_path):
                repair_stats['files_missing'] += 1
                print(f"❌ 檔案缺失: {local_path}")
                
                if not dry_run:
                    # 重新下載
                    try:
                        result = self.media_manager.download_single_media(post_id, original_url)
                        if result.get('success'):
                            repair_stats['repaired'] += 1
                            print(f"✅ 重新下載成功: {local_path}")
                        else:
                            repair_stats['failed_repairs'] += 1
                            print(f"❌ 重新下載失敗: {result.get('error', '未知錯誤')}")
                    except Exception as e:
                        repair_stats['failed_repairs'] += 1
                        print(f"❌ 重新下載出錯: {e}")
        
        print(f"\n📊 修復結果:")
        print(f"   總記錄數: {repair_stats['total_records']}")
        print(f"   檔案缺失: {repair_stats['files_missing']}")
        print(f"   修復成功: {repair_stats['repaired']}")
        print(f"   修復失敗: {repair_stats['failed_repairs']}")
        
        return repair_stats

def main():
    """主函數"""
    processor = BatchMediaProcessor()
    
    # 解析命令行參數
    dry_run = '--execute' not in sys.argv  # 修復：只有當指定 --execute 時才實際執行
    limit = None
    min_likes = 1000
    
    for arg in sys.argv:
        if arg.startswith('--limit='):
            limit = int(arg.split('=')[1])
        elif arg.startswith('--min-likes='):
            min_likes = int(arg.split('=')[1])
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'batch':
            # 批量處理
            results = processor.batch_process(
                min_likes=min_likes, 
                limit=limit, 
                dry_run=dry_run
            )
            
        elif command == 'repair':
            # 修復現有記錄
            results = processor.repair_existing_media(dry_run=dry_run)
            
        elif command == 'test-parse':
            # 測試URL解析
            posts = processor.get_viral_posts_with_media(min_likes=min_likes, limit=5)
            for post in posts:
                print(f"\n帖子 {post['id']}:")
                print(f"  媒體數量: {post['media_count']}")
                for i, url in enumerate(post['media_urls']):
                    print(f"  URL {i+1}: {url[:80]}...")
                    
        else:
            print("使用方法:")
            print("  python batch_media_processor.py batch [--execute] [--limit=N] [--min-likes=N]")
            print("  python batch_media_processor.py repair [--execute]")
            print("  python batch_media_processor.py test-parse")
            print("")
            print("選項:")
            print("  --execute     實際執行 (預設為測試模式)")
            print("  --limit=N     限制處理數量")
            print("  --min-likes=N 最低讚數門檻 (預設: 1000)")
    else:
        # 預設：顯示狀態
        posts = processor.get_viral_posts_with_media(min_likes=min_likes, limit=10)
        print(f"\n📊 前10篇爆文媒體狀況:")
        for post in posts:
            status = processor.check_download_status(post['id'], post['media_urls'])
            print(f"  {post['id']} (@{post['username']}) - {post['like_count']}讚")
            print(f"    媒體: {status['actually_exist']}/{status['total_urls']} 已下載")

if __name__ == "__main__":
    main() 