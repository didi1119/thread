#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
媒體管理器 - 舊版升級整合
負責下載、儲存和管理帖子的媒體文件
支援與ThreadsDatabase的完整整合
"""

import os
import hashlib
import json
import logging
import requests
from datetime import datetime
from typing import List, Dict, Optional, Any
from urllib.parse import urlparse
import time

# 配置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MediaManager:
    """媒體管理器 - 舊版升級，整合ThreadsDatabase支援"""
    
    def __init__(self, db_manager=None, media_dir: str = "media"):
        """
        初始化媒體管理器
        
        Args:
            db_manager: 資料庫管理器實例（ThreadsDatabase或DatabaseManager）
            media_dir: 媒體文件儲存目錄
        """
        self.db_manager = db_manager
        self.media_dir = media_dir
        self.images_dir = os.path.join(media_dir, "images")
        self.videos_dir = os.path.join(media_dir, "videos")  # 🆕 NEW: 影片目錄
        
        # 創建媒體目錄
        self._create_media_directories()
        
        # 設置下載會話
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        logger.info("MediaManager初始化完成，支持圖片和影片下載")
    
    def _create_media_directories(self):
        """創建媒體儲存目錄"""
        try:
            os.makedirs(self.images_dir, exist_ok=True)
            os.makedirs(self.videos_dir, exist_ok=True)  # 🆕 NEW: 創建影片目錄
            
            # 按年月創建子目錄
            current_date = datetime.now()
            monthly_dir = f"{current_date.year}-{current_date.month:02d}"
            os.makedirs(os.path.join(self.images_dir, monthly_dir), exist_ok=True)
            os.makedirs(os.path.join(self.videos_dir, monthly_dir), exist_ok=True)  # 🆕 NEW: 影片月份目錄
            
            logger.info(f"媒體目錄已創建: {self.media_dir} (包含圖片和影片目錄)")
        except Exception as e:
            logger.error(f"創建媒體目錄失敗: {e}")
    
    def download_media_for_post(self, post_id: str, media_urls: List[str]) -> List[Dict]:
        """
        為帖子下載所有媒體文件 - 支持圖片和影片
        
        Args:
            post_id: 帖子ID
            media_urls: 媒體URL列表
            
        Returns:
            下載結果列表
        """
        results = []
        
        if not media_urls:
            logger.info(f"帖子 {post_id} 沒有媒體文件")
            return results
        
        logger.info(f"開始為帖子 {post_id} 下載 {len(media_urls)} 個媒體文件（圖片+影片）")
        
        for url in media_urls:
            try:
                result = self.download_single_media(post_id, url)
                results.append(result)
                
                # 添加延遲避免過於頻繁的請求
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"下載媒體失敗 - URL: {url}, 錯誤: {e}")
                results.append({
                    'post_id': post_id,
                    'original_url': url,
                    'success': False,
                    'error': str(e)
                })
        
        success_count = len([r for r in results if r.get('success') and not r.get('skipped')])
        total_count = len(results)
        
        logger.info(f"帖子 {post_id} 媒體下載完成: {success_count}/{total_count} 成功")
        
        return results
    
    def download_single_media(self, post_id: str, media_url: str) -> Dict:
        """
        下載單個媒體文件（圖片和影片）
        
        Args:
            post_id: 帖子ID
            media_url: 媒體URL
            
        Returns:
            下載結果
        """
        try:
            # 檢查是否已下載
            if self.db_manager:
                existing_path = self.db_manager.get_local_media_path(post_id, media_url)
                if existing_path and os.path.exists(existing_path):
                    logger.debug(f"媒體文件已存在: {existing_path}")
                    return {
                        'post_id': post_id,
                        'original_url': media_url,
                        'local_path': existing_path,
                        'success': True,
                        'cached': True
                    }
            
            # 🆕 NEW: 檢查Content-Type但不跳過影片
            content_type = None
            try:
                head_response = self.session.head(media_url, timeout=10)
                content_type = head_response.headers.get('content-type', '').lower()
                logger.debug(f"檢測到Content-Type: {content_type}")
            except Exception as e:
                logger.warning(f"無法檢查Content-Type，繼續下載: {e}")
            
            # 預先判斷文件類型，決定存儲路徑
            file_type = self._get_file_type(media_url, content_type)
            local_path = self._generate_local_path(post_id, media_url, file_type)
            
            # 下載文件
            logger.debug(f"開始下載 {file_type}: {media_url}")
            response = self.session.get(media_url, timeout=30, stream=True)
            response.raise_for_status()
            
            # 獲取最終的Content-Type
            final_content_type = response.headers.get('content-type', '').lower()
            final_file_type = self._get_file_type(media_url, final_content_type)
            
            # 如果類型判斷有變化，重新生成路徑
            if final_file_type != file_type:
                logger.info(f"文件類型判斷更新: {file_type} → {final_file_type}")
                local_path = self._generate_local_path(post_id, media_url, final_file_type)
            
            # 保存文件
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # 獲取文件信息
            file_size = os.path.getsize(local_path)
            
            # 記錄到資料庫
            if self.db_manager:
                self.db_manager.add_media_file(
                    post_id=post_id,
                    original_url=media_url,
                    local_path=local_path,
                    file_type=final_file_type,
                    file_size=file_size,
                    download_status='completed'
                )
            
            logger.debug(f"{final_file_type}下載成功: {local_path}")
            
            return {
                'post_id': post_id,
                'original_url': media_url,
                'local_path': local_path,
                'file_size': file_size,
                'file_type': final_file_type,
                'success': True,
                'cached': False
            }
            
        except Exception as e:
            logger.error(f"下載媒體失敗: {media_url}, 錯誤: {e}")
            
            # 記錄失敗狀態到資料庫
            if self.db_manager:
                try:
                    self.db_manager.add_media_file(
                        post_id=post_id,
                        original_url=media_url,
                        download_status='failed'
                    )
                except:
                    pass  # 忽略記錄失敗的錯誤
            
            return {
                'post_id': post_id,
                'original_url': media_url,
                'success': False,
                'error': str(e)
            }
    
    def _generate_local_path(self, post_id: str, media_url: str, file_type: str) -> str:
        """生成本地文件路徑 - 根據媒體類型選擇目錄和擴展名"""
        # 解析URL獲取文件擴展名
        parsed_url = urlparse(media_url)
        path = parsed_url.path
        
        # 根據文件類型決定擴展名和目錄
        if file_type == 'video':
            # 影片類型處理
            base_dir = self.videos_dir
            if '.' in path:
                ext = path.split('.')[-1].lower()
                if ext in ['mp4', 'mov', 'avi', 'webm', 'mkv', 'flv', 'wmv', 'm4v']:
                    pass  # 使用原始擴展名
                else:
                    ext = 'mp4'  # 默認影片格式
            else:
                ext = 'mp4'  # 默認影片格式
        else:
            # 圖片類型處理（包括unknown）
            base_dir = self.images_dir
            if '.' in path:
                ext = path.split('.')[-1].lower()
                if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'tiff']:
                    pass  # 使用原始擴展名
                else:
                    ext = 'jpg'  # 默認圖片格式
            else:
                ext = 'jpg'  # 默認圖片格式
        
        # 生成文件名哈希
        url_hash = hashlib.md5(media_url.encode()).hexdigest()[:12]
        
        # 按年月組織目錄
        current_date = datetime.now()
        monthly_dir = f"{current_date.year}-{current_date.month:02d}"
        
        # 生成完整路徑
        filename = f"{post_id[:12]}_{url_hash}.{ext}"
        local_path = os.path.join(base_dir, monthly_dir, filename)
        
        logger.debug(f"生成{file_type}路徑: {filename} → {local_path}")
        
        return local_path
    
    def _get_file_type(self, url: str, content_type: str = None) -> str:
        """確定文件類型 - 加強影片檢測"""
        # 優先使用Content-Type判斷
        if content_type:
            content_type_lower = content_type.lower()
            if 'image' in content_type_lower:
                return 'image'
            elif 'video' in content_type_lower:
                return 'video'
        
        # 根據URL模式判斷
        url_lower = url.lower()
        
        # 🆕 NEW: 擴展影片檢測模式
        video_patterns = [
            # 標準影片擴展名
            '.mp4', '.mov', '.avi', '.webm', '.mkv', '.flv', '.wmv', '.m4v',
            # 可能的影片URL模式
            '/video/', '/videos/', '/mp4/', '/stream/',
            # Threads/Instagram特殊模式
            'video_dashinit', 'video_dash', '/t51.', 'bytevc1_'
        ]
        
        # 圖片檢測模式
        image_patterns = [
            '.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff',
            '/images/', '/img/', '/photo/', '/photos/'
        ]
        
        # 檢查影片模式
        for pattern in video_patterns:
            if pattern in url_lower:
                logger.debug(f"檢測到影片URL模式 '{pattern}': {url[:100]}...")
                return 'video'
        
        # 檢查圖片模式
        for pattern in image_patterns:
            if pattern in url_lower:
                logger.debug(f"檢測到圖片URL模式 '{pattern}': {url[:100]}...")
                return 'image'
        
        # 🆕 NEW: 檢查URL參數中的格式提示
        if '?' in url:
            params = url.split('?')[1].lower()
            if any(hint in params for hint in ['format=mp4', 'format=video', 'type=video']):
                logger.debug(f"URL參數檢測到影片: {url[:100]}...")
                return 'video'
            elif any(hint in params for hint in ['format=jpg', 'format=png', 'format=image', 'type=image']):
                logger.debug(f"URL參數檢測到圖片: {url[:100]}...")
                return 'image'
        
        # 默認視為未知類型（可能是圖片，但需要下載時再檢查）
        logger.debug(f"未知媒體類型: {url[:100]}...")
        return 'unknown'
    
    def get_local_media_path(self, original_url: str, post_id: str) -> Optional[str]:
        """
        獲取媒體文件的本地路徑
        
        Args:
            original_url: 原始URL
            post_id: 帖子ID
            
        Returns:
            本地文件路徑或None
        """
        if not self.db_manager:
            return None
        
        try:
            local_path = self.db_manager.get_local_media_path(post_id, original_url)
            
            # 檢查文件是否真的存在
            if local_path and os.path.exists(local_path):
                return local_path
            
            logger.debug(f"本地圖片不存在，post_id: {post_id}, URL: {original_url[:80]}...")
            return None
            
        except Exception as e:
            logger.error(f"獲取本地媒體路徑失敗: {e}")
            return None
    
    def get_media_statistics(self) -> Dict:
        """獲取媒體統計信息"""
        if not self.db_manager:
            return {}
        
        try:
            media_files = self.db_manager.get_media_files()
            
            stats = {
                'total_files': len(media_files),
                'completed': len([f for f in media_files if f.get('download_status') == 'completed']),
                'pending': len([f for f in media_files if f.get('download_status') == 'pending']),
                'failed': len([f for f in media_files if f.get('download_status') == 'failed']),
                'total_size': sum([f.get('file_size', 0) for f in media_files if f.get('file_size')])
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"獲取媒體統計失敗: {e}")
            return {}
    
    def process_viral_posts_media(self, min_likes: int = 1000) -> Dict:
        """
        批量處理爆文的媒體下載 - 舊版適配
        
        Args:
            min_likes: 最低讚數門檻
            
        Returns:
            處理結果統計
        """
        logger.info(f"開始批量處理爆文媒體下載，門檻: {min_likes}讚")
        
        if not self.db_manager:
            logger.error("沒有資料庫管理器，無法處理爆文媒體")
            return {'processed': 0, 'success': 0, 'failed': 0, 'existing': 0}
        
        try:
            # 獲取爆文列表
            viral_posts = self.db_manager.get_viral_posts(min_likes=min_likes)
            logger.info(f"找到 {len(viral_posts)} 個爆文")
            
            total_stats = {
                'processed': 0, 
                'success': 0, 
                'failed': 0, 
                'existing': 0,  # 已存在的文件數量
                'total_media_files': 0,  # 總媒體文件數量
                'images_downloaded': 0,  # 🆕 NEW: 新下載的圖片
                'videos_downloaded': 0,  # 🆕 NEW: 新下載的影片
                'images_existing': 0,    # 🆕 NEW: 已存在的圖片
                'videos_existing': 0     # 🆕 NEW: 已存在的影片
            }
            
            for post in viral_posts:
                post_id = post['id']
                media_urls = post.get('media_urls', [])
                
                # 處理media_urls（可能是字符串或列表）
                if isinstance(media_urls, str):
                    if media_urls.strip():
                        try:
                            media_urls = json.loads(media_urls)
                        except:
                            media_urls = [url.strip() for url in media_urls.split(',') if url.strip()]
                    else:
                        media_urls = []
                
                if media_urls:
                    logger.info(f"處理帖子 {post_id} 的 {len(media_urls)} 個媒體文件")
                    total_stats['total_media_files'] += len(media_urls)
                    
                    # 下載媒體文件
                    results = self.download_media_for_post(post_id, media_urls)
                    
                    total_stats['processed'] += 1
                    for result in results:
                        if result.get('success'):
                            file_type = result.get('file_type', 'unknown')
                            if result.get('cached', False):
                                # 統計已存在的文件
                                total_stats['existing'] += 1
                                if file_type == 'image':
                                    total_stats['images_existing'] += 1
                                elif file_type == 'video':
                                    total_stats['videos_existing'] += 1
                                logger.debug(f"媒體文件已存在: {result.get('local_path', 'N/A')}")
                            else:
                                # 統計新下載的文件
                                total_stats['success'] += 1
                                if file_type == 'image':
                                    total_stats['images_downloaded'] += 1
                                elif file_type == 'video':
                                    total_stats['videos_downloaded'] += 1
                                logger.debug(f"成功下載新媒體文件: {result.get('local_path', 'N/A')}")
                        else:
                            total_stats['failed'] += 1
                            logger.warning(f"媒體文件下載失敗: {result.get('error', 'Unknown error')}")
            
            # 🆕 NEW: 詳細的日誌統計
            new_downloads = total_stats['success']
            existing_files = total_stats['existing'] 
            failed_downloads = total_stats['failed']
            images_new = total_stats['images_downloaded']
            videos_new = total_stats['videos_downloaded']
            images_existing = total_stats['images_existing']
            videos_existing = total_stats['videos_existing']
            
            logger.info(f"批量下載完成統計:")
            logger.info(f"  處理爆文帖子: {total_stats['processed']} 個")
            logger.info(f"  總媒體文件: {total_stats['total_media_files']} 個")
            logger.info(f"  新成功下載: {new_downloads} 個（圖片: {images_new}, 影片: {videos_new}）")
            logger.info(f"  已存在文件: {existing_files} 個（圖片: {images_existing}, 影片: {videos_existing}）")
            logger.info(f"  下載失敗: {failed_downloads} 個")
            
            if total_stats['total_media_files'] > 0:
                skip_rate = (existing_files / total_stats['total_media_files']) * 100
                logger.info(f"  去重效率: {skip_rate:.1f}% 的文件已存在，避免重複下載")
            
            return total_stats
            
        except Exception as e:
            logger.error(f"批量處理爆文媒體時出錯: {e}")
            return {'processed': 0, 'success': 0, 'failed': 0, 'existing': 0, 'total_media_files': 0}
    
    def cleanup_orphaned_files(self):
        """清理孤立的媒體文件"""
        # TODO: 實現清理邏輯
        pass


# 全域媒體管理器實例
_media_manager = None

def get_media_manager(db_manager=None) -> MediaManager:
    """獲取全域媒體管理器實例"""
    global _media_manager
    if _media_manager is None:
        _media_manager = MediaManager(db_manager=db_manager)
    return _media_manager


if __name__ == "__main__":
    # 測試媒體管理器
    from database.models import ThreadsDatabase
    
    print("測試舊版MediaManager...")
    db = ThreadsDatabase()
    media_mgr = MediaManager(db_manager=db)
    
    print("媒體統計:", media_mgr.get_media_statistics())
    print("測試完成") 