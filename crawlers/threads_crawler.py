#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Threads 爬蟲核心模組
負責從Threads平台抓取內容
"""

import os
import json
import time
import asyncio
import traceback
from datetime import datetime
from typing import List, Dict, Optional, Union, Tuple

# Playwright 導入
from playwright.async_api import async_playwright
from parsel import Selector
from nested_lookup import nested_lookup

# 導入資料庫和帳號管理
from database.models import ThreadsDatabase
from crawlers.account_manager import CrawlerAccountManager, get_accounts_for_crawling, load_accounts_from_file

def normalize_url(url: str) -> str:
    """規範化 URL 格式，確保是用戶主頁格式"""
    # 移除查詢參數
    url = url.split("?")[0]
    
    # 確保使用 www.threads.net 域名
    url = url.replace("threads.com", "threads.net")
    
    # 確保用戶名前有 @ 符號
    if "/threads.net/" in url and "@" not in url:
        url = url.replace("/threads.net/", "/threads.net/@")
    
    # 處理純用戶名
    if not url.startswith("http"):
        if not url.startswith("@"):
            url = f"@{url}"
        url = f"https://www.threads.net/{url}"
        
    return url

async def scrape_thread(url: str, debug: bool = False, signal=None, scroll_count: int = 5, 
                       target_post_count: int = 20, retry_count: int = 2) -> List[Dict]:
    """爬取 Threads 用戶帳號的帖子 - 增強版（含重試機制）"""
    url = normalize_url(url)
    username = url.split("@")[-1].rstrip("/") if "@" in url else "unknown"
    
    # 🆕 NEW: 根據帳號類型調整超時設定 - 🚀 小帳號優化版
    is_large_account = username.lower() in ['instagram', 'meta', 'zuck', 'threads']
    
    if is_large_account:
        page_timeout = 35000  # 大帳號：35秒
        network_timeout = 20000  # 大帳號：20秒
    else:
        # 🚀 小帳號快速模式
        page_timeout = 20000  # 小帳號：20秒（快很多）
        network_timeout = 12000  # 小帳號：12秒（快很多）
    
    if signal:
        signal.emit(f"爬取 {url} {'（大帳號模式）' if is_large_account else ''}")
    else:
        print(f"爬取 {url} {'（大帳號模式）' if is_large_account else ''}")
    
    # 🆕 NEW: 重試機制
    last_error = None
    for attempt in range(retry_count + 1):
        if attempt > 0:
            if signal:
                signal.emit(f"第 {attempt + 1} 次嘗試爬取 {username}")
            else:
                print(f"第 {attempt + 1} 次嘗試爬取 {username}")
            
            # 重試前等待 - 🚀 優化：減少延遲
            await asyncio.sleep(1 * attempt)  # 🚀 減少：2*attempt → 1*attempt
        
        async with async_playwright() as p:
            # 使用無痕模式啟動瀏覽器，確保不會載入已保存的cookies
            browser = await p.chromium.launch(headless=not debug)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
                is_mobile=False,
                locale="zh-TW",
                viewport={"width": 1280, "height": 900},
                timezone_id="Asia/Taipei"
            )
            
            # 不再載入任何cookie以確保使用無痕模式
            if signal:
                signal.emit("使用無痕模式瀏覽，不會登入到任何帳號")
            else:
                print("使用無痕模式瀏覽，不會登入到任何帳號")
            
            page = await context.new_page()
            
            try:
                # 🔧 IMPROVE: 使用適應性超時
                if signal:
                    signal.emit(f"正在載入頁面（超時：{page_timeout/1000}秒）...")
                else:
                    print(f"正在載入頁面（超時：{page_timeout/1000}秒）...")
                
                # 訪問目標頁面
                await page.goto(url, timeout=page_timeout)
                
                # 等待頁面加載，使用調整後的超時時間
                if signal:
                    signal.emit(f"等待網路穩定（超時：{network_timeout/1000}秒）...")
                else:
                    print(f"等待網路穩定（超時：{network_timeout/1000}秒）...")
                
                await page.wait_for_load_state("networkidle", timeout=network_timeout)
                
                # 額外等待一些常見的 Threads 頁面元素，增加成功率
                try:
                    await page.wait_for_selector('[role="article"]', timeout=8000 if is_large_account else 5000)
                    if signal:
                        signal.emit("✅ 找到帖子容器")
                    else:
                        print("✅ 找到帖子容器")
                except:
                    try:
                        await page.wait_for_selector('.x1i10hfl', timeout=8000 if is_large_account else 5000)
                        if signal:
                            signal.emit("✅ 找到替代帖子容器")
                        else:
                            print("✅ 找到替代帖子容器")
                    except:
                        if signal:
                            signal.emit("⚠️ 無法找到帖子容器，但會嘗試繼續")
                        else:
                            print("⚠️ 無法找到帖子容器，但會嘗試繼續")
                
                if signal:
                    signal.emit("頁面載入完成，開始滾動載入更多內容...")
                else:
                    print("頁面載入完成，開始滾動載入更多內容...")
                
                # 設定最大滾動次數 - 大帳號增加滾動次數
                max_scroll_count = scroll_count + 2 if is_large_account else scroll_count
                
                # 滾動页面和检查是否有足够的帖子
                posts_found = False
                current_items_count = 0
                
                for i in range(max_scroll_count):
                    # 滚动到页面底部
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    
                    # 等待加載更多內容 - 🚀 優化：減少等待時間
                    wait_time = 1.5 if is_large_account else 1.0  # 🚀 減少：2.0→1.5秒（大帳號），1.5→1.0秒（一般）
                    await asyncio.sleep(wait_time)
                    
                    # 每隔几次滚动检查一下已找到的帖子数量
                    if i % 2 == 0 or i >= max_scroll_count-1:
                        # 检查当前页面中有多少帖子项
                        try:
                            items_count = await page.evaluate("""
                            (function() {
                                let postContainers = document.querySelectorAll('[role="article"]');
                                if (postContainers.length === 0) {
                                    postContainers = document.querySelectorAll('.x1i10hfl');
                                }
                                if (postContainers.length === 0) {
                                    // 嘗試其他可能的選擇器
                                    postContainers = document.querySelectorAll('div[tabindex="0"]');
                                }
                                return postContainers.length;
                            })()
                            """)
                            
                            if items_count > current_items_count:
                                if signal:
                                    signal.emit(f"已滾動 {i+1} 次，當前找到約 {items_count} 個項目")
                                else:
                                    print(f"已滾動 {i+1} 次，當前找到約 {items_count} 個項目")
                                current_items_count = items_count
                            
                            # 如果找到的帖子数量已经足够，可以提前结束滚动
                            if items_count >= target_post_count:
                                posts_found = True
                                if signal:
                                    signal.emit(f"已找到足够数量的帖子 ({items_count}个)，停止滚动")
                                else:
                                    print(f"已找到足够数量的帖子 ({items_count}个)，停止滚动")
                                break
                                
                            # 如果連續兩次檢查帖子數量沒有增加，提前結束滾動
                            if i > 1 and items_count <= current_items_count:
                                if signal:
                                    signal.emit(f"帖子數量沒有增加，停止滾動")
                                else:
                                    print(f"帖子數量沒有增加，停止滾動")
                                break
                            
                        except Exception as e:
                            if debug:
                                if signal:
                                    signal.emit(f"檢查帖子數量時出錯: {str(e)}")
                                else:
                                    print(f"檢查帖子數量時出錯: {str(e)}")
                    
                    # 显示进度
                    if i % 2 == 0:
                        if signal:
                            signal.emit(f"已滾動 {i+1}/{max_scroll_count} 次")
                        else:
                            print(f"已滾動 {i+1}/{max_scroll_count} 次")
                
                # 在收集HTML前再等待一段時間以確保頁面穩定 - 🚀 優化
                final_wait = 1.0 if is_large_account else 0.5  # 🚀 減少：2.0→1.0秒（大帳號），1.0→0.5秒（一般）
                await asyncio.sleep(final_wait)
                
                html = await page.content()
                
                # 在調試模式下保存HTML
                if debug:
                    filename = f"threads_page_{username}_{attempt+1}.html"
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(html)
                    if signal:
                        signal.emit(f"已保存頁面HTML到 {filename}")
                    else:
                        print(f"已保存頁面HTML到 {filename}")
                
                await browser.close()
                
                # 成功獲取HTML，跳出重試循環
                break
                
            except Exception as e:
                error_msg = f"第 {attempt + 1} 次嘗試失敗 - {username}: {str(e)}"
                last_error = e
                
                if signal:
                    signal.emit(error_msg)
                else:
                    print(error_msg)
                
                await browser.close()
                
                # 如果這是最後一次嘗試，不再重試
                if attempt >= retry_count:
                    if signal:
                        signal.emit(f"❌ {username} 爬取失敗：所有重試次數已用完")
                    else:
                        print(f"❌ {username} 爬取失敗：所有重試次數已用完")
                    return []
                
                # 重試前的等待時間
                await asyncio.sleep(1 + attempt)
    
    # 從 HTML 解析數據
    selector = Selector(text=html)
    hidden_scripts = selector.css('script[type="application/json"][data-sjs]::text').getall()
    
    if signal:
        signal.emit(f"找到 {len(hidden_scripts)} 個隱藏腳本")
    
    thread_items = []
    
    # 尋找包含帖子數據的腳本
    for i, js in enumerate(hidden_scripts):
        if '"thread_items"' in js or '"post"' in js or '"caption"' in js:
            try:
                data = json.loads(js)
                
                # 使用nested_lookup查找thread_items
                items = nested_lookup("thread_items", data)
                if items:
                    flat_items = []
                    for item_group in items:
                        if isinstance(item_group, list):
                            flat_items.extend(item_group)
                        elif isinstance(item_group, dict):
                            flat_items.append(item_group)
                    
                    if flat_items:
                        thread_items = flat_items
                        break
                
            except Exception as e:
                if signal:
                    signal.emit(f"解析腳本 {i} 時出錯: {str(e)}")
                else:
                    print(f"解析腳本 {i} 時出錯: {str(e)}")
    
    if not thread_items:
        if signal:
            signal.emit("未找到帖子數據，嘗試備用方法...")
        else:
            print("未找到帖子數據，嘗試備用方法...")
        
        # 嘗試備用方法：直接在所有腳本中尋找post對象
        posts_data = []
        for i, js in enumerate(hidden_scripts):
            if '"post"' in js.lower():
                try:
                    data = json.loads(js)
                    posts = nested_lookup("post", data)
                    for post in posts:
                        if isinstance(post, dict) and "caption" in post:
                            posts_data.append({"post": post})
                except:
                    pass
        
        if posts_data:
            thread_items = posts_data
            if signal:
                signal.emit(f"使用備用方法找到 {len(posts_data)} 個帖子")
            else:
                print(f"使用備用方法找到 {len(posts_data)} 個帖子")
    
    # 解析帖子數據
    parsed_posts = []
    for item in thread_items:
        post_data = parse_thread_item(item, debug, signal)
        if post_data:
            parsed_posts.append(post_data)
    
    if signal:
        signal.emit(f"共解析出 {len(parsed_posts)} 個帖子")
    else:
        print(f"共解析出 {len(parsed_posts)} 個帖子")
    
    return parsed_posts

def parse_thread_item(item: Dict, debug: bool = False, signal=None) -> Dict:
    """解析帖子數據項"""
    try:
        # 處理不同格式的帖子數據
        post = None
        
        # 標準格式
        if "post" in item:
            post = item["post"]
        # 備用格式1
        elif "thread_items_connection" in item and "edges" in item["thread_items_connection"]:
            for edge in item["thread_items_connection"]["edges"]:
                if "node" in edge and "post" in edge["node"]:
                    post = edge["node"]["post"]
                    break
        # 備用格式2
        elif "items" in item and isinstance(item["items"], list):
            for sub_item in item["items"]:
                if "post" in sub_item:
                    post = sub_item["post"]
                    break
        
        if not post:
            return {}
        
        # 提取帖子ID
        post_id = post.get("id", "")
        if not post_id:
            return {}
        
        # 提取用戶名
        username = ""
        if "user" in post:
            username = post["user"].get("username", "")
        elif "code" in post:
            username = post.get("code", "").split("_")[0]
        
        # 提取文本內容
        text = ""
        if "caption" in post:
            caption = post["caption"]
            if isinstance(caption, dict) and "text" in caption:
                text = caption["text"]
            elif isinstance(caption, str):
                text = caption
        
        # 提取創建時間
        created_at = ""
        if "taken_at" in post:
            timestamp = post["taken_at"]
            if isinstance(timestamp, int):
                created_at = datetime.fromtimestamp(timestamp).isoformat()
        
        # 提取互動數據
        like_count = post.get("like_count", 0)
        share_count = post.get("share_count", 0)
        reply_count = post.get("reply_count", 0)
        repost_count = post.get("repost_count", 0)
        
        # 提取发布平台
        published_on = 1  # 1 = Threads
        
        # 提取媒體URL
        media_urls = extract_media_urls(item, post, debug, signal)
        media_urls_str = json.dumps(media_urls, ensure_ascii=False) if media_urls else ""
        
        # 記錄添加時間
        added_time = datetime.now().isoformat()
        
        # 提取hashtags
        hashtags = []
        if text:
            words = text.split()
            for word in words:
                if word.startswith('#'):
                    # 移除可能的標點符號
                    tag = word.rstrip('.,;:!?)"\'')
                    if len(tag) > 1:  # 確保不只是一個 # 符號
                        hashtags.append(tag[1:])  # 移除 # 符號
        
        hashtags_json = json.dumps(hashtags, ensure_ascii=False) if hashtags else ""
        
        return {
            "id": post_id,
            "username": username,
            "text": text,
            "created_at": created_at,
            "published_on": published_on,
            "like_count": like_count,
            "reply_count": reply_count,
            "repost_count": repost_count,
            "share_count": share_count,
            "media_urls": media_urls_str,
            "added_time": added_time,
            "hashtags": hashtags_json,
            "is_deleted": 0,
            "is_favorite": 0
        }
    
    except Exception as e:
        if debug:
            error_msg = f"解析帖子時出錯: {str(e)}\n{traceback.format_exc()}"
            if signal:
                signal.emit(error_msg)
            else:
                print(error_msg)
        return {}

def extract_media_urls(item: Dict, post: Optional[Dict], debug: bool = False, signal=None) -> List[str]:
    """從帖子數據中提取媒體URL，只保存最大尺寸的圖片"""
    media_urls = []
    
    try:
        # 檢查post是否為None
        if not post:
            return []
        
        # 修正1: 只有當carousel_media有內容時才處理
        if "carousel_media" in post and post["carousel_media"]:  # 增加非空檢查
            for media in post["carousel_media"]:
                if "image_versions2" in media and "candidates" in media["image_versions2"]:
                    candidates = media["image_versions2"]["candidates"]
                    if candidates:
                        # 取得最大尺寸的圖片URL
                        largest_image = get_largest_image_url(candidates)
                        if largest_image:
                            media_urls.append(largest_image)
                
                elif "video_versions" in media:
                    for video in media["video_versions"]:
                        if "url" in video:
                            media_urls.append(video["url"])
                            break
        
        # 修正2: 改用 if 而不是 elif，確保總是檢查單一圖片
        if "image_versions2" in post and "candidates" in post["image_versions2"]:
            candidates = post["image_versions2"]["candidates"]
            if candidates:
                # 取得最大尺寸的圖片URL
                largest_image = get_largest_image_url(candidates)
                if largest_image:
                    media_urls.append(largest_image)
        
        # 修正3: 改用 if 而不是 elif，確保總是檢查視頻
        if "video_versions" in post and post["video_versions"]:
            for video in post["video_versions"]:
                if "url" in video:
                    media_urls.append(video["url"])
                    break
        
        # 備用方法：使用nested_lookup查找URL
        if not media_urls:
            # 在item中查找所有可能的图片url
            image_candidates = nested_lookup("candidates", item)
            for candidates_list in image_candidates:
                if isinstance(candidates_list, list) and candidates_list:
                    # 對每組candidates也只取最大尺寸
                    largest_image = get_largest_image_url(candidates_list)
                    if largest_image:
                        media_urls.append(largest_image)
            
            # 在item中查找所有可能的视频url
            video_versions = nested_lookup("video_versions", item)
            for versions_list in video_versions:
                if isinstance(versions_list, list) and versions_list:
                    for version in versions_list:
                        if isinstance(version, dict) and "url" in version:
                            media_urls.append(version["url"])
        
        # 去重
        media_urls = list(dict.fromkeys(media_urls))
        
        if debug and not media_urls:
            if signal:
                signal.emit("警告：找不到媒體URL")
            else:
                print("警告：找不到媒體URL")
        
        return media_urls
    
    except Exception as e:
        if debug:
            error_msg = f"提取媒體URL時出錯: {str(e)}"
            if signal:
                signal.emit(error_msg)
            else:
                print(error_msg)
        return []

def get_largest_image_url(candidates: List[Dict]) -> Optional[str]:
    """從候選項中選擇最大尺寸且未裁切的圖片URL"""
    if not candidates:
        return None
    
    try:
        import re  # 🔧 修復：將import移到函數開頭
        
        # 如果只有一張圖，直接返回
        if len(candidates) == 1:
            return candidates[0].get("url")
        
        # 找出最大尺寸且質量最好的圖片
        best_candidate = None
        max_score = 0
        
        for candidate in candidates:
            if not isinstance(candidate, dict) or "url" not in candidate:
                continue
            
            url = candidate["url"]
            width = candidate.get("width", 0)
            height = candidate.get("height", 0)
            area = width * height
            
            # 如果沒有尺寸信息，從URL中提取
            if area == 0:
                size_match = re.search(r'(\d+)x(\d+)', url)
                if size_match:
                    width = int(size_match.group(1))
                    height = int(size_match.group(2))
                    area = width * height
            
            # 計算圖片質量評分
            score = area  # 基礎分數是面積
            
            # 分析URL中的質量指標，避免選擇裁切過的圖片
            if 'stp=' in url:
                # 檢查是否為裁切圖片（通常有 c 參數）
                if re.search(r'stp=c\d+\.\d+\.\d+\.\d+', url):
                    score *= 0.3  # 大幅降低裁切圖片的分數
                    # �� SIMPLIFY: 註釋掉冗長輸出
                    # print(f"🔍 檢測到裁切圖片: {url[:100]}...")
                elif 'dst-jpg_e35' in url or 'dst-jpg_e15' in url:
                    score *= 1.2  # 提升高品質編碼的分數
                elif 'dst-webp' in url and 'c' not in url:
                    score *= 1.1  # WebP格式稍微提升分數
            
            # 避免明顯的縮略圖
            if any(indicator in url for indicator in ['_s.jpg', '_t.jpg']):
                score *= 0.2  # 大幅降低縮略圖分數
                # 🔧 SIMPLIFY: 註釋掉冗長輸出
                # print(f"🔍 檢測到縮略圖: {url[:100]}...")
            elif '_n.jpg' in url:
                score *= 0.9  # 稍微降低標準格式分數
            
            # 偏好較大的尺寸
            if area > 1000000:  # 大於100萬像素
                score *= 1.3
            elif area > 500000:  # 大於50萬像素
                score *= 1.1
            
            # 🔧 SIMPLIFY: 註釋掉冗長輸出
            # print(f"🔍 圖片評分: {score:.0f}, 尺寸: {width}x{height}, URL: {url[:80]}...")
            
            # 更新最佳候選項
            if score > max_score:
                max_score = score
                best_candidate = candidate
        
        # 如果找不到最佳候選項，返回第一張
        if best_candidate is None:
            print("⚠️ 未找到最佳候選項，使用第一張圖片")
            best_candidate = candidates[0]
        else:
            final_url = best_candidate.get("url", "")
            final_width = best_candidate.get("width", 0)
            final_height = best_candidate.get("height", 0)
            # 🔧 SIMPLIFY: 註釋掉冗長輸出
            # print(f"✅ 選擇最佳圖片: {final_width}x{final_height}, 評分: {max_score:.0f}")
            # print(f"   URL: {final_url[:100]}...")
        
        return best_candidate.get("url")
        
    except Exception as e:
        print(f"❌ 選擇最大圖片時出錯: {e}")
        # 如果出錯，返回第一張圖片的URL
        return candidates[0].get("url") if candidates else None

async def scrape_batch(urls: List[str], n_posts_per_account: int = 20, 
                     debug: bool = False, signal=None, scroll_count: int = 5,
                     max_concurrent: int = 10, startup_delay: float = 0.1,
                     batch_delay: float = 1.0) -> List[Dict]:
    """批量爬取多個帳號的Threads帖子 - 優化版
    
    Args:
        urls: 要爬取的帳號URL列表
        n_posts_per_account: 每個帳號爬取的帖子數
        debug: 調試模式
        signal: 信號發送器
        scroll_count: 滾動次數
        max_concurrent: 最大並發數（新增）
        startup_delay: 任務啟動延遲（優化）
        batch_delay: 批次間延遲（優化）
    """
    all_posts = []
    
    # 初始化帳號管理器，用於更新帳號統計
    account_manager = CrawlerAccountManager()
    
    # 並行處理多個帳號
    async def process_account(url, index):
        if signal:
            signal.emit(f"處理第 {index+1}/{len(urls)} 個帳號: {url}")
        else:
            print(f"處理第 {index+1}/{len(urls)} 個帳號: {url}")
        
        username = url.split("@")[-1].rstrip("/") if "@" in url else f"account_{index+1}"
        
        try:
            # 🆕 NEW: 使用增強版爬取函數（含重試機制）
            posts = await scrape_thread(
                url=url, 
                debug=debug, 
                signal=signal, 
                scroll_count=scroll_count,
                target_post_count=n_posts_per_account,
                retry_count=2  # 每個帳號重試2次
            )
            
            if posts:
                if signal:
                    signal.emit(f"✅ {username}: 成功爬取 {len(posts)} 篇帖子")
                else:
                    print(f"✅ {username}: 成功爬取 {len(posts)} 篇帖子")
                
                # 記錄成功結果
                return {
                    'status': 'success',
                    'username': username,
                    'url': url,
                    'posts_count': len(posts),
                    'posts': posts
                }
            else:
                if signal:
                    signal.emit(f"⚠️ {username}: 未找到帖子")
                else:
                    print(f"⚠️ {username}: 未找到帖子")
                
                # 記錄無帖子結果
                return {
                    'status': 'no_posts',
                    'username': username,
                    'url': url,
                    'posts_count': 0,
                    'posts': [],
                    'error': '未找到帖子'
                }
        
        except Exception as e:
            error_msg = f"❌ {username}: 爬取失敗 - {str(e)}"
            if signal:
                signal.emit(error_msg)
            else:
                print(error_msg)
            
            # 記錄失敗結果
            return {
                'status': 'failed',
                'username': username,
                'url': url,
                'posts_count': 0,
                'posts': [],
                'error': str(e)
            }

    # 🚀 優化：使用信號量控制並發數，避免過度並發
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def process_account_with_semaphore(url, index):
        async with semaphore:
            return await process_account(url, index)
    
    # 🚀 優化：減少啟動延遲，使用更智能的延遲策略
    tasks = []
    for i, url in enumerate(urls):
        # 只在前幾個任務之間添加小延遲，避免瞬間爆發
        if i < 3:
            await asyncio.sleep(startup_delay)
        tasks.append(process_account_with_semaphore(url, i))
    
    # 🚀 並發執行所有任務
    if signal:
        signal.emit(f"🚀 開始並發爬取 {len(urls)} 個帳號（最大並發: {max_concurrent}）")
    else:
        print(f"🚀 開始並發爬取 {len(urls)} 個帳號（最大並發: {max_concurrent}）")
    
    # 等待所有任務完成
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 🆕 NEW: 處理結果統計
    all_posts = []
    successful_accounts = []
    failed_accounts = []
    no_posts_accounts = []
    
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            username = urls[i].split("@")[-1].rstrip("/") if "@" in urls[i] else f"account_{i+1}"
            failed_accounts.append(username)
            if signal:
                signal.emit(f"❌ 帳號 {username} 處理出錯: {result}")
            else:
                print(f"❌ 帳號 {username} 處理出錯: {result}")
        elif isinstance(result, dict):
            status = result.get('status', 'unknown')
            username = result.get('username', 'unknown')
            posts = result.get('posts', [])
            
            if status == 'success':
                successful_accounts.append(username)
                all_posts.extend(posts)
            elif status == 'no_posts':
                no_posts_accounts.append(username)
            elif status == 'failed':
                failed_accounts.append(username)
        else:
            # 處理舊格式（直接返回帖子列表）
            if isinstance(result, list):
                all_posts.extend(result)
    
    # 🆕 NEW: 統計摘要
    total_posts = len(all_posts)
    total_accounts = len(urls)
    success_count = len(successful_accounts)
    failed_count = len(failed_accounts)
    no_posts_count = len(no_posts_accounts)
    
    if signal:
        signal.emit(f"批次處理完成：")
        signal.emit(f"  ✅ 成功：{success_count} 個帳號")
        signal.emit(f"  ❌ 失敗：{failed_count} 個帳號")
        signal.emit(f"  ⚠️ 無帖子：{no_posts_count} 個帳號")
        signal.emit(f"  📊 總帖子：{total_posts} 篇")
    else:
        print(f"批次處理完成：")
        print(f"  ✅ 成功：{success_count} 個帳號 ({', '.join(successful_accounts) if successful_accounts else '無'})")
        print(f"  ❌ 失敗：{failed_count} 個帳號 ({', '.join(failed_accounts) if failed_accounts else '無'})")
        print(f"  ⚠️ 無帖子：{no_posts_count} 個帳號 ({', '.join(no_posts_accounts) if no_posts_accounts else '無'})")
        print(f"  📊 總帖子：{total_posts} 篇")
    
    # 🔧 等待批次間延遲（turbo模式縮短）
    if batch_delay > 0:
        await asyncio.sleep(batch_delay)
    
    # 🆕 NEW: 返回包含統計信息的結果
    return {
        'posts': all_posts,
        'statistics': {
            'total_accounts': total_accounts,
            'successful_accounts': successful_accounts,
            'failed_accounts': failed_accounts,
            'no_posts_accounts': no_posts_accounts,
            'success_count': success_count,
            'failed_count': failed_count,
            'no_posts_count': no_posts_count,
            'total_posts': total_posts
        }
    }

# 新增函數：從資料庫獲取爬蟲帳號並執行爬取
async def scrape_from_database(category: Optional[str] = None, 
                              n_accounts: int = 10, 
                              n_posts_per_account: int = 20,
                              min_success_rate: float = 0.3,
                              debug: bool = False, 
                              signal=None) -> List[Dict]:
    """從資料庫獲取爬蟲帳號並執行爬取"""
    # 獲取帳號
    manager = CrawlerAccountManager()
    accounts = manager.get_account_usernames(
        category=category,
        active_only=True,
        min_success_rate=min_success_rate,
        limit=n_accounts
    )
    manager.close()
    
    if not accounts:
        if signal:
            signal.emit("資料庫中沒有符合條件的爬蟲帳號")
        else:
            print("資料庫中沒有符合條件的爬蟲帳號")
        return []
    
    if signal:
        signal.emit(f"從資料庫中選取了 {len(accounts)} 個帳號進行爬取")
    else:
        print(f"從資料庫中選取了 {len(accounts)} 個帳號進行爬取")
    
    # 將帳號轉換為URL
    urls = [normalize_url(username) for username in accounts]
    
    # 執行爬取
    return await scrape_batch(
        urls=urls,
        n_posts_per_account=n_posts_per_account,
        debug=debug,
        signal=signal
    )

# 新增函數：將爬取的帖子儲存到數據庫
def save_posts_to_database(posts: List[Dict]) -> Tuple[int, int]:
    """將爬取的帖子儲存到數據庫，返回(保存的貼文數, 爆文數)"""
    if not posts:
        return 0, 0
        
    db = ThreadsDatabase()
    saved_count = db.add_batch_posts(posts)
    
    # 獲取新增的爆文數量
    viral_posts = [p for p in posts if p.get("like_count", 0) >= 1000]
    viral_count = len(viral_posts)
    
    db.close()
    return saved_count, viral_count

# 新增函數：完整爬蟲流程
async def run_crawler_pipeline(accounts_file: Optional[str] = None,
                               category: Optional[str] = None,
                               n_accounts: int = 10,
                               n_posts_per_account: int = 20,
                               batch_account_limit: int = 10,
                               debug: bool = False,
                               signal=None,
                               max_concurrent: int = None,
                               enable_turbo_mode: bool = True) -> Dict:
    """執行完整的爬蟲流程，包括帳號獲取、爬取和儲存 - 高速優化版

    Args:
        accounts_file: 帳號檔案路徑
        category: 帳號類別篩選
        n_accounts: 要處理的帳號數量限制
        n_posts_per_account: 每個帳號爬取的帖子數量
        batch_account_limit: 每批處理的帳號數量
        debug: 是否啟用除錯模式
        signal: 進度信號（GUI模式）
        max_concurrent: 最大並發數（新增）🚀
        enable_turbo_mode: 啟用turbo模式（減少延遲）🚀

    Returns:
        Dict: 包含爬取統計信息的字典
    """
    start_time = time.time()
    posts = []
    
    # 🚀 智能批次大小調整（針對大規模爬取）
    total_accounts = 0
    if accounts_file and os.path.exists(accounts_file):
        with open(accounts_file, 'r', encoding='utf-8') as f:
            total_accounts = len([line.strip() for line in f if line.strip() and not line.strip().startswith('#')])
    
    # 🔧 IMPROVE: 根據總帳號數智能調整批次大小
    if total_accounts > 200:
        # 大規模爬取：保守批次大小
        recommended_batch = min(15, batch_account_limit)
        recommended_concurrent = min(8, max_concurrent or 10)
        if signal:
            signal.emit(f"🎯 檢測到大規模爬取（{total_accounts}個帳號），推薦批次大小：{recommended_batch}，並發數：{recommended_concurrent}")
        else:
            print(f"🎯 檢測到大規模爬取（{total_accounts}個帳號），推薦批次大小：{recommended_batch}，並發數：{recommended_concurrent}")
        batch_account_limit = recommended_batch
        max_concurrent = recommended_concurrent
    elif total_accounts > 100:
        # 中規模爬取：適中批次大小
        recommended_batch = min(25, batch_account_limit)
        recommended_concurrent = min(12, max_concurrent or 15)
        if signal:
            signal.emit(f"📊 中規模爬取（{total_accounts}個帳號），推薦批次大小：{recommended_batch}，並發數：{recommended_concurrent}")
        else:
            print(f"📊 中規模爬取（{total_accounts}個帳號），推薦批次大小：{recommended_batch}，並發數：{recommended_concurrent}")
        batch_account_limit = recommended_batch
        max_concurrent = recommended_concurrent
    
    # 🚀 智能並發數設定
    if max_concurrent is None:
        max_concurrent = min(batch_account_limit * 2, 20)  # 提高默認並發數
    
    # 🚀 Turbo模式參數
    if enable_turbo_mode:
        startup_delay = 0.05  # 更小的啟動延遲
        batch_delay = 1.0     # 更小的批次延遲
        scroll_count = 3      # 減少滾動次數，提高速度
    else:
        startup_delay = 0.1
        batch_delay = 3.0
        scroll_count = 5
    
    # 確定要使用的帳號來源
    if accounts_file and os.path.exists(accounts_file):
        # 從文件載入帳號並導入到資料庫
        usernames = load_accounts_from_file(accounts_file)
        # 直接使用所有從文件載入的帳號，不再進行篩選
        urls = [normalize_url(username) for username in usernames]
        
        if signal:
            signal.emit(f"📁 從文件 {accounts_file} 載入了 {len(urls)} 個帳號")
        else:
            print(f"📁 從文件 {accounts_file} 載入了 {len(urls)} 個帳號")
        
        # 🚀 優化：使用更大的批次大小，減少批次數量
        effective_batch_size = min(max_concurrent, len(urls))
        
        if signal:
            signal.emit(f"⚡ 設置併發爬取批量大小為: {effective_batch_size} (Turbo: {'ON' if enable_turbo_mode else 'OFF'})")
        else:
            print(f"⚡ 設置併發爬取批量大小為: {effective_batch_size} (Turbo: {'ON' if enable_turbo_mode else 'OFF'})")
        
        # 🚀 優化：智能分批策略
        posts = []
        total_batches = (len(urls) + effective_batch_size - 1) // effective_batch_size
        
        for i in range(0, len(urls), effective_batch_size):
            batch_urls = urls[i:i+effective_batch_size]
            batch_num = i // effective_batch_size + 1
            
            if signal:
                signal.emit(f"🚀 處理批次 {batch_num}/{total_batches}，包含 {len(batch_urls)} 個帳號")
            else:
                print(f"🚀 處理批次 {batch_num}/{total_batches}，包含 {len(batch_urls)} 個帳號")
            
            # 🆕 NEW: 大規模爬取時添加批次前準備
            if total_accounts > 100 and batch_num > 1:
                if signal:
                    signal.emit(f"⏳ 批次間休息{3 if total_accounts > 200 else 2}秒，防止系統過載...")
                else:
                    print(f"⏳ 批次間休息{3 if total_accounts > 200 else 2}秒，防止系統過載...")
                await asyncio.sleep(3 if total_accounts > 200 else 2)
                
                # 🔧 強制垃圾回收（大規模爬取專用）
                import gc
                gc.collect()
            
            batch_posts = await scrape_batch(
                urls=batch_urls,
                n_posts_per_account=n_posts_per_account,
                debug=debug,
                signal=signal,
                scroll_count=scroll_count,
                max_concurrent=max_concurrent,
                startup_delay=startup_delay,
                batch_delay=batch_delay
            )
            
            # 🆕 NEW: 處理新的批次返回格式
            if isinstance(batch_posts, dict):
                # 新格式：包含統計信息
                batch_post_list = batch_posts.get('posts', [])
                posts.extend(batch_post_list)
                
                # 記錄批次統計
                batch_stats = batch_posts.get('statistics', {})
                if signal:
                    signal.emit(f"批次 {batch_num} 完成：{batch_stats.get('success_count', 0)} 成功，{batch_stats.get('failed_count', 0)} 失敗")
                else:
                    print(f"批次 {batch_num} 完成：{batch_stats.get('success_count', 0)} 成功，{batch_stats.get('failed_count', 0)} 失敗")
            else:
                # 舊格式：直接是帖子列表
                posts.extend(batch_posts)
            
            # 🚀 優化：減少批次間等待時間
            if i + effective_batch_size < len(urls):
                await asyncio.sleep(batch_delay)
    elif category or not accounts_file:
        # 從資料庫載入帳號
        posts = await scrape_from_database(
            category=category,
            n_accounts=n_accounts,
            n_posts_per_account=n_posts_per_account,
            debug=debug,
            signal=signal
        )
    else:
        if signal:
            signal.emit(f"❌ 找不到帳號文件: {accounts_file}")
        else:
            print(f"❌ 找不到帳號文件: {accounts_file}")
        return {
            'total_posts': 0,
            'saved_posts': 0,
            'viral_posts': 0,
            'execution_time': 0,
            'error': f'找不到帳號文件: {accounts_file}'
        }
    
    if signal:
        signal.emit(f"✅ 總計已爬取 {len(posts)} 篇帖子")
    else:
        print(f"✅ 總計已爬取 {len(posts)} 篇帖子")
    
    # 儲存到資料庫
    saved_posts, viral_posts = save_posts_to_database(posts)
    
    execution_time = time.time() - start_time
    
    if signal:
        signal.emit(f"爬蟲流程完成，總耗時 {execution_time:.1f} 秒")
    else:
        print(f"爬蟲流程完成，總耗時 {execution_time:.1f} 秒")
    
    return {
        'total_posts': len(posts),
        'saved_posts': saved_posts,
        'viral_posts': viral_posts,
        'execution_time': execution_time
    }
