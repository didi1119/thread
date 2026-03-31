import os
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional

class ContentGenerator:
    """內容生成器基類，實現核心功能並支援多種生成模式"""
    
    def __init__(self, brand_id: str):
        """初始化內容生成器
        
        Args:
            brand_id: 品牌ID
        """
        self.brand_id = brand_id
        self.brand_path = Path(f"brands/{brand_id}")
        self.load_configs()
    
    def load_configs(self):
        """載入品牌相關的所有配置"""
        # 載入品牌配置
        self.brand_config_path = self.brand_path / "brand_config.yaml"
        with open(self.brand_config_path, "r", encoding="utf-8") as f:
            self.brand_config = yaml.safe_load(f)
        
        # 載入寫作風格
        self.writing_styles_path = self.brand_path / "writing_styles.yaml"
        if self.writing_styles_path.exists():
            with open(self.writing_styles_path, "r", encoding="utf-8") as f:
                self.writing_styles = yaml.safe_load(f)
        else:
            self.writing_styles = {}
        
        # 載入主題生成器配置
        self.post_generator_path = self.brand_path / "post_generator.yaml"
        if self.post_generator_path.exists():
            with open(self.post_generator_path, "r", encoding="utf-8") as f:
                self.generator_config = yaml.safe_load(f)
        else:
            # 如果post_generator.yaml不存在，則創建默認配置
            self.generator_config = self._create_default_post_generator()
            self.save_generator_config()
        
        # 載入主題池
        self.topics_pool_path = self.brand_path / "topics_pool.txt"
        if self.topics_pool_path.exists():
            with open(self.topics_pool_path, "r", encoding="utf-8") as f:
                self.topics_pool = [line.strip() for line in f.readlines() if line.strip()]
        else:
            self.topics_pool = []
    
    def save_generator_config(self):
        """保存主題生成器配置到文件"""
        with open(self.post_generator_path, "w", encoding="utf-8") as f:
            yaml.dump(self.generator_config, f, default_flow_style=False, allow_unicode=True)
    
    def sync_with_brand_config(self):
        """與品牌配置同步，更新主題生成器配置"""
        # 重新載入品牌配置
        with open(self.brand_config_path, "r", encoding="utf-8") as f:
            self.brand_config = yaml.safe_load(f)
        
        # 更新主題生成器配置
        updated_config = self._create_default_post_generator()
        
        # 保留用戶可能已修改的部分
        if "theme_generation" in self.generator_config:
            # 保留用戶定義的主題類型
            if "theme_types" in self.generator_config["theme_generation"] and "theme_types" in updated_config["theme_generation"]:
                for theme_type, config in self.generator_config["theme_generation"]["theme_types"].items():
                    if theme_type not in updated_config["theme_generation"]["theme_types"]:
                        updated_config["theme_generation"]["theme_types"][theme_type] = config
        
        self.generator_config = updated_config
        self.save_generator_config()
    
    def get_brand_info(self) -> Dict[str, Any]:
        """獲取品牌信息
        
        Returns:
            Dict[str, Any]: 品牌信息
        """
        return {
            "brand_id": self.brand_id,
            "brand_name": self.brand_config.get("brand_name", ""),
            "description": self.brand_config.get("description", ""),
            "core_drives": self.brand_config.get("core_drives", []),
            "emotion_functions": self.brand_config.get("emotion_function", {}),
            "speak_as": self.brand_config.get("speak_as", []),
            "language_essence": self.brand_config.get("language_essence", {}),
            "flexibility": self.brand_config.get("flexibility", {}),
            "when_needed": self.brand_config.get("when_this_language_is_needed", [])
        }
    
    def get_available_theme_types(self) -> List[str]:
        """獲取可用的主題類型
        
        Returns:
            List[str]: 主題類型列表
        """
        if "theme_generation" in self.generator_config and "theme_types" in self.generator_config["theme_generation"]:
            theme_types = self.generator_config["theme_generation"]["theme_types"]
            
            # 檢查theme_types是否為列表（forest_house品牌的格式）
            if isinstance(theme_types, list):
                result = []
                for item in theme_types:
                    if isinstance(item, dict):
                        # 每個項目是一個字典，取其第一個鍵
                        result.extend(item.keys())
                return result
            
            # 字典格式（原始預期格式）
            elif isinstance(theme_types, dict):
                return list(theme_types.keys())
        
        # 默認主題類型
        return ["自我對話型", "自然隱喻型", "哲思提問型"]

# 接下來實現支線三中的三種創作模式

class BrandStyleGenerator(ContentGenerator):
    """品牌風格原創生成模式"""
    
    def __init__(self, brand_id: str):
        super().__init__(brand_id)
        # 在這裡可以添加特定於此模式的初始化邏輯
    
    # 從 content_generator.py 和 ai_integration.py 中整合功能
    # 將在後續實現
    
class ViralReferenceGenerator(ContentGenerator):
    """爆文參考模式"""
    
    def __init__(self, brand_id: str):
        super().__init__(brand_id)
        # 在這裡可以添加特定於此模式的初始化邏輯
    
    # 將在後續實現
    
class BrandToneProcessor(ContentGenerator):
    """品牌調性爆文處理模式"""
    
    def __init__(self, brand_id: str):
        super().__init__(brand_id)
        # 在這裡可以添加特定於此模式的初始化邏輯
    
    # 將在後續實現
