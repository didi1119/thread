#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - Google Gemini API 客戶端
處理與 Google Gemini API 的通信
"""

import os
import json
import time
import logging
from typing import Dict, List, Any, Optional, Union
try:
    from google import genai
except ImportError:
    print("❌ 需要安裝新版 google-genai 套件: pip install google-genai")
    print("❌ 不再支援舊版 google-generativeai 套件，請更新到新版本")
    genai = None
from core.config import ConfigManager

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("gemini_client")

class GeminiClient:
    """Google Gemini API 客戶端類，處理與 Gemini 的所有通信"""
    _instance = None  # 單例模式
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(GeminiClient, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化 Gemini 客戶端"""
        if self.initialized:
            return
            
        if genai is None:
            raise ImportError("需要安裝 google-generativeai 套件: pip install google-generativeai")
            
        # 獲取配置
        self.config = ConfigManager()
        # 重新載入配置，確保使用最新設定
        self.config.reload_config()
        
        api_key = self.config.get_gemini_api_key()
        
        if not api_key:
            logger.error("未找到 Gemini API Key，請確認 .env 檔案中設定了 GOOGLE_API_KEY")
            raise ValueError("缺少 Gemini API Key")
        
        # 初始化 Gemini 客戶端
        try:
            # 只支援新版 google-genai API
            if not hasattr(genai, 'Client'):
                raise ImportError("檢測到舊版 google-generativeai，請更新到新版 google-genai")
            
            self.client = genai.Client(api_key=api_key)
            logger.info("✅ 使用新版 google-genai API")
            
            # 驗證 API 密鑰
            try:
                logger.info("Gemini API 密鑰載入成功")
            except Exception as e:
                logger.warning(f"無法驗證 Gemini API 密鑰: {str(e)}")
                
        except Exception as e:
            logger.error(f"Gemini 客戶端初始化失敗: {str(e)}")
            raise ValueError(f"Gemini API 密鑰無效或格式不正確: {str(e)}")
        
        # 設定重試參數
        self.max_retries = 3
        self.retry_delay = 5  # 秒
        
        self.initialized = True
        logger.info(f"Gemini 客戶端初始化完成")
        logger.info(f"品牌分析模型: {self.config.get_gemini_brand_analysis_model()}")
        logger.info(f"內容生成模型: {self.config.get_gemini_content_generation_model()}")
    
    def chat_completion(self, 
                      messages: List[Dict[str, str]], 
                      model: Optional[str] = None,
                      is_content_generation: bool = False,
                      temperature: float = 0.7,
                      max_tokens: Optional[int] = None) -> Dict:
        """
        發送聊天請求到 Gemini API
        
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
                model = self.config.get_gemini_content_generation_model()
            else:
                model = self.config.get_gemini_brand_analysis_model()
        
        # 記錄 prompt 和使用的模型
        logger.info(f"=== 使用 Gemini 模型: {model} ===")
        logger.info("=== 發送到 Gemini 的 Prompt ===")
        for msg in messages:
            logger.info(f"[{msg['role']}]: {msg['content'][:100]}...")
        
        # 重試機制
        for attempt in range(self.max_retries):
            try:
                # 轉換 OpenAI 格式的訊息為 Gemini 格式
                prompt_text = self._convert_messages_to_prompt(messages)
                
                # 使用新版 google-genai API
                # 自動升級舊模型名稱到新版穩定模型
                if model in ['gemini-2.5-flash-preview-05-20', 'gemini-pro']:
                    model = 'gemini-2.0-flash'  # 自動升級到新版模型
                    logger.info(f"自動升級模型到: {model}")
                
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt_text
                )
                
                # 獲取回應內容
                content = response.text
                
                # 檢查回應狀態
                if not content:
                    raise Exception("Gemini API 返回了空的內容")
                logger.info("=== Gemini 的回應 ===")
                logger.info(f"回應長度: {len(content)} 字符")
                logger.info(f"前500字符: {content[:500]}...")
                if len(content) > 500:
                    logger.info(f"後500字符: ...{content[-500:]}")
                logger.info("=== 完整的Gemini回應 ===")
                logger.info(content)
                logger.info("=== Gemini回應結束 ===")
                
                # 返回統一格式的響應
                usage_info = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                
                # 提取使用統計（新版API格式）
                if hasattr(response, 'usage_metadata'):
                    usage_info = {
                        "prompt_tokens": getattr(response.usage_metadata, 'prompt_token_count', 0),
                        "completion_tokens": getattr(response.usage_metadata, 'candidates_token_count', 0),
                        "total_tokens": getattr(response.usage_metadata, 'total_token_count', 0)
                    }
                
                return {
                    "content": content,
                    "model": model,
                    "usage": usage_info
                }
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"Gemini API 請求失敗 (嘗試 {attempt + 1}/{self.max_retries}): {str(e)}")
                    time.sleep(self.retry_delay)
                    continue
                else:
                    logger.error(f"Gemini API 請求最終失敗: {str(e)}")
                    raise e
    
    def _convert_messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """將 OpenAI 格式的訊息轉換為 Gemini 的 prompt 格式"""
        prompt_parts = []
        
        for message in messages:
            role = message['role']
            content = message['content']
            
            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':
                prompt_parts.append(f"User: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")
        
        return "\n\n".join(prompt_parts)
    
    def analyze_brand_relevance(self, post_text: str, brand_id: str) -> Dict:
        """
        分析爆文與品牌的相關性
        
        Args:
            post_text: 爆文內容
            brand_id: 品牌ID
            
        Returns:
            Dict: 分析結果，包含相關性評分和解釋
        """
        try:
            from ai.prompt_manager import get_brand_analysis_prompt
            
            # 獲取品牌資訊
            brand_info = self._load_brand_info(brand_id)
            
            # 獲取分析提示詞
            messages = get_brand_analysis_prompt(brand_info, post_text)
            
            # 發送請求
            response = self.chat_completion(
                messages=messages,
                is_content_generation=False,  # 這是分析任務
                temperature=0.3  # 較低溫度確保一致性
            )
            
            # 解析回應
            content = response['content']
            
            # 嘗試解析 JSON 格式的回應
            try:
                import re
                # 嘗試從回應中提取 JSON
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                    
                    # 確保必要的字段存在
                    if 'relevance_score' not in result:
                        result['relevance_score'] = 50  # 默認分數
                    if 'explanation' not in result:
                        result['explanation'] = content
                    
                    return result
                else:
                    # 如果沒找到 JSON，嘗試簡單解析
                    return self._parse_simple_analysis(content)
                    
            except json.JSONDecodeError:
                return self._parse_simple_analysis(content)
                
        except Exception as e:
            logger.error(f"Gemini 品牌相關性分析失敗: {str(e)}")
            return {
                'relevance_score': 0,
                'explanation': f'分析失敗: {str(e)}',
                'error': str(e)
            }
    
    def _parse_simple_analysis(self, content: str) -> Dict:
        """簡單解析分析結果"""
        import re
        
        # 嘗試從文本中提取分數
        score_match = re.search(r'(\d+)分|分數[：:]\s*(\d+)|評分[：:]\s*(\d+)', content)
        if score_match:
            score = int(score_match.group(1) or score_match.group(2) or score_match.group(3))
        else:
            score = 50  # 默認分數
        
        return {
            'relevance_score': score,
            'explanation': content,
            'parsed_from_text': True
        }
    
    def _load_brand_info(self, brand_id: str) -> Dict:
        """載入品牌信息"""
        try:
            # 從ConfigManager獲取品牌配置
            from core.config import ConfigManager
            config = ConfigManager()
            brand_config = config.get_brand_config(brand_id)
            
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
            
        except Exception as e:
            logger.error(f"載入品牌 {brand_id} 信息失敗: {str(e)}")
            return {
                "name": brand_id.replace("_", " ").title(),
                "intention": "載入失敗",
                "emotion_function": "載入失敗",
                "core_drives": "載入失敗",
                "when_this_language_is_needed": "一般大眾",
                "redlines": "載入失敗"
            }
    
    def analyze_brand_relevance_batch(self, posts: List[Dict], brand_id: str, batch_size: int = 200, model: str = "gemini-2.0-flash") -> List[Dict]:
        """
        批量分析爆文與品牌的相關性
        
        Args:
            posts: 爆文列表
            brand_id: 品牌ID
            batch_size: 每批處理的爆文數量
            model: 使用的Gemini模型名稱
            
        Returns:
            List[Dict]: 分析結果列表，最後一個元素包含token統計信息
        """
        results = []
        total_posts = len(posts)
        
        # 初始化統計信息
        total_prompt_tokens = 0
        total_completion_tokens = 0
        total_tokens = 0
        api_calls_count = 0
        
        logger.info(f"開始批量分析，要求批量大小：{batch_size}，實際處理：{total_posts} 篇文章")
        logger.info(f"使用Gemini客戶端進行批量分析，模型：{model}")
        
        try:
            # 載入品牌資訊
            brand_info = self._load_brand_info(brand_id)
            
            # 直接使用用戶設定的批次大小，與OpenAI保持一致
            # 動態調整批次大小，防止單次處理過多文章導致token超限
            effective_batch_size = min(batch_size, 50) if batch_size > 50 else batch_size
            if effective_batch_size != batch_size:
                logger.info(f"⚠️ 自動調整批次大小：{batch_size} → {effective_batch_size} 篇/批（防止token超限）")
            
            logger.info(f"使用有效的API批次大小: {effective_batch_size} 篇/批")
            
            for i in range(0, total_posts, effective_batch_size):
                batch_posts = posts[i:i+effective_batch_size]
                batch_count = len(batch_posts)
                batch_num = i//effective_batch_size + 1
                total_batches = (total_posts + effective_batch_size - 1) // effective_batch_size
                
                logger.info(f"處理批次 {batch_num}/{total_batches}，"
                           f"處理中: 第 {i+1}-{min(i+effective_batch_size, total_posts)}/{total_posts} 篇文章")
                
                # 使用 PromptManager 獲取批量分析提示詞
                from ai.prompt_manager import get_brand_relevance_batch_prompt
                messages = get_brand_relevance_batch_prompt(brand_info, batch_posts)
                
                # 根據批次大小動態調整max_tokens，與OpenAI保持一致
                estimated_tokens_per_post = 150
                dynamic_max_tokens = max(2000, batch_count * estimated_tokens_per_post + 1000)
                dynamic_max_tokens = min(dynamic_max_tokens, 16000)  # 與OpenAI限制一致
                
                logger.info(f"🔧 動態調整 max_tokens: {dynamic_max_tokens} (基於 {batch_count} 篇文章)")
                
                # 呼叫 API，添加錯誤恢復機制
                try:
                    response = self.chat_completion(
                        messages=messages,
                        model=model,  # 使用指定的Gemini模型
                        is_content_generation=False,  # 這是分析任務
                        temperature=0.3,
                        max_tokens=dynamic_max_tokens
                    )
                except Exception as api_error:
                    error_msg = str(api_error)
                    logger.error(f"批次 {batch_num} Gemini API 調用失敗: {error_msg}")
                    
                    # 如果是安全過濾器問題，嘗試縮短prompt或跳過此批次
                    if "安全過濾器攔截" in error_msg or "finish_reason: 2" in error_msg:
                        logger.warning(f"⚠️ 批次 {batch_num} 被安全過濾器攔截，可能因為:")
                        logger.warning("   1. Prompt過長（41篇文章可能超出處理限制）")
                        logger.warning("   2. 某些文章內容包含敏感詞彙")
                        logger.warning("   3. 品牌描述觸發了安全檢查")
                        
                        # 如果批次大小大於1，嘗試將批次拆分為更小的批次
                        if len(batch_posts) > 1:
                            logger.info(f"嘗試將批次 {batch_num} 拆分為單篇分析...")
                            for k, single_post in enumerate(batch_posts):
                                try:
                                    # 單篇分析
                                    single_result = self.analyze_brand_relevance(single_post.get("content", ""), brand_id)
                                    if single_result.get("relevance_score") is not None:
                                        formatted_result = {
                                            "post_id": single_post["id"],
                                            "score": single_result["relevance_score"],
                                            "short_reason": single_result.get("explanation", "單篇分析結果"),
                                            "topics_hit": [],  # 單篇分析暫不支援主題標註
                                        }
                                        results.append(formatted_result)
                                        logger.info(f"✅ 單篇分析成功: 文章 {single_post['id']}，分數: {single_result['relevance_score']}")
                                    else:
                                        logger.warning(f"⚠️ 單篇分析也失敗: 文章 {single_post['id']}")
                                except Exception as single_error:
                                    logger.warning(f"⚠️ 單篇分析失敗: 文章 {single_post['id']}: {single_error}")
                        else:
                            logger.warning(f"⚠️ 單篇文章也被過濾，跳過文章 {batch_posts[0]['id']}")
                    else:
                        # 其他類型的錯誤，標記整個批次失敗
                        for post in batch_posts:
                            failed_result = {
                                "post_id": post["id"],
                                "score": None,
                                "short_reason": f"Gemini API錯誤: {error_msg}",
                                "topics_hit": [],
                                "analysis_failed": True,
                                "should_skip_save": True
                            }
                            logger.warning(f"⚠️ 文章 {post['id']} 分析失敗，保持未分析狀態")
                    
                    # 跳過後續的正常處理
                    continue
                
                # 累計token使用量（注意：Gemini可能不返回詳細的token統計）
                usage = response.get("usage", {})
                batch_prompt_tokens = usage.get("prompt_tokens", 0)
                batch_completion_tokens = usage.get("completion_tokens", 0)
                batch_total_tokens = usage.get("total_tokens", 0)
                
                total_prompt_tokens += batch_prompt_tokens
                total_completion_tokens += batch_completion_tokens
                total_tokens += batch_total_tokens
                api_calls_count += 1
                
                logger.info(f"批次 {batch_num} token使用量 - Prompt: {batch_prompt_tokens}, Completion: {batch_completion_tokens}, Total: {batch_total_tokens}")
                
                # 解析響應
                content = response["content"]
                
                logger.info(f"=== 批次 {batch_num} Gemini原始回應分析 ===")
                logger.info(f"回應總長度: {len(content)} 字符")
                logger.info(f"回應內容: {content}")
                logger.info("=== 原始回應結束 ===")
                
                # 嘗試解析 JSON
                try:
                    import json
                    import re
                    
                    # 嘗試從回應中提取 JSON 部分
                    json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                    if json_match:
                        json_content = json_match.group(1).strip()
                        logger.info(f"找到JSON標記，提取的內容: {json_content}")
                    else:
                        # 如果沒有標記，假設整個回應都是 JSON
                        json_content = content.strip()
                        logger.info(f"未找到JSON標記，使用整個回應作為JSON: {json_content}")
                    
                    # 修復常見的JSON格式錯誤
                    original_json = json_content
                    json_content = re.sub(r'\]\s*\]$', ']', json_content)
                    if original_json != json_content:
                        logger.info(f"修復JSON格式，修復前: {original_json}, 修復後: {json_content}")
                    
                    logger.info(f"嘗試解析JSON: {json_content}")
                    
                    # 解析 JSON
                    results_array = json.loads(json_content)
                    logger.info(f"JSON解析成功，結果類型: {type(results_array)}, 長度: {len(results_array) if isinstance(results_array, list) else 'N/A'}")
                    
                    # 確保結果是一個列表
                    if not isinstance(results_array, list):
                        logger.warning(f"Gemini回應不是有效的JSON數組: {json_content}")
                        raise ValueError("回應必須是一個JSON數組")
                    
                    # 驗證返回的結果數量
                    expected_count = len(batch_posts)
                    actual_returned = len(results_array)
                    
                    if actual_returned != expected_count:
                        logger.warning(f"⚠️ Gemini返回結果數量不匹配：期望 {expected_count} 篇，實際返回 {actual_returned} 篇")
                        
                        # 為缺失的文章添加失敗標記
                        if actual_returned < expected_count:
                            missing_count = expected_count - actual_returned
                            logger.warning(f"❌ 缺失 {missing_count} 篇文章的分析結果")
                            
                            for j in range(actual_returned, expected_count):
                                missing_post = batch_posts[j]
                                missing_result = {
                                    "post_id": missing_post["id"],
                                    "score": None,
                                    "short_reason": "Gemini分析被截斷，未返回結果",
                                    "topics_hit": [],
                                    "analysis_failed": True,
                                    "should_skip_save": True
                                }
                                results_array.append(missing_result)
                                logger.warning(f"⚠️ 文章 {missing_post['id']} Gemini分析失敗，保持未分析狀態")
                    
                    # 處理每個結果
                    for j, result in enumerate(results_array):
                        if j < len(batch_posts):
                            post = batch_posts[j]
                            
                            # 檢查結果是否有效
                            if result.get("analysis_failed") or result.get("should_skip_save"):
                                continue
                                
                            if result.get("score") is not None:
                                logger.info(f"完成文章 {i+j+1}/{total_posts}，評分: {result['score']}，命中主題: {result.get('topics_hit', [])}")
                                results.append(result)
                            else:
                                logger.warning(f"⚠️ 文章 {post['id']} Gemini分析結果無效：{result}")
                        else:
                            logger.warning(f"⚠️ 結果索引 {j} 超出批次範圍")
                            
                except json.JSONDecodeError as e:
                    logger.error(f"Gemini JSON 解析失敗: {str(e)}")
                    logger.error(f"原始回應: {content}")
                    
                    # 為當前批次的所有文章標記為分析失敗
                    for post in batch_posts:
                        failed_result = {
                            "post_id": post["id"],
                            "score": None,
                            "short_reason": "Gemini JSON解析失敗",
                            "topics_hit": [],
                            "analysis_failed": True,
                            "should_skip_save": True
                        }
                        logger.warning(f"⚠️ 文章 {post['id']} Gemini JSON解析失敗，保持未分析狀態")
                        
                except Exception as e:
                    logger.error(f"處理Gemini批次結果時出錯: {str(e)}")
                    continue
                    
        except Exception as e:
            logger.error(f"Gemini批量分析過程中出錯: {str(e)}")
        
        logger.info(f"Gemini批量分析完成，共處理 {len(results)}/{total_posts} 篇文章")
        
        # 記錄token使用統計
        logger.info(f"=== Gemini Token使用統計 ===")
        logger.info(f"API調用次數: {api_calls_count}")
        logger.info(f"總Prompt Tokens: {total_prompt_tokens:,}")
        logger.info(f"總Completion Tokens: {total_completion_tokens:,}")
        logger.info(f"總Tokens: {total_tokens:,}")
        logger.info(f"平均每篇文章Token: {total_tokens/total_posts:.1f}" if total_posts > 0 else "平均每篇文章Token: 0")
        
        # 在結果列表中添加token統計信息
        token_stats = {
            "_token_statistics": True,
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "total_tokens": total_tokens,
            "api_calls_count": api_calls_count,
            "analyzed_posts_count": len(results),
            "requested_posts_count": total_posts,
            "average_tokens_per_post": total_tokens/len(results) if len(results) > 0 else 0
        }
        results.append(token_stats)
        
        return results
    
    def generate_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌生成單篇內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數
            
        Returns:
            Dict: 生成結果
        """
        try:
            from ai.prompt_manager import get_content_creation_prompt
            
            # 獲取品牌資訊
            brand_info = self._load_brand_info(brand_id)
            
            # 獲取創作提示詞
            messages = get_content_creation_prompt(brand_info, creation_params)
            
            # 發送請求
            response = self.chat_completion(
                messages=messages,
                is_content_generation=True,  # 這是內容生成任務
                temperature=float(creation_params.get('creativity_level', 3)) * 0.2  # 將 1-5 轉為 0.2-1.0
            )
            
            return {
                'content': response['content'],
                'model': response['model'],
                'usage': response['usage']
            }
            
        except Exception as e:
            logger.error(f"Gemini 內容生成失敗: {str(e)}")
            return {
                'content': f'內容生成失敗: {str(e)}',
                'error': str(e)
            }
    
    def generate_batch_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌批量生成內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數
            
        Returns:
            Dict: 生成結果
        """
        try:
            from ai.prompt_manager import get_content_batch_creation_prompt
            
            # 獲取品牌資訊
            brand_info = self._load_brand_info(brand_id)
            
            # 獲取批量創作提示詞
            messages = get_content_batch_creation_prompt(brand_info, creation_params)
            
            # 發送請求
            response = self.chat_completion(
                messages=messages,
                is_content_generation=True,
                temperature=float(creation_params.get('creativity_level', 3)) * 0.2,
                max_tokens=4096  # 批量生成需要更多 tokens
            )
            
            # 解析批量內容
            raw_content = response['content']
            expected_count = creation_params.get('content_count', 1)
            contents = self._parse_batch_content(raw_content, expected_count)
            
            return {
                'contents': contents,
                'model': response['model'],
                'usage': response['usage'],
                'raw_response': raw_content
            }
            
        except Exception as e:
            logger.error(f"Gemini 批量內容生成失敗: {str(e)}")
            return {
                'contents': [],
                'error': str(e)
            }
    
    def _parse_batch_content(self, raw_content: str, expected_count: int) -> List[str]:
        """解析批量生成的內容"""
        import re
        
        # 嘗試按編號分割 (1. 2. 3. 或 【1】【2】【3】等格式)
        patterns = [
            r'\d+\.\s*(.+?)(?=\d+\.|$)',  # 1. 2. 3. 格式
            r'【\d+】\s*(.+?)(?=【\d+】|$)',  # 【1】【2】【3】格式
            r'\(\d+\)\s*(.+?)(?=\(\d+\)|$)',  # (1) (2) (3) 格式
            r'內容\d+[：:]\s*(.+?)(?=內容\d+[：:]|$)',  # 內容1: 內容2: 格式
        ]
        
        contents = []
        
        for pattern in patterns:
            matches = re.findall(pattern, raw_content, re.DOTALL | re.IGNORECASE)
            if matches:
                contents = [match.strip() for match in matches if match.strip()]
                break
        
        # 如果沒有找到分割模式，嘗試按段落分割
        if not contents:
            paragraphs = [p.strip() for p in raw_content.split('\n\n') if p.strip()]
            if len(paragraphs) >= expected_count:
                contents = paragraphs[:expected_count]
        
        # 如果還是沒有足夠的內容，將整個回應作為單一內容
        if len(contents) < expected_count:
            contents = [raw_content.strip()]
        
        return contents[:expected_count]


# 便利函數 (類似 openai_client.py 中的便利函數)
def generate_content_gemini(prompt: str, system_prompt: Optional[str] = None) -> str:
    """
    使用 Gemini 生成內容的便利函數
    
    Args:
        prompt: 用戶提示詞
        system_prompt: 系統提示詞
        
    Returns:
        str: 生成的內容
    """
    try:
        client = GeminiClient()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat_completion(messages, is_content_generation=True)
        return response["content"]
        
    except Exception as e:
        logger.error(f"Gemini 便利函數生成內容失敗: {str(e)}")
        return f"生成失敗: {str(e)}"


def analyze_post_for_brand_gemini(post: Dict, brand_id: str) -> Dict:
    """
    使用 Gemini 分析爆文與品牌相關性的便利函數
    
    Args:
        post: 爆文數據
        brand_id: 品牌ID
        
    Returns:
        Dict: 分析結果
    """
    try:
        client = GeminiClient()
        return client.analyze_brand_relevance(post.get('text', ''), brand_id)
        
    except Exception as e:
        logger.error(f"Gemini 便利函數分析失敗: {str(e)}")
        return {
            'relevance_score': 0,
            'explanation': f'分析失敗: {str(e)}',
            'error': str(e)
        } 