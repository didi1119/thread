#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
媒體下載診斷工具
分析現有爆文的媒體下載狀況，找出問題並提供修復建議
"""

import sys
import os
import json
import sqlite3
from typing import Dict, List, Any
from datetime import datetime

# 添加父目錄到路徑
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import ThreadsDatabase
from core.media_manager import MediaManager

class MediaDiagnostic:
    """媒體下載診斷工具"""
    
    def __init__(self):
        self.db = ThreadsDatabase()
        self.media_manager = MediaManager(db_manager=self.db)
        
    def analyze_viral_posts_media_status(self, min_likes: int = 1000) -> Dict[str, Any]:
        """分析爆文的媒體狀況"""
        print(f"🔍 開始分析爆文媒體狀況 (最低讚數: {min_likes})")
        
        # 獲取所有爆文
        viral_posts = self.db.get_viral_posts(min_likes=min_likes, limit=None)
        print(f"📊 找到 {len(viral_posts)} 篇爆文")
        
        stats = {
            'total_viral_posts': len(viral_posts),
            'posts_with_media_urls': 0,
            'posts_with_downloaded_media': 0,
            'posts_missing_media': 0,
            'total_media_urls': 0,
            'downloaded_media_files': 0,
            'failed_downloads': 0,
            'posts_need_download': []
        }
        
        for post in viral_posts:
            post_id = post['id']
            media_urls = post.get('media_urls', [])
            
            # 處理 media_urls（可能是 JSON 字符串）
            if isinstance(media_urls, str):
                if media_urls.strip():
                    try:
                        media_urls = json.loads(media_urls)
                    except:
                        media_urls = [url.strip() for url in media_urls.split(',') if url.strip()]
                else:
                    media_urls = []
            
            if media_urls:
                stats['posts_with_media_urls'] += 1
                stats['total_media_urls'] += len(media_urls)
                
                # 檢查已下載的媒體
                existing_media = self.db.get_media_files(post_id=post_id)
                completed_media = [m for m in existing_media if m.get('download_status') == 'completed']
                failed_media = [m for m in existing_media if m.get('download_status') == 'failed']
                
                stats['downloaded_media_files'] += len(completed_media)
                stats['failed_downloads'] += len(failed_media)
                
                if completed_media:
                    stats['posts_with_downloaded_media'] += 1
                
                # 如果媒體下載不完整，記錄需要處理的帖子
                if len(completed_media) < len(media_urls):
                    stats['posts_missing_media'] += 1
                    stats['posts_need_download'].append({
                        'post_id': post_id,
                        'username': post.get('username', ''),
                        'likes': post.get('like_count', 0),
                        'total_media': len(media_urls),
                        'downloaded': len(completed_media),
                        'failed': len(failed_media),
                        'media_urls': media_urls
                    })
        
        return stats
    
    def check_media_files_integrity(self) -> Dict[str, Any]:
        """檢查已下載媒體檔案的完整性"""
        print("🔍 檢查媒體檔案完整性...")
        
        media_files = self.db.get_media_files(download_status='completed')
        
        integrity_stats = {
            'total_files': len(media_files),
            'files_exist': 0,
            'files_missing': 0,
            'files_corrupted': 0,
            'missing_files': []
        }
        
        for media in media_files:
            local_path = media.get('local_path', '')
            post_id = media.get('post_id', '')
            
            if os.path.exists(local_path):
                integrity_stats['files_exist'] += 1
                
                # 檢查檔案大小
                try:
                    actual_size = os.path.getsize(local_path)
                    recorded_size = media.get('file_size', 0)
                    
                    if recorded_size and actual_size != recorded_size:
                        integrity_stats['files_corrupted'] += 1
                        print(f"⚠️  檔案大小不符: {local_path} (實際: {actual_size}, 記錄: {recorded_size})")
                        
                except Exception as e:
                    integrity_stats['files_corrupted'] += 1
                    print(f"❌ 檔案讀取錯誤: {local_path} - {e}")
            else:
                integrity_stats['files_missing'] += 1
                integrity_stats['missing_files'].append({
                    'post_id': post_id,
                    'local_path': local_path,
                    'original_url': media.get('original_url', '')
                })
        
        return integrity_stats
    
    def generate_repair_plan(self) -> Dict[str, Any]:
        """生成修復計劃"""
        print("📋 生成修復計劃...")
        
        media_stats = self.analyze_viral_posts_media_status()
        integrity_stats = self.check_media_files_integrity()
        
        repair_plan = {
            'diagnosis': {
                'media_coverage': f"{media_stats['posts_with_downloaded_media']}/{media_stats['posts_with_media_urls']} 篇爆文有媒體下載",
                'download_success_rate': f"{media_stats['downloaded_media_files']}/{media_stats['total_media_urls']} 個媒體成功下載",
                'file_integrity': f"{integrity_stats['files_exist']}/{integrity_stats['total_files']} 個檔案存在"
            },
            'issues_found': [],
            'repair_actions': []
        }
        
        # 檢查問題
        if media_stats['posts_missing_media'] > 0:
            repair_plan['issues_found'].append(f"❌ {media_stats['posts_missing_media']} 篇爆文缺少媒體下載")
            repair_plan['repair_actions'].append("執行批量媒體下載修復")
        
        if media_stats['failed_downloads'] > 0:
            repair_plan['issues_found'].append(f"❌ {media_stats['failed_downloads']} 個媒體下載失敗")
            repair_plan['repair_actions'].append("重試失敗的媒體下載")
        
        if integrity_stats['files_missing'] > 0:
            repair_plan['issues_found'].append(f"❌ {integrity_stats['files_missing']} 個已記錄的檔案實際不存在")
            repair_plan['repair_actions'].append("重新下載缺失的檔案")
        
        if integrity_stats['files_corrupted'] > 0:
            repair_plan['issues_found'].append(f"❌ {integrity_stats['files_corrupted']} 個檔案可能損壞")
            repair_plan['repair_actions'].append("重新下載損壞的檔案")
        
        if not repair_plan['issues_found']:
            repair_plan['issues_found'].append("✅ 未發現重大問題")
            repair_plan['repair_actions'].append("系統運作正常")
        
        return repair_plan
    
    def execute_batch_repair(self, dry_run: bool = True) -> Dict[str, Any]:
        """執行批量修復"""
        print(f"🔧 開始批量修復 {'(預覽模式)' if dry_run else '(實際執行)'}")
        
        media_stats = self.analyze_viral_posts_media_status()
        repair_results = {
            'total_posts_to_repair': len(media_stats['posts_need_download']),
            'processed': 0,
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        for post_info in media_stats['posts_need_download'][:10]:  # 限制前10個用於測試
            post_id = post_info['post_id']
            media_urls = post_info['media_urls']
            
            print(f"🔄 處理帖子 {post_id} ({len(media_urls)} 個媒體)")
            
            if not dry_run:
                try:
                    results = self.media_manager.download_media_for_post(post_id, media_urls)
                    success_count = len([r for r in results if r.get('success')])
                    
                    repair_results['processed'] += 1
                    repair_results['success'] += success_count
                    repair_results['failed'] += len(results) - success_count
                    
                    repair_results['details'].append({
                        'post_id': post_id,
                        'total_media': len(media_urls),
                        'success': success_count,
                        'failed': len(results) - success_count
                    })
                    
                except Exception as e:
                    print(f"❌ 處理帖子 {post_id} 時出錯: {e}")
                    repair_results['failed'] += len(media_urls)
            else:
                repair_results['details'].append({
                    'post_id': post_id,
                    'total_media': len(media_urls),
                    'would_download': len(media_urls) - post_info['downloaded']
                })
        
        return repair_results
    
    def print_summary_report(self):
        """列印完整的診斷報告"""
        print("\n" + "="*50)
        print("📊 媒體下載診斷報告")
        print("="*50)
        
        # 媒體狀況分析
        media_stats = self.analyze_viral_posts_media_status()
        print(f"\n🎯 爆文媒體概況:")
        print(f"   總爆文數: {media_stats['total_viral_posts']}")
        print(f"   含媒體的爆文: {media_stats['posts_with_media_urls']}")
        print(f"   已下載媒體的爆文: {media_stats['posts_with_downloaded_media']}")
        print(f"   缺少媒體的爆文: {media_stats['posts_missing_media']}")
        print(f"   總媒體URL數: {media_stats['total_media_urls']}")
        print(f"   成功下載數: {media_stats['downloaded_media_files']}")
        print(f"   失敗下載數: {media_stats['failed_downloads']}")
        
        # 檔案完整性檢查
        integrity_stats = self.check_media_files_integrity()
        print(f"\n📁 檔案完整性:")
        print(f"   資料庫記錄: {integrity_stats['total_files']} 個檔案")
        print(f"   實際存在: {integrity_stats['files_exist']} 個檔案")
        print(f"   檔案缺失: {integrity_stats['files_missing']} 個檔案")
        print(f"   檔案損壞: {integrity_stats['files_corrupted']} 個檔案")
        
        # 修復計劃
        repair_plan = self.generate_repair_plan()
        print(f"\n🔧 修復建議:")
        for issue in repair_plan['issues_found']:
            print(f"   {issue}")
        
        print(f"\n⚡ 建議動作:")
        for action in repair_plan['repair_actions']:
            print(f"   • {action}")
        
        # 需要修復的帖子樣本
        if media_stats['posts_need_download']:
            print(f"\n📋 需要修復的帖子樣本 (前5個):")
            for post in media_stats['posts_need_download'][:5]:
                print(f"   帖子 {post['post_id']} (@{post['username']}) - {post['likes']}讚")
                print(f"      媒體: {post['downloaded']}/{post['total_media']} 已下載")
        
        print("\n" + "="*50)

def main():
    """主函數"""
    diagnostic = MediaDiagnostic()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == 'repair':
            # 執行修復
            dry_run = '--dry-run' in sys.argv
            results = diagnostic.execute_batch_repair(dry_run=dry_run)
            print(f"修復結果: {results}")
        elif sys.argv[1] == 'integrity':
            # 只檢查完整性
            results = diagnostic.check_media_files_integrity()
            print(f"完整性檢查結果: {results}")
        else:
            # 完整報告
            diagnostic.print_summary_report()
    else:
        # 預設：完整報告
        diagnostic.print_summary_report()

if __name__ == "__main__":
    main() 