#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - AI 客戶端管理器
統一管理 OpenAI 和 Gemini API 客戶端，根據配置自動選擇
"""

import logging
from typing import Dict, List, Any, Optional
from core.config import ConfigManager

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ai_client_manager")

class AIClientManager:
    """AI 客戶端管理器，統一管理不同的 AI 提供商"""
    _instance = None  # 單例模式
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(AIClientManager, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化 AI 客戶端管理器"""
        if self.initialized:
            return
            
        self.config = ConfigManager()
        self.openai_client = None
        self.gemini_client = None
        self.current_provider = None
        
        self.initialized = True
        logger.info("AI 客戶端管理器初始化完成")
    
    def get_current_provider(self) -> str:
        """獲取當前的 AI 提供商"""
        # 重新載入配置以獲取最新設定
        self.config.reload_config()
        provider = self.config.get_ai_provider()
        
        if provider != self.current_provider:
            # 提供商發生變化，重置客戶端
            self.current_provider = provider
            logger.info(f"AI 提供商切換為: {provider}")
        
        return provider
    
    def get_client(self):
        """獲取當前配置的 AI 客戶端"""
        provider = self.get_current_provider()
        
        if provider == "gemini":
            return self.get_gemini_client()
        else:
            return self.get_openai_client()
    
    def get_openai_client(self):
        """獲取 OpenAI 客戶端"""
        if self.openai_client is None:
            try:
                from ai.openai_client import OpenAIClient
                self.openai_client = OpenAIClient()
                logger.info("OpenAI 客戶端初始化成功")
            except Exception as e:
                logger.error(f"OpenAI 客戶端初始化失敗: {e}")
                raise
        return self.openai_client
    
    def get_gemini_client(self):
        """獲取 Gemini 客戶端"""
        if self.gemini_client is None:
            try:
                from ai.gemini_client import GeminiClient
                self.gemini_client = GeminiClient()
                logger.info("Gemini 客戶端初始化成功")
            except Exception as e:
                logger.error(f"Gemini 客戶端初始化失敗: {e}")
                raise
        return self.gemini_client
    
    def chat_completion(self, 
                      messages: List[Dict[str, str]], 
                      model: Optional[str] = None,
                      is_content_generation: bool = False,
                      temperature: float = 0.7,
                      max_tokens: Optional[int] = None) -> Dict:
        """
        統一的聊天完成接口
        
        Args:
            messages: 對話訊息列表
            model: 指定模型名稱，如果未指定則根據用途和提供商選擇
            is_content_generation: 是否為內容生成
            temperature: 溫度參數
            max_tokens: 最大生成 token 數
            
        Returns:
            Dict: API 響應
        """
        client = self.get_client()
        return client.chat_completion(
            messages=messages,
            model=model,
            is_content_generation=is_content_generation,
            temperature=temperature,
            max_tokens=max_tokens
        )
    
    def analyze_brand_relevance(self, post_text: str, brand_id: str) -> Dict:
        """
        分析爆文與品牌的相關性
        
        Args:
            post_text: 爆文內容
            brand_id: 品牌ID
            
        Returns:
            Dict: 分析結果
        """
        client = self.get_client()
        return client.analyze_brand_relevance(post_text, brand_id)
    
    def generate_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌生成單篇內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數
            
        Returns:
            Dict: 生成結果
        """
        client = self.get_client()
        return client.generate_content_for_brand(brand_id, creation_params)
    
    def generate_batch_content_for_brand(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """
        為品牌批量生成內容
        
        Args:
            brand_id: 品牌ID
            creation_params: 創作參數
            
        Returns:
            Dict: 生成結果
        """
        client = self.get_client()
        
        # 檢查客戶端是否支援批量生成
        if hasattr(client, 'generate_batch_content_for_brand'):
            return client.generate_batch_content_for_brand(brand_id, creation_params)
        else:
            # 如果不支援批量生成，則進行多次單篇生成
            logger.warning(f"當前 AI 提供商不支援批量生成，將進行多次單篇生成")
            return self._fallback_batch_generation(brand_id, creation_params)
    
    def _fallback_batch_generation(self, brand_id: str, creation_params: Dict[str, Any]) -> Dict:
        """備用的批量生成方法，通過多次單篇生成實現"""
        content_count = creation_params.get('content_count', 1)
        contents = []
        total_usage = {
            'prompt_tokens': 0,
            'completion_tokens': 0,
            'total_tokens': 0
        }
        
        client = self.get_client()
        
        for i in range(content_count):
            try:
                result = client.generate_content_for_brand(brand_id, creation_params)
                if 'content' in result:
                    contents.append(result['content'])
                
                # 累計 token 使用量
                if 'usage' in result:
                    for key in total_usage:
                        total_usage[key] += result['usage'].get(key, 0)
                        
            except Exception as e:
                logger.error(f"批量生成第 {i+1} 篇內容失敗: {e}")
                contents.append(f"生成失敗: {e}")
        
        return {
            'contents': contents,
            'model': self.get_current_provider(),
            'usage': total_usage,
            'method': 'fallback_batch'
        }
    
    def test_api_connection(self) -> Dict:
        """測試當前 AI 提供商的 API 連接"""
        try:
            provider = self.get_current_provider()
            
            # 簡單的測試訊息
            test_messages = [
                {"role": "user", "content": "請回覆 'API 連接測試成功'"}
            ]
            
            response = self.chat_completion(
                messages=test_messages,
                temperature=0.1,
                max_tokens=50
            )
            
            return {
                'success': True,
                'provider': provider,
                'response': response.get('content', ''),
                'model': response.get('model', ''),
                'message': f'{provider.title()} API 連接測試成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'provider': self.get_current_provider(),
                'error': str(e),
                'message': f'API 連接測試失敗: {e}'
            }
    
    def get_available_models(self) -> List[str]:
        """獲取當前提供商可用的模型列表"""
        provider = self.get_current_provider()
        return self.config.get_available_models(provider)
    
    def _load_brand_info(self, brand_id: str) -> Dict:
        """
        載入品牌資訊
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            Dict: 品牌資訊
        """
        client = self.get_client()
        if hasattr(client, '_load_brand_info'):
            return client._load_brand_info(brand_id)
        else:
            # 如果客戶端沒有此方法，直接從配置中獲取
            brand_config = self.config.get_brand_config(brand_id)
            if not brand_config:
                logger.warning(f"找不到品牌 {brand_id} 的配置，使用預設值")
                return {
                    "name": brand_id.replace("_", " ").title(),
                    "intention": "未提供品牌寫作意圖",
                    "emotion_function": "未提供希望給讀者的感受",
                    "core_drives": "未提供內容核心",
                    "when_this_language_is_needed": "一般大眾",
                    "redlines": "未提供排除特徵"
                }
            return brand_config
    
    def refresh_clients(self):
        """刷新所有客戶端（用於設定變更後）"""
        logger.info("刷新 AI 客戶端...")
        self.openai_client = None
        self.gemini_client = None
        self.current_provider = None
        self.config.reload_config()
        logger.info("AI 客戶端刷新完成")


# 全域實例
ai_manager = AIClientManager()


# 便利函數
def get_ai_client():
    """獲取當前配置的 AI 客戶端"""
    return ai_manager.get_client()


def chat_completion_unified(messages: List[Dict[str, str]], 
                          model: Optional[str] = None,
                          is_content_generation: bool = False,
                          temperature: float = 0.7,
                          max_tokens: Optional[int] = None) -> Dict:
    """統一的聊天完成便利函數"""
    return ai_manager.chat_completion(
        messages=messages,
        model=model,
        is_content_generation=is_content_generation,
        temperature=temperature,
        max_tokens=max_tokens
    )


def analyze_brand_relevance_unified(post_text: str, brand_id: str) -> Dict:
    """統一的品牌相關性分析便利函數"""
    return ai_manager.analyze_brand_relevance(post_text, brand_id)


def generate_content_unified(brand_id: str, creation_params: Dict[str, Any]) -> Dict:
    """統一的內容生成便利函數"""
    return ai_manager.generate_content_for_brand(brand_id, creation_params) 