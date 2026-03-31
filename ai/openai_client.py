#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - OpenAI API 客戶端
處理與 OpenAI API 的通信
"""

import os
import json
import time
import logging
from typing import Dict, List, Any, Optional, Union
import openai
from openai import OpenAI
from core.config import ConfigManager

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("openai_client")

class OpenAIClient:
    """OpenAI API 客戶端類，處理與 OpenAI 的所有通信"""
    _instance = None  # 單例模式
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(OpenAIClient, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化 OpenAI 客戶端"""
        if self.initialized:
            return
            
        # 獲取配置
        self.config = ConfigManager()
        # 重新載入配置，確保使用最新設定
        self.config.reload_config()
        
        api_key = self.config.get_openai_api_key()
        
        if not api_key:
            logger.error("未找到 OpenAI API Key，請確認 .env 檔案中設定了 OPENAI_API_KEY")
            raise ValueError("缺少 OpenAI API Key")
        
        # 檢查 API 密鑰是否為有效格式
        if not api_key.startswith("sk-"):
            logger.error(f"OpenAI API Key 格式不正確，應以 'sk-' 開頭")
            raise ValueError("OpenAI API Key 格式不正確")
            
        # 直接從環境變量獲取 API 密鑰
        if os.environ.get("OPENAI_API_KEY"):
            api_key = os.environ.get("OPENAI_API_KEY")
            logger.info("使用環境變量中的 OpenAI API Key")
            
        # 記錄 API 密鑰的格式資訊（只記錄前5個和後3個字符，中間用星號代替）
        key_hint = f"{api_key[:5]}{'*' * (len(api_key) - 8)}{api_key[-3:]}"
        logger.info(f"API 密鑰格式: {key_hint}")
            
        # 初始化 OpenAI 客戶端
        try:
            self.client = OpenAI(api_key=api_key)
            
            # 簡單驗證 API 密鑰，以一個小型的請求測試連接
            try:
                # 嘗試獲取模型列表，不指定任何參數
                test_response = self.client.models.list()
                logger.info("API 密鑰驗證成功")
            except Exception as e:
                # 如果獲取模型列表失敗，可能是 API 限制或其他問題
                # 我們仍然可以嘗試使用該 API 密鑰，所以只記錄警告
                logger.warning(f"無法驗證 API 密鑰: {str(e)}")
                
        except Exception as e:
            logger.error(f"OpenAI 客戶端初始化失敗: {str(e)}")
            raise ValueError(f"OpenAI API 密鑰無效或格式不正確: {str(e)}")
        
        # 設定重試參數
        self.max_retries = 3
        self.retry_delay = 5  # 秒
        
        self.initialized = True
        logger.info(f"OpenAI 客戶端初始化完成")
        # 強制使用配置文件中的模型設定
        logger.info(f"品牌分析模型: {self.config.get_brand_analysis_model(force_config=True)}")
        logger.info(f"內容生成模型: {self.config.get_content_generation_model()}")
    
    def chat_completion(self, 
                      messages: List[Dict[str, str]], 
                      model: Optional[str] = None,
                      is_content_generation: bool = False,
                      temperature: float = 0.7,
                      max_tokens: Optional[int] = None) -> Dict:
        """
        發送聊天請求到 OpenAI API
        
        Args:
            messages: 對話訊息列表
            model: 指定模型名稱，如果未指定則根據用途選擇
            is_content_generation: 是否為內容生成（True用生成模型, False用分析模型）
            temperature: 溫度參數，控制生成多樣性
            max_tokens: 最大生成 token 數
            
        Returns:
            Dict: API 響應
        """
        # 如果沒有指定模型，根據用途選擇
        if not model:
            if is_content_generation:
                model = self.config.get_content_generation_model()
            else:
                # 強制使用配置文件中的設定
                model = self.config.get_brand_analysis_model(force_config=True)
        
        # 🆕 NEW: 創建詳細的API交互日誌文件
        # import json
        # from datetime import datetime
        # 
        # timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]  # 精確到毫秒
        # log_filename = f"api_interaction_{timestamp}.json"
        
        # 記錄 prompt 和使用的模型
        logger.info(f"=== 使用模型: {model} ===")
        logger.info("=== 發送到 LLM 的 Prompt ===")
        for msg in messages:
            logger.info(f"[{msg['role']}]: {msg['content'][:100]}...")
        
        # 🆕 NEW: 詳細記錄API交互到文件
        # api_log = {
        #     "timestamp": datetime.now().isoformat(),
        #     "model": model,
        #     "temperature": temperature,
        #     "max_tokens": max_tokens,
        #     "is_content_generation": is_content_generation,
        #     "request": {
        #         "messages": messages,
        #         "parameters": {
        #             "model": model,
        #             "temperature": temperature,
        #             "max_tokens": max_tokens
        #         }
        #     },
        #     "response": None,
        #     "error": None
        # }
        
        # 重試機制
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                # 記錄回應
                content = response.choices[0].message.content
                logger.info("=== LLM 的回應 ===")
                logger.info(f"{content[:200]}...")
                
                # 🆕 NEW: 記錄完整的API響應到文件
                # api_log["response"] = {
                #     "content": content,
                #     "model": response.model,
                #     "usage": {
                #         "prompt_tokens": response.usage.prompt_tokens,
                #         "completion_tokens": response.usage.completion_tokens,
                #         "total_tokens": response.usage.total_tokens
                #     },
                #     "finish_reason": response.choices[0].finish_reason if response.choices else None
                # }
                
                # 保存到文件
                # try:
                #     with open(log_filename, 'w', encoding='utf-8') as f:
                #         json.dump(api_log, f, ensure_ascii=False, indent=2)
                #     logger.info(f"🔍 API交互已保存到: {log_filename}")
                # except Exception as e:
                #     logger.warning(f"保存API交互日誌失敗: {e}")
                
                # 將響應轉換為字典格式
                return {
                    "content": response.choices[0].message.content,
                    "model": response.model,
                    "usage": {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens
                    }
                }
                
            except Exception as e:
                # 🆕 NEW: 記錄錯誤到日誌文件
                # api_log["error"] = {
                #     "attempt": attempt + 1,
                #     "error_message": str(e),
                #     "error_type": type(e).__name__
                # }
                
                if attempt < self.max_retries - 1:
                    logger.warning(f"OpenAI API 調用失敗: {str(e)}，進行第 {attempt + 1} 次重試...")
                    time.sleep(self.retry_delay)
                else:
                    logger.error(f"OpenAI API 調用失敗，已達最大重試次數: {str(e)}")
                    
                    # 保存錯誤日誌
                    # try:
                    #     with open(log_filename, 'w', encoding='utf-8') as f:
                    #         json.dump(api_log, f, ensure_ascii=False, indent=2)
                    #     logger.info(f"🔍 API錯誤日誌已保存到: {log_filename}")
                    # except Exception as save_e:
                    #     logger.warning(f"保存API錯誤日誌失敗: {save_e}")
                    
                    raise
    
    def analyze_brand_relevance(self, post_text: str, brand_id: str) -> Dict:
        """
        分析帖子與品牌調性的契合度
        
        Args:
            post_text: 帖子內容
            brand_id: 品牌ID
            
        Returns:
            Dict: 分析結果，包含相關分數和原因
        """
        try:
            # 載入品牌資訊
            brand_info = self._load_brand_info(brand_id)
            logger.info(f"品牌資訊載入成功: {brand_info.get('name')}")
            
            # 使用 PromptManager 獲取提示詞
            from ai.prompt_manager import get_brand_relevance_prompt
            messages = get_brand_relevance_prompt(brand_info, post_text)
            
            # 呼叫 API，明確指定為分析任務
            response = self.chat_completion(
                messages=messages,
                is_content_generation=False,  # 這是分析任務，使用分析模型
                temperature=0.3,
                max_tokens=500
            )
            
            # 解析響應
            content = response["content"]
            
            # 嘗試解析 JSON
            try:
                import json
                import re
                
                # 嘗試從回應中提取 JSON 部分
                json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                if json_match:
                    json_content = json_match.group(1).strip()
                else:
                    # 如果沒有標記，假設整個回應都是 JSON
                    json_content = content.strip()
                
                # 解析 JSON
                result_json = json.loads(json_content)
                
                # 提取分數和簡短理由
                score = result_json.get("score", 50)
                short_reason = result_json.get("short_reason", "無簡短理由")
                
                # 確保分數在 0-100 範圍內
                score = max(0, min(100, score))
                
                return {
                    "relevance_score": score,
                    "short_reason": short_reason,
                    "raw_response": response
                }
                
            except Exception as e:
                # 🆕 NEW: JSON解析失敗時，不給予預設分數，標記為分析失敗
                logger.warning(f"單個帖子JSON解析失敗: {str(e)}")
                
                # 嘗試使用正則表達式提取（作為最後的補救措施）
                score = None
                short_reason = None
                
                score_match = re.search(r'"score"\s*:\s*(\d+)', content)
                if score_match:
                    score = int(score_match.group(1))
                else:
                    # 嘗試其他可能的格式
                    score_match = re.search(r'分數[：:]\s*(\d+)', content)
                    if score_match:
                        score = int(score_match.group(1))
                
                reason_match = re.search(r'"short_reason"\s*:\s*"([^"]+)"', content)
                if reason_match:
                    short_reason = reason_match.group(1).strip()
                else:
                    # 嘗試其他格式
                    reason_match = re.search(r'簡短[入選]*理由[：:]\s*([^\n]+)', content)
                    if reason_match:
                        short_reason = reason_match.group(1).strip()
                
                # 如果能成功提取到分數和理由，則返回結果
                if score is not None and short_reason is not None:
                    score = max(0, min(100, score))  # 確保分數在範圍內
                    return {
                        "relevance_score": score,
                        "short_reason": short_reason,
                        "raw_response": response,
                        "parse_warning": str(e)
                    }
                else:
                    # 完全無法解析，標記為分析失敗
                    return {
                        "analysis_failed": True,
                        "failure_reason": "JSON解析失敗，無法提取有效資訊",
                        "raw_response": response,
                        "parse_error": str(e)
                    }
            
        except Exception as e:
            logger.error(f"分析品牌契合度時出錯: {str(e)}")
            # 🆕 NEW: 分析過程出錯時，不給預設值，標記為分析失敗
            return {
                "analysis_failed": True,
                "failure_reason": "分析過程中出錯",
                "raw_response": f"分析過程中發生錯誤: {str(e)}",
                "error": str(e)
            }
    
    def analyze_brand_relevance_batch(self, posts: List[Dict], brand_id: str, batch_size: int = 200, model: str = "gpt-4.1-nano") -> List[Dict]:
        """批量分析帖子與品牌調性的契合度
        
        Args:
            posts: 帖子列表
            brand_id: 品牌ID
            batch_size: 每批處理的帖子數量
            model: 分析使用的AI模型名稱
            
        Returns:
            List[Dict]: 分析結果列表，最後一個元素包含token統計信息
        """
        results = []
        total_posts = len(posts)
        
        # 初始化token統計
        total_prompt_tokens = 0
        total_completion_tokens = 0
        total_tokens = 0
        api_calls_count = 0
        
        # 處理所有的文章，不限制為batch_size，只用batch_size作為分批處理的大小
        actual_posts = posts
        actual_count = len(actual_posts)
        
        logger.info(f"開始批量分析，要求批量大小：{batch_size}，實際處理：{actual_count} 篇文章")
        logger.info(f"使用用戶設定的API批次大小: {batch_size} 篇/批")
        
        try:
            # 載入品牌資訊
            brand_info = self._load_brand_info(brand_id)
            
            # 動態調整批次大小，防止單次處理過多文章導致token超限
            # 如果用戶設定的批次大小超過50篇，自動分成更小的批次
            effective_batch_size = min(batch_size, 50) if batch_size > 50 else batch_size
            if effective_batch_size != batch_size:
                logger.info(f"⚠️ 自動調整批次大小：{batch_size} → {effective_batch_size} 篇/批（防止token超限）")
            
            user_batch_size = effective_batch_size
            logger.info(f"使用有效的API批次大小: {user_batch_size} 篇/批")
            
            for i in range(0, actual_count, user_batch_size):
                batch_posts = actual_posts[i:i+user_batch_size]
                batch_count = len(batch_posts)
                logger.info(f"處理批次 {i//user_batch_size + 1}/{(actual_count+user_batch_size-1)//user_batch_size}，" 
                            f"處理中: 第 {i+1}-{min(i+user_batch_size, actual_count)}/{actual_count} 篇文章")
                
                # 使用 PromptManager 獲取批量分析提示詞
                from ai.prompt_manager import get_brand_relevance_batch_prompt
                messages = get_brand_relevance_batch_prompt(brand_info, batch_posts)
                
                # 根據批次大小動態調整max_tokens
                # 每篇文章的JSON回應大約需要100-150 tokens，加上系統提示詞預留空間
                estimated_tokens_per_post = 150
                dynamic_max_tokens = max(2000, batch_count * estimated_tokens_per_post + 1000)
                dynamic_max_tokens = min(dynamic_max_tokens, 16000)  # 限制最大值
                
                logger.info(f"🔧 動態調整 max_tokens: {dynamic_max_tokens} (基於 {batch_count} 篇文章)")
                
                # 呼叫 API
                response = self.chat_completion(
                    messages=messages,
                    model=model,  # 使用指定的模型
                    is_content_generation=False,  # 這是分析任務，使用分析模型
                    temperature=0.3,
                    max_tokens=dynamic_max_tokens
                )
                
                # 累計token使用量
                usage = response.get("usage", {})
                batch_prompt_tokens = usage.get("prompt_tokens", 0)
                batch_completion_tokens = usage.get("completion_tokens", 0)
                batch_total_tokens = usage.get("total_tokens", 0)
                
                total_prompt_tokens += batch_prompt_tokens
                total_completion_tokens += batch_completion_tokens
                total_tokens += batch_total_tokens
                api_calls_count += 1
                
                # 保存API交互記錄到JSON文件
                # import json
                # from datetime import datetime
                # 
                # timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                # filename = f"api_interaction_{timestamp}.json"
                # 
                # interaction_record = {
                #     "timestamp": datetime.now().isoformat(),
                #     "model": model,
                #     "temperature": temperature,
                #     "max_tokens": dynamic_max_tokens,
                #     "is_content_generation": is_content_generation,
                #     "request": {
                #         "messages": messages,
                #         "parameters": {
                #             "model": model,
                #             "temperature": temperature,
                #             "max_tokens": dynamic_max_tokens
                #         }
                #     },
                #     "response": response,
                #     "error": None
                # }
                # 
                # try:
                #     with open(filename, 'w', encoding='utf-8') as f:
                #         json.dump(interaction_record, f, ensure_ascii=False, indent=2)
                #     logger.info(f"🔍 API交互已保存到: {filename}")
                # except Exception as save_error:
                #     logger.warning(f"⚠️ 保存API交互記錄失敗: {save_error}")
                
                logger.info(f"批次 {i//user_batch_size + 1} token使用量 - Prompt: {batch_prompt_tokens}, Completion: {batch_completion_tokens}, Total: {batch_total_tokens}")
                
                # 解析響應
                content = response["content"]
                
                # 嘗試解析 JSON
                try:
                    import json
                    import re
                    
                    # 嘗試從回應中提取 JSON 部分
                    json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                    if json_match:
                        json_content = json_match.group(1).strip()
                    else:
                        # 如果沒有標記，假設整個回應都是 JSON
                        json_content = content.strip()
                    
                    # 修復常見的JSON格式錯誤
                    # 1. 移除多餘的右括號
                    json_content = re.sub(r'\]\s*\]$', ']', json_content)
                    
                    # 2. 確保只有一個根級別的數組
                    if json_content.count('[') > json_content.count(']'):
                        logger.warning("⚠️ 檢測到不平衡的括號，嘗試修復...")
                        json_content = json_content + ']' * (json_content.count('[') - json_content.count(']'))
                    
                    # 解析 JSON
                    results_array = json.loads(json_content)
                    
                    # 確保結果是一個列表
                    if not isinstance(results_array, list):
                        logger.warning(f"回應不是有效的JSON數組: {json_content}")
                        raise ValueError("回應必須是一個JSON數組")
                    
                    # 驗證返回的結果數量
                    expected_count = len(batch_posts)
                    actual_returned = len(results_array)
                    
                    if actual_returned != expected_count:
                        logger.warning(f"⚠️ 返回結果數量不匹配：期望 {expected_count} 篇，實際返回 {actual_returned} 篇")
                        logger.warning(f"🔍 這可能是因為token限制導致回應被截斷")
                        
                        # 如果返回數量少於期望，記錄缺失的文章
                        if actual_returned < expected_count:
                            missing_count = expected_count - actual_returned
                            logger.warning(f"❌ 缺失 {missing_count} 篇文章的分析結果")
                            
                            # 為缺失的文章添加失敗標記
                            for j in range(actual_returned, expected_count):
                                missing_post = batch_posts[j]
                                missing_result = {
                                    "post_id": missing_post["id"],
                                    "score": None,
                                    "short_reason": "分析被截斷，未返回結果",
                                    "topics_hit": [],
                                    "analysis_failed": True,
                                    "should_skip_save": True
                                }
                                results_array.append(missing_result)
                                logger.warning(f"⚠️ 文章 {missing_post['id']} 分析失敗，保持未分析狀態以便重新處理")
                    
                    # 處理每個結果
                    for j, result in enumerate(results_array):
                        if j < len(batch_posts):  # 確保索引有效
                            post = batch_posts[j]
                            
                            # 檢查結果是否有效
                            if result.get("analysis_failed") or result.get("should_skip_save"):
                                # 跳過保存失敗的分析
                                continue
                                
                            if result.get("score") is not None:
                                logger.info(f"完成文章 {i+j+1}/{actual_count}，評分: {result['score']}，命中主題: {result.get('topics_hit', [])}")
                                results.append(result)
                            else:
                                logger.warning(f"⚠️ 文章 {post['id']} 分析結果無效：{result}")
                        else:
                            logger.warning(f"⚠️ 結果索引 {j} 超出批次範圍")
                            
                except json.JSONDecodeError as e:
                    logger.error(f"JSON 解析失敗: {str(e)}")
                    logger.error(f"原始回應: {content}")
                    
                    # 為當前批次的所有文章標記為分析失敗
                    for post in batch_posts:
                        failed_result = {
                            "post_id": post["id"],
                            "score": None,
                            "short_reason": "JSON解析失敗",
                            "topics_hit": [],
                            "analysis_failed": True,
                            "should_skip_save": True
                        }
                        logger.warning(f"⚠️ 文章 {post['id']} JSON解析失敗，保持未分析狀態以便重新處理")
                        
                except Exception as e:
                    logger.error(f"處理批次結果時出錯: {str(e)}")
                    # 繼續處理下一個批次
                    continue
                    
        except Exception as e:
            logger.error(f"批量分析過程中出錯: {str(e)}")
            # 不拋出異常，返回部分結果
        
        logger.info(f"批量分析完成，共處理 {len(results)}/{actual_count} 篇文章")
        
        # 記錄token使用統計
        logger.info(f"=== Token使用統計 ===")
        logger.info(f"API調用次數: {api_calls_count}")
        logger.info(f"總Prompt Tokens: {total_prompt_tokens:,}")
        logger.info(f"總Completion Tokens: {total_completion_tokens:,}")
        logger.info(f"總Tokens: {total_tokens:,}")
        logger.info(f"平均每篇文章Token: {total_tokens/actual_count:.1f}" if actual_count > 0 else "平均每篇文章Token: 0")
        
        # 在結果列表中添加token統計信息（特殊標記）
        token_stats = {
            "_token_statistics": True,  # 特殊標記，用於識別這是統計信息
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "total_tokens": total_tokens,
            "api_calls_count": api_calls_count,
            "analyzed_posts_count": len(results),  # 實際成功分析的文章數
            "requested_posts_count": actual_count,  # 請求分析的文章數
            "average_tokens_per_post": total_tokens/len(results) if len(results) > 0 else 0
        }
        results.append(token_stats)
        
        return results
    
    def _load_brand_info(self, brand_id: str) -> Dict:
        """
        載入品牌資訊
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            Dict: 品牌資訊
        """
        # 從ConfigManager獲取品牌配置
        brand_config = self.config.get_brand_config(brand_id)
        
        if not brand_config:
            logger.warning(f"找不到品牌 {brand_id} 的配置，使用預設值")
            # 如果找不到品牌配置，返回默認值
            return {
                "name": brand_id.replace("_", " ").title(),
                "intention": "未提供品牌寫作意圖",
                "emotion_function": "未提供希望給讀者的感受",
                "core_drives": "未提供內容核心",
                "when_this_language_is_needed": "一般大眾",
                "redlines": "未提供排除特徵"
            }
        
        # 從品牌配置中提取基本資訊
        name = brand_config.get("name", brand_id.replace("_", " ").title())
        
        # 提取新增的品牌調性分析相關欄位
        intention = ""
        emotion_function = ""
        rhythm_preference = ""
        core_drives = ""
        when_this_language_is_needed = ""
        redlines = ""
        
        # 處理 intention 欄位 - 品牌寫作意圖
        # 檢查是否為嵌套結構 (language_essence.intention)
        if "language_essence" in brand_config and "intention" in brand_config["language_essence"]:
            intention_data = brand_config["language_essence"]["intention"]
            if isinstance(intention_data, list):
                intention = "\n".join([f"- {item}" for item in intention_data])
            elif isinstance(intention_data, str):
                intention = intention_data.strip()
        elif "intention" in brand_config:  # 直接在根級別
            intention_data = brand_config["intention"]
            if isinstance(intention_data, list):
                intention = "\n".join([f"- {item}" for item in intention_data])
            elif isinstance(intention_data, str):
                intention = intention_data.strip()
        
        # 處理 emotion_function 欄位 - 希望給讀者的感受
        if "emotion_function" in brand_config:
            emotion_data = brand_config["emotion_function"]
            if isinstance(emotion_data, dict):
                # 如果是字典形式（舊格式），只提取值，移除 layer 前綴
                emotion_items = []
                for layer, desc in emotion_data.items():
                    if isinstance(desc, str):
                        emotion_items.append(desc)  # 只保留描述，移除 layer 前綴
                    elif isinstance(desc, list):
                        emotion_items.extend(desc)  # 如果是列表，展開
                emotion_function = "\n".join([f"- {item}" for item in emotion_items])
            elif isinstance(emotion_data, list):
                emotion_function = "\n".join([f"- {item}" for item in emotion_data])
            elif isinstance(emotion_data, str):
                emotion_function = emotion_data.strip()
        
        # 處理 emotion_function:rhythm_preference 欄位 - 節奏偏好
        if "emotion_function:rhythm_preference" in brand_config:
            rhythm_data = brand_config["emotion_function:rhythm_preference"]
            if isinstance(rhythm_data, list):
                rhythm_preference = "\n".join([f"- {item}" for item in rhythm_data])
            elif isinstance(rhythm_data, str):
                rhythm_preference = rhythm_data.strip()
            
            # 將節奏偏好添加到情感功能中
            if rhythm_preference:
                if emotion_function:
                    emotion_function += "\n\n節奏偏好：\n" + rhythm_preference
                else:
                    emotion_function = "節奏偏好：\n" + rhythm_preference
        
        # 處理 core_drives 欄位 - 內容核心
        if "core_drives" in brand_config:
            drives_data = brand_config["core_drives"]
            if isinstance(drives_data, list):
                core_drives = "\n".join([f"- {item}" for item in drives_data])
            elif isinstance(drives_data, str):
                core_drives = drives_data.strip()
        
        # 處理 when_this_language_is_needed 欄位 - 最可能的受眾
        if "when_this_language_is_needed" in brand_config:
            audience_data = brand_config["when_this_language_is_needed"]
            if isinstance(audience_data, list):
                when_this_language_is_needed = "\n".join([f"- {item}" for item in audience_data])
            elif isinstance(audience_data, str):
                when_this_language_is_needed = audience_data.strip()
                
        # 處理 flexibility.redlines 欄位 - 排除特徵
        if "flexibility" in brand_config and "redlines" in brand_config["flexibility"]:
            redlines_data = brand_config["flexibility"]["redlines"]
            if isinstance(redlines_data, list):
                redlines = "\n".join([f"- {item}" for item in redlines_data])
            elif isinstance(redlines_data, str):
                redlines = redlines_data.strip()
        
        # 如果欄位為空，使用預設值或舊版欄位作為備用
        if not intention:
            # 嘗試從舊版欄位中提取
            if "values" in brand_config:
                values = brand_config["values"]
                if isinstance(values, str):
                    intention = values.strip()
                elif isinstance(values, list):
                    intention = "\n".join([f"- {item}" for item in values])
            else:
                intention = "未提供品牌寫作意圖"
        
        if not emotion_function:
            emotion_function = "未提供希望給讀者的感受"
        
        if not core_drives:
            core_drives = "未提供內容核心"
        
        if not when_this_language_is_needed:
            when_this_language_is_needed = brand_config.get("target_audience", "一般大眾")
            
        if not redlines:
            redlines = "未提供排除特徵"
        
        # 構建品牌資訊
        brand_info = {
            "name": name,
            "intention": intention,
            "emotion_function": emotion_function,
            "core_drives": core_drives,
            "when_this_language_is_needed": when_this_language_is_needed,
            "redlines": redlines,
            # 保留舊欄位以相容現有功能
            "description": brand_config.get("description", ""),
            "style": brand_config.get("style", ""),
            "target_audience": brand_config.get("target_audience", "一般大眾")
        }
        
        logger.info(f"成功載入品牌 {brand_id} 資訊: {brand_info}")
        return brand_info

    def generate_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌生成內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數
            
        Returns:
            Dict: 生成結果，包含內容和使用統計
        """
        try:
            # 載入品牌資訊
            brand_info = self._load_brand_info(brand_id)
            logger.info(f"品牌資訊載入成功: {brand_info.get('name')}")
            
            # 使用 PromptManager 獲取提示詞
            from ai.prompt_manager import get_content_creation_prompt
            messages = get_content_creation_prompt(brand_info, creation_params)
            
            # 呼叫 API，明確指定為內容生成任務
            response = self.chat_completion(
                messages=messages,
                is_content_generation=True,  # 這是內容生成任務，使用生成模型
                temperature=creation_params.get('creativity_level', 3) * 0.2,  # 根據創新程度調整溫度
                max_tokens=1500
            )
            
            return {
                "content": response["content"],
                "model": response["model"],
                "usage": response["usage"],
                "brand_id": brand_id,
                "creation_params": creation_params
            }
            
        except Exception as e:
            logger.error(f"生成內容時出錯: {str(e)}")
            raise

    def generate_batch_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌批量生成內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數，包含 content_count
            
        Returns:
            Dict: 生成結果，包含多篇內容和使用統計
        """
        try:
            # 載入品牌資訊
            brand_info = self._load_brand_info(brand_id)
            logger.info(f"品牌資訊載入成功: {brand_info.get('name')}")
            
            content_count = creation_params.get('content_count', 1)
            
            if content_count == 1:
                # 單篇內容，使用單篇生成方法
                return self.generate_content_for_brand(brand_id, creation_params)
            
            # 多篇內容，使用批量生成提示詞
            from ai.prompt_manager import get_content_batch_creation_prompt
            messages = get_content_batch_creation_prompt(brand_info, creation_params)
            
            # 呼叫 API
            response = self.chat_completion(
                messages=messages,
                is_content_generation=True,
                temperature=creation_params.get('creativity_level', 3) * 0.2,
                max_tokens=2000 * content_count  # 根據內容數量調整最大token
            )
            
            # 解析批量生成的內容
            content = response["content"]
            contents = self._parse_batch_content(content, content_count)
            
            return {
                "contents": contents,
                "raw_content": content,
                "model": response["model"],
                "usage": response["usage"],
                "brand_id": brand_id,
                "creation_params": creation_params,
                "content_count": len(contents)
            }
            
        except Exception as e:
            logger.error(f"批量生成內容時出錯: {str(e)}")
            raise

    def _parse_batch_content(self, raw_content: str, expected_count: int) -> List[str]:
        """
        解析批量生成的內容
        
        Args:
            raw_content: 原始生成內容
            expected_count: 期望的內容數量
            
        Returns:
            List[str]: 解析後的內容列表
        """
        import re
        
        # 嘗試按照 "=== 內容 X ===" 分割
        pattern = r'=== 內容 \d+ ==='
        parts = re.split(pattern, raw_content)
        
        # 移除空白部分並清理內容
        contents = []
        for part in parts:
            part = part.strip()
            if part:
                contents.append(part)
        
        # 如果分割失敗，嘗試其他方法
        if len(contents) < expected_count:
            # 嘗試按照數字編號分割
            pattern2 = r'\d+\.\s*'
            parts2 = re.split(pattern2, raw_content)
            contents2 = []
            for part in parts2:
                part = part.strip()
                if part and len(part) > 20:  # 過濾太短的內容
                    contents2.append(part)
            
            if len(contents2) >= expected_count:
                contents = contents2[:expected_count]
        
        # 如果還是不夠，將整個內容作為一篇
        if len(contents) < expected_count:
            logger.warning(f"無法解析出 {expected_count} 篇內容，實際解析出 {len(contents)} 篇")
            if not contents:
                contents = [raw_content.strip()]
        
        return contents[:expected_count]  # 確保不超過期望數量

def generate_content(prompt: str, system_prompt: Optional[str] = None) -> str:
    """
    生成內容的便捷函數
    
    Args:
        prompt: 用戶提示詞
        system_prompt: 系統提示詞
        
    Returns:
        str: 生成的內容
    """
    client = OpenAIClient()
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    
    messages.append({"role": "user", "content": prompt})
    
    # 明確指定為內容生成任務
    response = client.chat_completion(messages, is_content_generation=True)
    return response["content"]

def analyze_post_for_brand(post: Dict, brand_id: str) -> Dict:
    """
    分析帖子是否適合特定品牌
    
    Args:
        post: 帖子數據
        brand_id: 品牌ID
        
    Returns:
        Dict: 分析結果
    """
    client = OpenAIClient()
    result = client.analyze_brand_relevance(post["text"], brand_id)
    
    # 添加額外信息以便識別
    result["post_id"] = post["id"]
    result["brand_id"] = brand_id
    
    return result

def analyze_posts_batch_for_brand(posts: List[Dict], brand_id: str, batch_size: int = 200, model: str = "gpt-4.1-nano") -> List[Dict]:
    """分析多篇爆文與品牌的調性契合度
    
    Args:
        posts: 要分析的爆文列表，每篇爆文是包含id和text的字典
        brand_id: 品牌ID
        batch_size: 每批處理的帖子數量
        model: 分析使用的AI模型名稱
        
    Returns:
        List[Dict]: 分析結果列表
    """
    # 獲取 OpenAI 客戶端
    client = OpenAIClient()
    return client.analyze_brand_relevance_batch(posts, brand_id, batch_size, model)
