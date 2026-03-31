#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 配置管理
處理系統配置、環境變量和品牌設定
"""

import os
import yaml
import logging
from typing import Dict, Optional, Any
from dotenv import load_dotenv

# Use the centralized path manager
from .path_manager import path_manager

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("config")

class ConfigManager:
    """配置管理類，負責載入和管理所有系統配置"""
    _instance = None  # 單例模式
    
    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ConfigManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
            
        self.config_file = path_manager.get_config_path()
        self.env_file = path_manager.get_env_path()
        
        load_dotenv(dotenv_path=self.env_file)
        logger.info(f"從 {self.env_file} 載入環境變量")

        self.config = {}
        self.brands_config = {}
        self.load_config()
        self._initialized = True
    
    def load_config(self):
        """載入配置文件"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f) or {}
            logger.info(f"從 {self.config_file} 載入配置")
        except FileNotFoundError:
            logger.warning(f"配置文件 {self.config_file} 不存在，將使用預設值")
            self.config = {}
        except Exception as e:
            logger.error(f"讀取配置文件 {self.config_file} 時出錯: {e}")
            self.config = {}
    
    def load_brand_config(self, brand_id: str):
        """載入品牌配置"""
        if brand_id in self.brands_config:
            return self.brands_config[brand_id]
            
        brand_config_file = os.path.join(path_manager.get_brands_dir(), brand_id, 'brand_config.yaml')
        
        try:
            with open(brand_config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}
                self.brands_config[brand_id] = config_data
                logger.info(f"成功載入品牌 '{brand_id}' 的配置")
                return config_data
        except FileNotFoundError:
            logger.warning(f"品牌 '{brand_id}' 的配置文件不存在: {brand_config_file}")
            self.brands_config[brand_id] = {}
            return {}
        except Exception as e:
            logger.error(f"讀取品牌 '{brand_id}' 配置文件時出錯: {e}")
            self.brands_config[brand_id] = {}
            return {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """獲取系統配置項"""
        # 優先從環境變量獲取
        env_key = key.upper()
        if env_key in os.environ:
            return os.environ[env_key]
            
        # 從配置文件獲取
        return self.config.get(key, default)
    
    def get_brand_config(self, brand_id: str, key: str = None, default: Any = None) -> Any:
        """獲取品牌配置項"""
        brand_config = self.load_brand_config(brand_id)
        if key:
            return brand_config.get(key, default)
        return brand_config
    
    def get_openai_api_key(self) -> str:
        """獲取 OpenAI API Key"""
        # 優先從環境變量讀取
        api_key = os.environ.get("OPENAI_API_KEY", "")
        
        # 如果環境變量中沒有，嘗試從配置文件獲取
        if not api_key:
            api_key = self.get("openai_api_key", "")
        
        # 如果配置中是 'your-openai-api-key-here'，忽略它
        if api_key == 'your-openai-api-key-here' or api_key == 'your-ope************here':
            api_key = ""
        
        # 如果還是沒有，嘗試從配置的 openai 部分獲取
        if not api_key and "openai" in self.config and "api_key" in self.config["openai"]:
            api_key = self.config["openai"]["api_key"]
        
        # 記錄 API 金鑰狀態（但不記錄具體值）
        if api_key:
            logger.info("成功獲取 OpenAI API 金鑰")
        else:
            logger.warning("未找到 OpenAI API 金鑰，請確認 .env 檔案或配置文件中設定了 OPENAI_API_KEY")
        
        return api_key
    
    def get_brand_analysis_model(self, force_config: bool = False) -> str:
        """
        獲取品牌分析使用的 OpenAI 模型名稱
        
        Args:
            force_config: 是否強制使用配置文件的設定（忽略環境變量）
            
        Returns:
            str: 模型名稱
        """
        model = ""
        
        # 從配置文件 openai 部分獲取
        if "openai" in self.config and "brand_analysis_model" in self.config["openai"]:
            model = self.config["openai"]["brand_analysis_model"]
            logger.info(f"從配置文件讀取品牌分析模型: {model}")
        
        # 如果沒有強制使用配置文件，且環境變量存在，則使用環境變量
        if not force_config:
            env_model = os.environ.get("OPENAI_BRAND_ANALYSIS_MODEL", "")
            if env_model:
                if model:
                    logger.info(f"環境變量 OPENAI_BRAND_ANALYSIS_MODEL={env_model} 覆蓋了配置文件中的設定 {model}")
                model = env_model
        
        # 如果還是沒有，使用默認值
        if not model:
            model = "gpt-4.1-nano"  # 默認使用 gpt-4.1-nano 進行分析
            logger.info(f"未設定品牌分析模型，使用默認值: {model}")
        
        return model
    
    def get_content_generation_model(self) -> str:
        """獲取內容生成使用的 OpenAI 模型名稱"""
        # 先從環境變量獲取
        model = os.environ.get("OPENAI_CONTENT_GENERATION_MODEL", "")
        
        # 如果沒有，從配置文件 openai 部分獲取
        if not model and "openai" in self.config and "content_generation_model" in self.config["openai"]:
            model = self.config["openai"]["content_generation_model"]
        
        # 如果還是沒有，使用默認值
        if not model:
            model = "gpt-4.1"  # 默認使用 gpt-4.1 進行內容生成
        
        return model
    
    def get_gemini_api_key(self) -> str:
        """獲取 Gemini API Key"""
        # 優先從環境變量讀取
        api_key = os.environ.get("GOOGLE_API_KEY", "")
        
        # 如果環境變量中沒有，嘗試從配置文件獲取
        if not api_key:
            api_key = self.get("google_api_key", "")
        
        # 如果配置中是預設值，忽略它
        if api_key == 'your-google-api-key-here':
            api_key = ""
        
        # 如果還是沒有，嘗試從配置的 gemini 部分獲取
        if not api_key and "gemini" in self.config and "api_key" in self.config["gemini"]:
            api_key = self.config["gemini"]["api_key"]
        
        # 記錄 API 金鑰狀態（但不記錄具體值）
        if api_key:
            logger.info("成功獲取 Gemini API 金鑰")
        else:
            logger.warning("未找到 Gemini API 金鑰，請確認 .env 檔案或配置文件中設定了 GOOGLE_API_KEY")
        
        return api_key
    
    def get_gemini_brand_analysis_model(self) -> str:
        """獲取 Gemini 品牌分析使用的模型名稱"""
        # 先從環境變量獲取
        model = os.environ.get("GEMINI_BRAND_ANALYSIS_MODEL", "")
        
        # 如果沒有，從配置文件 gemini 部分獲取
        if not model and "gemini" in self.config and "brand_analysis_model" in self.config["gemini"]:
            model = self.config["gemini"]["brand_analysis_model"]
        
        # 如果還是沒有，使用默認值
        if not model:
            model = "gemini-2.5-flash-preview-05-20"  # 默認使用 gemini-2.5-flash-preview-05-20 進行分析
        
        return model
    
    def get_gemini_content_generation_model(self) -> str:
        """獲取 Gemini 內容生成使用的模型名稱"""
        # 先從環境變量獲取
        model = os.environ.get("GEMINI_CONTENT_GENERATION_MODEL", "")
        
        # 如果沒有，從配置文件 gemini 部分獲取
        if not model and "gemini" in self.config and "content_generation_model" in self.config["gemini"]:
            model = self.config["gemini"]["content_generation_model"]
        
        # 如果還是沒有，使用默認值
        if not model:
            model = "gemini-2.5-flash-preview-05-20"  # 默認使用 gemini-2.5-flash-preview-05-20 進行內容生成
        
        return model
    
    def get_ai_provider(self) -> str:
        """獲取當前使用的 AI 提供商 (openai 或 gemini)"""
        # 先從環境變量獲取
        provider = os.environ.get("AI_PROVIDER", "")
        
        # 如果沒有，從配置文件獲取
        if not provider:
            provider = self.get("ai_provider", "openai")  # 默認使用 OpenAI
        
        # 處理註釋和空白字符
        provider = provider.split("#")[0].strip()  # 移除註釋
        
        return provider.lower()
    
    def get_available_models(self, provider: str = None) -> list:
        """獲取指定提供商的可用模型列表"""
        if provider is None:
            provider = self.get_ai_provider()
        
        provider = provider.lower()
        
        if provider == "openai":
            if "openai" in self.config and "available_models" in self.config["openai"]:
                return self.config["openai"]["available_models"]
            else:
                return ["gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano"]  # 默認 OpenAI 模型
        
        elif provider == "gemini":
            if "gemini" in self.config and "available_models" in self.config["gemini"]:
                return self.config["gemini"]["available_models"]
            else:
                return ["gemini-2.5-flash-preview-05-20", "gemini-2.5-pro-preview-06-05"]  # 默認 Gemini 模型
        
        else:
            return []
    
    def set_brand_analysis_model(self, model_name: str) -> None:
        """設置品牌分析使用的 OpenAI 模型名稱"""
        if "openai" not in self.config:
            self.config["openai"] = {}
        self.config["openai"]["brand_analysis_model"] = model_name
        logger.info(f"已設置品牌分析模型為 {model_name}")
    
    def set_content_generation_model(self, model_name: str) -> None:
        """設置內容生成使用的 OpenAI 模型名稱"""
        if "openai" not in self.config:
            self.config["openai"] = {}
        self.config["openai"]["content_generation_model"] = model_name
        logger.info(f"已設置內容生成模型為 {model_name}")
    
    def get_db_path(self) -> str:
        """獲取資料庫路徑"""
        return self.get("db_path", "threads_viral_db.sqlite")
    
    def get_crawler_config(self) -> Dict:
        """獲取爬蟲相關配置"""
        return {
            "max_posts_per_account": int(self.get("max_posts_per_account", 20)),
            "min_likes_threshold": int(self.get("min_likes_threshold", 1000)),
            "scroll_count": int(self.get("scroll_count", 15)),
            "debug_mode": self.get("debug_mode", "false").lower() == "true"
        }
    
    def get_all_brands(self) -> list:
        """獲取所有品牌ID列表"""
        brands_dir = path_manager.get_brands_dir()
        if not os.path.exists(brands_dir):
            return []
            
        # 獲取品牌目錄中的所有子目錄，排除templates和隱藏目錄
        brands = []
        for item in os.listdir(brands_dir):
            if os.path.isdir(os.path.join(brands_dir, item)) and item != "templates" and not item.startswith("."):
                brands.append(item)
                
        return brands
    
    def reload_config(self):
        """重新載入配置檔案和所有品牌配置"""
        logger.info(f"重新載入配置檔案: {self.config_file}")
        
        # Reload .env file
        load_dotenv(dotenv_path=self.env_file, override=True)
        
        # 重新載入主配置
        self.load_config()
        
        # 清除所有品牌配置的快取
        self.brands_config = {}
        
        # 載入預設品牌配置
        default_brand = self.get("system", {}).get("default_brand", "")
        if default_brand:
            self.load_brand_config(default_brand)
            
        return self.config
        
    def save_config(self):
        """將當前配置保存到配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"配置已保存到 {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"保存配置文件時出錯: {str(e)}")
            return False
