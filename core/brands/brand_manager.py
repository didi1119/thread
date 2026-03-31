#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
品牌管理器
負責管理品牌配置和相關功能
"""

import os
import yaml
import logging
from typing import List, Dict, Any, Optional, Tuple

# 配置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BrandManager:
    """品牌管理器"""
    
    def __init__(self, brands_dir: str = "brands"):
        """
        初始化品牌管理器
        
        Args:
            brands_dir: 品牌目錄路徑
        """
        self.brands_dir = brands_dir
        self.brands = {}
        logger.info(f"品牌管理器初始化完成，品牌目錄: {brands_dir}")
        
        # 載入所有品牌
        self.load_all_brands()
    
    def load_all_brands(self) -> None:
        """載入所有品牌配置"""
        if not os.path.exists(self.brands_dir):
            logger.warning(f"品牌目錄不存在: {self.brands_dir}")
            return
        
        brand_count = 0
        for item in os.listdir(self.brands_dir):
            brand_path = os.path.join(self.brands_dir, item)
            if os.path.isdir(brand_path) and item not in ["templates", "__pycache__"]:
                config_file = os.path.join(brand_path, "brand_config.yaml")
                if os.path.exists(config_file):
                    try:
                        with open(config_file, 'r', encoding='utf-8') as f:
                            config_data = yaml.safe_load(f)
                            self.brands[item] = {
                                'id': item,
                                'name': config_data.get('name', item),
                                'description': config_data.get('description', ''),
                                'config': config_data
                            }
                            brand_count += 1
                    except Exception as e:
                        logger.error(f"載入品牌 {item} 的配置時出錯: {e}")
        
        logger.info(f"成功載入 {brand_count} 個品牌")
    
    def get_all_brands(self) -> List[Tuple[str, str]]:
        """
        獲取所有品牌列表
        
        Returns:
            品牌列表，每個元素是 (brand_id, brand_name) 的元組
        """
        brands_list = []
        for brand_id, brand_info in self.brands.items():
            brands_list.append((brand_id, brand_info['name']))
        
        return brands_list
    
    def get_brand(self, brand_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取指定品牌的信息
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            品牌信息字典，如果品牌不存在則返回None
        """
        return self.brands.get(brand_id)
    
    def brand_exists(self, brand_id: str) -> bool:
        """
        檢查品牌是否存在
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            品牌是否存在
        """
        return brand_id in self.brands
    
    def get_brand_names(self) -> List[str]:
        """
        獲取所有品牌名稱
        
        Returns:
            品牌名稱列表
        """
        return [brand_info['name'] for brand_info in self.brands.values()]
    
    def get_brand_ids(self) -> List[str]:
        """
        獲取所有品牌ID
        
        Returns:
            品牌ID列表
        """
        return list(self.brands.keys())
    
    def create_brand(self, brand_id: str, brand_name: str, description: str = "") -> bool:
        """
        創建新品牌
        
        Args:
            brand_id: 品牌ID
            brand_name: 品牌名稱
            description: 品牌描述
            
        Returns:
            是否創建成功
        """
        try:
            # 檢查品牌是否已存在
            if self.brand_exists(brand_id):
                logger.warning(f"品牌已存在: {brand_id}")
                return False
            
            # 創建品牌目錄
            brand_path = os.path.join(self.brands_dir, brand_id)
            os.makedirs(brand_path, exist_ok=True)
            
            # 創建基本配置文件
            config_data = {
                'name': brand_name,
                'description': description,
                'language_essence': {
                    'intention': [],
                    'rhythm_preference': []
                },
                'core_drives': [],
                'when_this_language_is_needed': [],
                'flexibility': {
                    'allows': [],
                    'redlines': []
                }
            }
            
            config_file = os.path.join(brand_path, "brand_config.yaml")
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            
            # 更新內存中的品牌信息
            self.brands[brand_id] = {
                'id': brand_id,
                'name': brand_name,
                'description': description,
                'config': config_data
            }
            
            logger.info(f"成功創建品牌: {brand_id} ({brand_name})")
            return True
            
        except Exception as e:
            logger.error(f"創建品牌時出錯: {e}")
            return False
    
    def update_brand(self, brand_id: str, config_data: Dict[str, Any]) -> bool:
        """
        更新品牌配置
        
        Args:
            brand_id: 品牌ID
            config_data: 新的配置數據
            
        Returns:
            是否更新成功
        """
        try:
            if not self.brand_exists(brand_id):
                logger.error(f"品牌不存在: {brand_id}")
                return False
            
            # 保存到文件
            config_file = os.path.join(self.brands_dir, brand_id, "brand_config.yaml")
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            
            # 更新內存中的配置
            self.brands[brand_id]['config'] = config_data
            if 'name' in config_data:
                self.brands[brand_id]['name'] = config_data['name']
            if 'description' in config_data:
                self.brands[brand_id]['description'] = config_data['description']
            
            logger.info(f"成功更新品牌配置: {brand_id}")
            return True
            
        except Exception as e:
            logger.error(f"更新品牌配置時出錯: {e}")
            return False
    
    def delete_brand(self, brand_id: str) -> bool:
        """
        刪除品牌
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            是否刪除成功
        """
        try:
            if not self.brand_exists(brand_id):
                logger.error(f"品牌不存在: {brand_id}")
                return False
            
            # 刪除品牌目錄（謹慎操作）
            import shutil
            brand_path = os.path.join(self.brands_dir, brand_id)
            shutil.rmtree(brand_path)
            
            # 從內存中移除
            del self.brands[brand_id]
            
            logger.info(f"成功刪除品牌: {brand_id}")
            return True
            
        except Exception as e:
            logger.error(f"刪除品牌時出錯: {e}")
            return False 