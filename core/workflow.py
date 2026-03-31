#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 工作流程管理模組
協調不同模組的執行順序
"""

import os
import sys
import asyncio
import logging
from typing import List, Dict, Optional, Union, Any
from datetime import datetime
import time

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("workflow")

def run_crawler_workflow(accounts_file: Optional[str] = None, 
                        category: Optional[str] = None,
                        max_posts: int = 20,
                        batch_account_limit: int = 10,
                        debug: bool = False,
                        enable_media_download: bool = True,
                        min_likes_for_media: int = 1000,
                        max_concurrent: int = None,
                        enable_turbo_mode: bool = True) -> bool:
    """
    運行爬取資料工作流程（支線一）- 高速優化版
    
    Args:
        accounts_file: 包含帳號清單的文件路徑
        category: 帳號類別 (從資料庫讀取時使用)
        max_posts: 每個帳號最多爬取的帖子數量
        batch_account_limit: 併發爬取的批量大小
        debug: 是否開啟調試模式
        enable_media_download: 是否啟用媒體下載
        min_likes_for_media: 媒體下載的最低讚數門檻
        max_concurrent: 最大並發數（優化參數）🚀 NEW
        enable_turbo_mode: 啟用turbo模式（減少延遲）🚀 NEW
        
    Returns:
        bool: 工作流程是否成功完成
    """
    try:
        # 導入必要模組
        from database.models import ThreadsDatabase
        from crawlers.threads_crawler import run_crawler_pipeline
        
        logger.info(f"開始執行爬取資料工作流程（支線一）- 高速優化版")
        logger.info(f"併發爬取批量大小: {batch_account_limit}")
        logger.info(f"最大並發數: {max_concurrent or 'Auto'}")
        logger.info(f"Turbo模式: {'啟用' if enable_turbo_mode else '禁用'}")
        logger.info(f"媒體下載: {'啟用' if enable_media_download else '禁用'}")
        
        # 確保資料庫已初始化
        db = ThreadsDatabase()
        db.close()
        
        # 執行爬蟲流程
        # 由於run_crawler_pipeline是非同步函數，我們需要使用asyncio來運行它
        results = asyncio.run(run_crawler_pipeline(
            accounts_file=accounts_file,
            category=category,
            n_posts_per_account=max_posts,
            batch_account_limit=batch_account_limit,
            debug=debug,
            signal=None,  # CLI模式下不使用信號
            max_concurrent=max_concurrent,  # 🚀 NEW: 傳遞並發參數
            enable_turbo_mode=enable_turbo_mode  # 🚀 NEW: 傳遞turbo模式
        ))
        
        # 輸出爬蟲階段結果
        logger.info(f"爬取資料工作流程完成")
        logger.info(f"共爬取了 {results['total_posts']} 篇帖子")
        logger.info(f"成功儲存 {results['saved_posts']} 篇帖子")
        logger.info(f"其中包含 {results['viral_posts']} 篇爆文")
        logger.info(f"執行時間: {results['execution_time']:.2f} 秒")
        
        # 🆕 NEW: 檢查是否有帖子需要下載媒體（智能觸發）
        db = ThreadsDatabase()
        pending_downloads = db.get_pending_media_downloads()
        
        if pending_downloads:
            print(f"🎯 智能檢測：發現 {len(pending_downloads)} 個帖子需要下載媒體")
            
            # 統計不同觸發原因
            status_change_count = len([p for p in pending_downloads if p['became_viral']])
            incomplete_count = len([p for p in pending_downloads if not p['became_viral']])
            
            if status_change_count > 0:
                print(f"   📈 {status_change_count} 個帖子首次成為爆文")
            if incomplete_count > 0:
                print(f"   🔄 {incomplete_count} 個爆文媒體下載不完整")
            
            # 轉換為媒體處理器需要的格式
            posts_for_media = []
            for item in pending_downloads:
                post = item['post']
                posts_for_media.append({
                    'id': post.get('id'),
                    'username': post.get('username'),
                    'like_count': post.get('like_count'),
                    'media_urls': post.get('media_urls', [])
                })
            
            # 執行智能媒體下載
            if enable_media_download and posts_for_media:
                print(f"\n🎬 === 智能媒體下載階段 ===")
                print(f"處理 {len(posts_for_media)} 個需要媒體下載的帖子...")
                
                try:
                    from tools.batch_media_processor import BatchMediaProcessor
                    media_processor = BatchMediaProcessor()
                    
                    media_start_time = time.time()
                    media_results = media_processor.process_posts(posts_for_media, dry_run=False)
                    media_execution_time = time.time() - media_start_time
                    
                    media_downloads = media_results.get('total_downloaded', 0)
                    media_failed = media_results.get('total_failed', 0)
                    
                    print(f"智能媒體下載完成：")
                    print(f"  ✅ 成功下載: {media_downloads} 個媒體")
                    print(f"  ❌ 下載失敗: {media_failed} 個媒體")
                    print(f"  ⏱️  執行時間: {media_execution_time:.2f} 秒")
                    
                    # 更新結果
                    results['media_downloads'] = media_downloads
                    results['media_failed'] = media_failed
                    results['media_execution_time'] = media_execution_time
                    
                    logger.info(f"📷 智能媒體下載結果: {media_downloads} 個成功, {media_failed} 個失敗")
                    
                except Exception as e:
                    print(f"❌ 智能媒體下載過程出錯: {e}")
                    logger.error(f"智能媒體下載過程出錯: {e}")
            
            # 清除待下載列表
            db.clear_pending_media_downloads()
        else:
            print("✅ 智能檢測：無需額外下載媒體")
        
        db.close()
        
        # 🆕 NEW: 媒體下載流程（線程安全版本）
        if enable_media_download:  # 重新啟用自動媒體下載
            print(f"\n📷 === 傳統媒體下載階段 (線程安全版本) ===")
            print(f"基於讚數門檻 {min_likes_for_media} 下載爆文媒體...")
            
            try:
                from tools.batch_media_processor import BatchMediaProcessor
                media_processor = BatchMediaProcessor()
                
                media_start_time = time.time()
                media_results = media_processor.process_viral_posts_media(min_likes=min_likes_for_media, dry_run=False)
                media_execution_time = time.time() - media_start_time
                
                media_downloads = media_results.get('success', 0)
                media_failed = media_results.get('failed', 0)
                
                print(f"媒體下載完成：")
                print(f"  ✅ 成功下載: {media_downloads} 個媒體")
                print(f"  ❌ 下載失敗: {media_failed} 個媒體")
                print(f"  ⏱️  執行時間: {media_execution_time:.2f} 秒")
                
                # 更新結果（如果智能下載沒有執行）
                if 'media_downloads' not in results:
                    results['media_downloads'] = media_downloads
                    results['media_failed'] = media_failed
                    results['media_execution_time'] = media_execution_time
                
                logger.info(f"📷 媒體下載結果: {media_downloads} 個成功, {media_failed} 個失敗")
                
            except Exception as e:
                print(f"❌ 媒體下載過程出錯: {e}")
                logger.error(f"媒體下載過程出錯: {e}")
                
                # 設置預設值避免錯誤
                if 'media_downloads' not in results:
                    results['media_downloads'] = 0
                    results['media_failed'] = 0
                    results['media_execution_time'] = 0
        else:
            print("💡 提示：媒體下載功能已停用")
            # 設置預設值
            results['media_downloads'] = 0
            results['media_failed'] = 0
            results['media_execution_time'] = 0
        
        # 最終執行時間計算
        if 'media_execution_time' in results:
            logger.info(f"📷 媒體結果: {results['media_downloads']} 個成功下載, {results['media_failed']} 個失敗")
        
        logger.info(f"⏱️  總執行時間: {results['execution_time']:.2f} 秒 (爬蟲) + {results.get('media_execution_time', 0):.2f} 秒 (媒體)")
        
        return results['saved_posts'] > 0
    
    except Exception as e:
        logger.error(f"爬取資料工作流程出錯: {str(e)}", exc_info=True)
        return False

def run_brand_analysis_workflow(brand_id: str, min_likes: int = 1000, limit: int = None, batch_size: int = 200, exclude_filtered: bool = True, model: str = "gpt-4.1-nano") -> dict:
    """
    運行品牌調性分析工作流程（支線二）
    
    Args:
        brand_id: 品牌ID
        min_likes: 最低讚數門檻
        limit: 最多分析的帖子數量，None表示無限制
        batch_size: AI 批量分析的批次大小（來自UI設定）
        exclude_filtered: 是否排除已被該品牌篩選過的爆文
        model: 分析使用的AI模型名稱
        
    Returns:
        dict: 工作流程執行結果，包含成功狀態和詳細統計信息
    """
    try:
        # 導入必要模組
        from database.models import ThreadsDatabase
        from ai.openai_client import analyze_posts_batch_for_brand
        
        logger.info(f"開始執行品牌 {brand_id} 的調性分析工作流程（支線二）")
        logger.info(f"使用者設定的批次大小: {batch_size}")
        logger.info(f"指定的分析模型: {model}")
        
        # 檢查品牌是否存在
        brand_folder = os.path.join("brands", brand_id)
        if not os.path.exists(brand_folder):
            logger.error(f"品牌 {brand_id} 不存在")
            return {
                "success": False,
                "error": f"品牌 {brand_id} 不存在",
                "analyzed_count": 0,
                "filtered_count": 0,
                "token_stats": {}
            }
            
        # 獲取符合門檻的爆文
        db = ThreadsDatabase()
        
        # 根據是否排除已篩選過的文章使用不同的查詢方法
        if exclude_filtered:
            logger.info(f"📊 開始檢查品牌 {brand_id} 的分析狀況")
            
            # 🆕 NEW: 先統計總爆文數量
            total_viral_posts = db.get_viral_posts(min_likes=min_likes, limit=None)
            total_count = len(total_viral_posts)
            logger.info(f"📈 符合條件的總爆文數量: {total_count} 篇")
            
            # 🆕 NEW: 檢查已分析的數量
            analyzed_posts = db.get_filtered_posts(brand=brand_id, limit=999999)
            analyzed_count = len(analyzed_posts)
            logger.info(f"✅ 已分析的爆文數量: {analyzed_count} 篇")
            
            # 獲取未分析的爆文
            logger.info(f"🔍 排除已被品牌 {brand_id} 篩選過的爆文")
            logger.info(f"⚠️  注意：先前分析失敗的爆文（例如「批量分析過程中出錯」）仍會被納入分析")
            viral_posts = db.get_unfiltered_viral_posts(brand_id, min_likes=min_likes, limit=limit)
            
            remaining_count = len(viral_posts)
            logger.info(f"🎯 找到 {remaining_count} 篇未被篩選過或先前分析失敗的符合條件爆文")
            logger.info(f"📊 分析進度: {analyzed_count}/{total_count} 已完成 ({(analyzed_count/total_count*100):.1f}%)")
            
            # 🆕 NEW: 如果沒有未分析的爆文，提供詳細信息
            if remaining_count == 0:
                logger.info(f"✨ 恭喜！品牌 {brand_id} 的所有 {total_count} 篇爆文都已完成分析")
                logger.info(f"   其中 {analyzed_count} 篇已成功分析")
        else:
            viral_posts = db.get_viral_posts(min_likes=min_likes, limit=limit if limit is not None else 999999)
            logger.info(f"🔍 找到 {len(viral_posts)} 篇符合條件的爆文（包含已篩選過的）")
        
        if not viral_posts:
            logger.warning(f"沒有找到符合條件的爆文")
            db.close()
            return {
                "success": False,
                "error": f"沒有找到符合條件的爆文",
                "analyzed_count": 0,
                "filtered_count": 0,
                "token_stats": {}
            }
            
        # 轉換為AI分析所需的格式
        posts_for_analysis = [
            {
                "id": post["id"],
                "text": post["text"]
            }
            for post in viral_posts
        ]
        
        # 使用AI進行批量分析，使用用戶設定的batch_size
        logger.info(f"開始使用AI分析 {len(posts_for_analysis)} 篇帖子與品牌 {brand_id} 的契合度")
        logger.info(f"使用者設定的批次大小: {batch_size} 篇/批")
        
        analyzed_count = 0
        filtered_count = 0
        
        # 初始化累計token統計
        workflow_total_tokens = 0
        workflow_prompt_tokens = 0
        workflow_completion_tokens = 0
        workflow_api_calls = 0
        
        # 使用用戶設定的batch_size進行分批處理
        for i in range(0, len(posts_for_analysis), batch_size):
            batch = posts_for_analysis[i:i+batch_size]
            batch_num = i//batch_size + 1
            total_batches = (len(posts_for_analysis) + batch_size - 1) // batch_size
            
            logger.info(f"🚀 開始處理批次 {batch_num}/{total_batches}")
            logger.info(f"📊 批次範圍: 第 {i+1}-{min(i+batch_size, len(posts_for_analysis))} 篇，共 {len(posts_for_analysis)} 篇")
            logger.info(f"⚙️ 當前批次大小: {len(batch)} 篇（用戶設定批次大小: {batch_size}）")
            logger.info(f"🤖 使用模型: {model}")
            
            try:
                # 調用OpenAI客戶端進行分析，傳入用戶設定的batch_size和模型
                logger.info(f"📡 正在呼叫 OpenAI API...")
                results = analyze_posts_batch_for_brand(batch, brand_id, batch_size, model)
                
                # 提取token統計信息（最後一個元素）
                token_stats = None
                actual_results = []
                for result in results:
                    if isinstance(result, dict) and result.get("_token_statistics"):
                        token_stats = result
                    else:
                        actual_results.append(result)
                
                # 累計token統計
                if token_stats:
                    batch_tokens = token_stats.get("total_tokens", 0)
                    batch_api_calls = token_stats.get("api_calls_count", 0)
                    
                    workflow_total_tokens += batch_tokens
                    workflow_prompt_tokens += token_stats.get("total_prompt_tokens", 0)
                    workflow_completion_tokens += token_stats.get("total_completion_tokens", 0)
                    workflow_api_calls += batch_api_calls
                    
                    logger.info(f"📈 批次 {batch_num} Token統計:")
                    logger.info(f"   💰 Total: {batch_tokens:,} tokens")
                    logger.info(f"   📤 Prompt: {token_stats.get('total_prompt_tokens', 0):,} tokens")
                    logger.info(f"   📥 Completion: {token_stats.get('total_completion_tokens', 0):,} tokens")
                    logger.info(f"   🔗 API調用次數: {batch_api_calls}")
                
                # 🆕 NEW: 詳細處理每個分析結果
                successful_saves = 0
                failed_saves = 0
                high_score_count = 0
                
                for result in actual_results:
                    post_id = result.get("post_id")
                    
                    # 🆕 NEW: 檢查是否為分析失敗的結果，如果是則跳過保存
                    if result.get("should_skip_save", False) or result.get("analysis_failed", False):
                        failure_reason = result.get("short_reason", "未知錯誤")
                        logger.warning(f"⚠️ 跳過保存文章 {post_id}：{failure_reason}，文章保持未分析狀態")
                        failed_saves += 1
                        continue
                    
                    # 只有成功分析的結果才會被保存
                    # 新格式：直接從result獲取score而非relevance_score
                    relevance_score = result.get("score", result.get("relevance_score", 0))
                    short_reason = result.get("short_reason", "")
                    topics_hit = result.get("topics_hit", [])  # 新增：獲取命中的主題
                    
                    # 確保分數有效
                    if relevance_score is None:
                        logger.warning(f"⚠️ 文章 {post_id} 分析結果無效：分數為None")
                        failed_saves += 1
                        continue
                    
                    # 找到原始帖子
                    post = next((p for p in viral_posts if str(p["id"]) == str(post_id)), None)
                    if post:
                        # 儲存到品牌爆文表，無論分數高低，包含 topics_hit
                        db.add_filtered_post(post, brand_id, relevance_score, short_reason, topics_hit)
                        analyzed_count += 1
                        successful_saves += 1
                        
                        # 如果分數超過閾值，計入符合調性的爆文數
                        if relevance_score >= 70:
                            filtered_count += 1
                            high_score_count += 1
                            logger.info(f"✅ 文章 {post_id} 符合品牌調性，分數: {relevance_score}，命中主題: {topics_hit}")
                        else:
                            logger.info(f"📝 文章 {post_id} 已分析記錄，分數: {relevance_score}，命中主題: {topics_hit}")
                    else:
                        logger.warning(f"❌ 找不到ID為 {post_id} 的原始帖子")
                        failed_saves += 1
                
                # 🆕 NEW: 批次完成統計
                logger.info(f"✅ 批次 {batch_num} 完成:")
                logger.info(f"   📊 成功保存: {successful_saves} 篇")
                logger.info(f"   ❌ 失敗/跳過: {failed_saves} 篇")
                logger.info(f"   🎯 高分文章: {high_score_count} 篇 (≥70分)")
                logger.info(f"   📈 累計進度: {analyzed_count}/{len(posts_for_analysis)} 篇 ({(analyzed_count/len(posts_for_analysis)*100):.1f}%)")
            
            except Exception as e:
                logger.error(f"❌ 批次 {batch_num} 分析過程中出錯: {str(e)}")
                # 記錄失敗的文章數
                failed_batch_count = len(batch)
                logger.error(f"   影響文章數: {failed_batch_count} 篇")
                logger.error(f"   這些文章將保持未分析狀態，可以重新分析")
        
        db.close()
        
        # 記錄工作流程總token統計
        logger.info(f"🎉 ===== 品牌調性分析完成 =====")
        logger.info(f"🏷️ 品牌: {brand_id}")
        logger.info(f"🤖 使用模型: {model}")
        logger.info(f"📊 用戶設定批次大小: {batch_size} 篇/批")
        logger.info(f"")
        logger.info(f"📈 ===== 分析結果統計 =====")
        logger.info(f"✅ 成功分析文章數: {analyzed_count} 篇")
        logger.info(f"🎯 符合品牌調性: {filtered_count} 篇 (≥70分)")
        logger.info(f"📝 不符合調性: {analyzed_count - filtered_count} 篇 (<70分)")
        logger.info(f"🎯 契合度: {(filtered_count/analyzed_count*100):.1f}%" if analyzed_count > 0 else "契合度: 0%")
        logger.info(f"")
        logger.info(f"💰 ===== Token使用統計 =====")
        logger.info(f"🔗 總API調用次數: {workflow_api_calls}")
        logger.info(f"📤 總Prompt Tokens: {workflow_prompt_tokens:,}")
        logger.info(f"📥 總Completion Tokens: {workflow_completion_tokens:,}")
        logger.info(f"💎 總Tokens: {workflow_total_tokens:,}")
        logger.info(f"📊 平均每篇文章Token: {workflow_total_tokens/analyzed_count:.1f}" if analyzed_count > 0 else "📊 平均每篇文章Token: 0")
        
        # 計算實際費用（基於不同模型的定價）
        # 設定不同模型的費率（每1K tokens的美金價格）
        model_pricing = {
            "gpt-4.1-nano": {
                "prompt": 0.0015,    # $0.0015 per 1K prompt tokens
                "completion": 0.006   # $0.006 per 1K completion tokens
            },
            "gpt-4.1-mini": {
                "prompt": 0.003,     # $0.003 per 1K prompt tokens  
                "completion": 0.012   # $0.012 per 1K completion tokens
            },
            "gpt-4.1": {
                "prompt": 0.03,      # $0.03 per 1K prompt tokens
                "completion": 0.06    # $0.06 per 1K completion tokens
            }
        }
        
        # 獲取對應模型的費率，如果模型不在表中則使用mini的費率作為預設
        pricing = model_pricing.get(model, model_pricing["gpt-4.1-mini"])
        prompt_rate = pricing["prompt"]
        completion_rate = pricing["completion"]
        
        prompt_cost = (workflow_prompt_tokens * prompt_rate) / 1000
        completion_cost = (workflow_completion_tokens * completion_rate) / 1000
        total_cost = prompt_cost + completion_cost
        
        # 換算台幣（使用約31的匯率）
        usd_to_twd_rate = 31.0
        total_cost_twd = total_cost * usd_to_twd_rate
        prompt_cost_twd = prompt_cost * usd_to_twd_rate
        completion_cost_twd = completion_cost * usd_to_twd_rate
        
        logger.info(f"")
        logger.info(f"💰 ===== 費用統計 (模型: {model}) =====")
        logger.info(f"📤 Prompt費用: ${prompt_cost:.4f} (NT${prompt_cost_twd:.2f})")
        logger.info(f"   費率: ${prompt_rate}/1K tokens × {workflow_prompt_tokens:,} tokens")
        logger.info(f"📥 Completion費用: ${completion_cost:.4f} (NT${completion_cost_twd:.2f})")
        logger.info(f"   費率: ${completion_rate}/1K tokens × {workflow_completion_tokens:,} tokens")
        logger.info(f"💎 總費用: ${total_cost:.4f} 美金 (NT${total_cost_twd:.2f} 台幣，匯率1:{usd_to_twd_rate})")
        logger.info(f"📊 平均每篇文章費用: ${total_cost/analyzed_count:.4f} 美金 (NT${total_cost_twd/analyzed_count:.2f} 台幣)" if analyzed_count > 0 else "📊 平均每篇文章費用: $0.0000 美金 (NT$0.00 台幣)")
        
        # 🆕 NEW: 性能分析
        if analyzed_count > 0:
            logger.info(f"")
            logger.info(f"⚡ ===== 性能分析 =====")
            logger.info(f"📊 批次效率: {analyzed_count/workflow_api_calls:.1f} 篇/API調用" if workflow_api_calls > 0 else "批次效率: N/A")
            
            # 計算理論vs實際批次大小
            theoretical_batches = (analyzed_count + batch_size - 1) // batch_size
            actual_batches = workflow_api_calls
            logger.info(f"🎯 批次使用: {actual_batches} 次實際調用 vs {theoretical_batches} 次理論調用")
            
            if actual_batches == theoretical_batches:
                logger.info(f"✅ 批次效率: 最佳（無額外API調用）")
            elif actual_batches > theoretical_batches:
                extra_calls = actual_batches - theoretical_batches
                logger.info(f"⚠️ 批次效率: 有 {extra_calls} 次額外API調用（可能因錯誤重試）")
        
        logger.info(f"")
        logger.info(f"=== 分析流程結束 ===")
        
        # 只要有分析結果，就視為流程成功完成
        return {
            "success": True,
            "analyzed_count": analyzed_count,
            "filtered_count": filtered_count,
            "token_stats": {
                "total_tokens": workflow_total_tokens,
                "total_prompt_tokens": workflow_prompt_tokens,
                "total_completion_tokens": workflow_completion_tokens,
                "api_calls_count": workflow_api_calls,
                "model_used": model,
                "cost_usd": total_cost,
                "cost_twd": total_cost_twd
            }
        }
        
    except Exception as e:
        logger.error(f"品牌調性分析工作流程出錯: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "analyzed_count": 0,
            "filtered_count": 0,
            "token_stats": {}
        }

def update_accounts_database(accounts_file: str) -> bool:
    """
    從文件讀取爬蟲帳號但不自動新增到資料庫
    
    Args:
        accounts_file: 帳號文件路徑
        
    Returns:
        bool: 是否成功讀取
    """
    try:
        logger.info(f"開始從文件 {accounts_file} 讀取爬蟲帳號（不自動新增到資料庫）")
        
        if not os.path.exists(accounts_file):
            logger.error(f"帳號文件 {accounts_file} 不存在")
            return False
            
        # 只讀取文件，不自動新增到資料庫
        accounts = []
        with open(accounts_file, 'r', encoding='utf-8') as f:
            for line in f:
                username = line.strip()
                if username and not username.startswith("#"):
                    accounts.append(username)
        
        logger.info(f"成功從文件讀取 {len(accounts)} 個帳號（未新增到資料庫）")
        return len(accounts) > 0
        
    except Exception as e:
        logger.error(f"讀取爬蟲帳號文件出錯: {str(e)}", exc_info=True)
        return False

def export_accounts_to_file(file_path: str, category: Optional[str] = None, format: str = "txt") -> bool:
    """
    將爬蟲帳號導出到文件
    
    Args:
        file_path: 導出文件路徑
        category: 帳號類別（可選）
        format: 文件格式（txt, csv, json）
        
    Returns:
        bool: 是否成功導出
    """
    try:
        from crawlers.account_manager import CrawlerAccountManager
        
        logger.info(f"開始將爬蟲帳號導出到 {file_path}")
        
        manager = CrawlerAccountManager()
        success = manager.export_to_file(file_path, category=category, format=format)
        manager.close()
        
        if success:
            logger.info(f"成功導出爬蟲帳號到 {file_path}")
        else:
            logger.error(f"導出爬蟲帳號到 {file_path} 失敗")
            
        return success
        
    except Exception as e:
        logger.error(f"導出爬蟲帳號到文件出錯: {str(e)}", exc_info=True)
        return False

def run_content_generation_workflow(brand_id: str, topic: Optional[str] = None, 
                                   count: int = 5, framework: Optional[str] = None) -> bool:
    """
    運行內容生成工作流程（支線三）
    
    Args:
        brand_id: 品牌ID
        topic: 生成內容主題（可選）
        count: 生成內容數量
        framework: 指定內容框架（可選）
        
    Returns:
        bool: 工作流程是否成功完成
    """
    try:
        # 導入必要模組
        from database.models import ThreadsDatabase
        
        logger.info(f"開始執行品牌 {brand_id} 的內容生成工作流程（支線三）")
        
        # 檢查品牌是否存在
        brand_folder = os.path.join("brands", brand_id)
        if not os.path.exists(brand_folder):
            logger.error(f"品牌 {brand_id} 不存在")
            return False
        
        # 這裡應該實現內容生成邏輯
        # TODO: 實現真正的內容生成功能
        # 目前僅返回成功以便測試流程
        
        logger.info(f"內容生成工作流程完成，品牌: {brand_id}, 主題: {topic or '自動選擇'}, "
                    f"數量: {count}, 框架: {framework or '自動選擇'}")
        return True
        
    except Exception as e:
        logger.error(f"內容生成工作流程出錯: {str(e)}", exc_info=True)
        return False
