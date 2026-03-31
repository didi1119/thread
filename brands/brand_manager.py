#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
品牌設定和管理模組
處理品牌相關的所有操作
"""

import os
import sys
import yaml
import shutil
import json
import csv
from typing import Dict, List, Any, Optional
from datetime import datetime

from core.config import ConfigManager

class BrandManager:
    """品牌管理器類"""
    
    def __init__(self, brand_id: Optional[str] = None, config_manager: Optional[ConfigManager] = None):
        """初始化品牌管理器
        
        Args:
            brand_id: 品牌ID，如果提供則立即載入該品牌
            config_manager: 配置管理器實例，如果為None則創建新實例
        """
        # 初始化配置管理器
        self.config = config_manager if config_manager else ConfigManager()
        
        # 品牌資訊
        self.brand_id = None
        self.brand_config = None
        self.persona = None
        self.categories = None
        self.writing_styles = None
        
        # 如果提供了品牌ID，載入該品牌
        if brand_id:
            self.load_brand(brand_id)
    
    def load_brand(self, brand_id: str) -> bool:
        """載入品牌資訊
        
        Args:
            brand_id: 品牌ID
            
        Returns:
            bool: 載入是否成功
        """
        self.brand_id = brand_id
        
        # 嘗試多種路徑格式和基礎路徑
        base_paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), brand_id),  # brands/forest_house
            os.path.dirname(os.path.abspath(__file__)),  # brands 目錄
            ".",  # 當前目錄
            "..",  # 上一層目錄
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),  # 項目根目錄
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),  # 項目上層目錄
        ]
        
        path_formats = [
            "",  # 直接使用路徑
            f"{brand_id}",  # 目錄名與品牌名相同
            f"{brand_id}-content",  # 加上 -content 後綴
            f"{brand_id}_content",  # 加上 _content 後綴
        ]
        
        brand_path = None
        for base_path in base_paths:
            for path_format in path_formats:
                path = os.path.join(base_path, path_format) if path_format else base_path
                if os.path.exists(path) and os.path.isdir(path):
                    # 檢查這個目錄是否包含必要的品牌檔案
                    config_file = os.path.join(path, "brand_config.yaml")
                    if os.path.exists(config_file):
                        brand_path = path
                        break
            if brand_path:
                break
        
        if not brand_path:
            print(f"找不到品牌 '{brand_id}' 的資料夾")
            return False
        
        print(f"找到品牌資料夾: {brand_path}")
        
        # 載入品牌配置
        config_path = os.path.join(brand_path, "brand_config.yaml")
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
                # 檢查配置檔案格式
                if "brands" in config_data and brand_id in config_data["brands"]:
                    # 舊格式: {"brands": {"forest_house": {...}}}
                    self.brand_config = config_data["brands"][brand_id]
                elif "id" in config_data and config_data["id"] == brand_id:
                    # 新格式: {"id": "forest_house", ...}
                    self.brand_config = config_data
                else:
                    print(f"在配置文件中找不到品牌 '{brand_id}' 的設定")
                    return False
        except Exception as e:
            print(f"載入品牌配置時出錯: {str(e)}")
            return False
        
        # 載入品牌人格
        persona_path = os.path.join(brand_path, "persona.yaml")
        if os.path.exists(persona_path):
            try:
                with open(persona_path, 'r', encoding='utf-8') as f:
                    self.persona = yaml.safe_load(f)
            except Exception as e:
                print(f"載入品牌人格時出錯: {str(e)}")
        
        # 載入內容分類
        categories_path = os.path.join(brand_path, "categories.yaml")
        if os.path.exists(categories_path):
            try:
                with open(categories_path, 'r', encoding='utf-8') as f:
                    self.categories = yaml.safe_load(f)
            except Exception as e:
                print(f"載入內容分類時出錯: {str(e)}")
        
        # 載入寫作風格
        writing_styles_path = os.path.join(brand_path, "writing_styles.yaml")
        if os.path.exists(writing_styles_path):
            try:
                with open(writing_styles_path, 'r', encoding='utf-8') as f:
                    styles_data = yaml.safe_load(f)
                    if "writing_styles" in styles_data:
                        self.writing_styles = styles_data["writing_styles"]
            except Exception as e:
                print(f"載入寫作風格時出錯: {str(e)}")
        
        print(f"成功載入品牌 '{brand_id}'")
        return True
    
    def get_brand_info(self) -> Dict[str, Any]:
        """獲取品牌基本信息
        
        Returns:
            Dict: 品牌信息字典
        """
        if not self.brand_config:
            return {"id": self.brand_id} if self.brand_id else {}
        
        return {
            "id": self.brand_id,
            "name": self.brand_config.get("name", self.brand_id),
            "values": self.brand_config.get("values", "").strip().split("\n"),
            "topics": self.brand_config.get("topics", "").strip().split("\n"),
            "tone": self.brand_config.get("tone", "").strip().split("\n"),
            "frameworks": self.brand_config.get("writing_frameworks", [])
        }
    
    def get_writing_frameworks(self) -> List[str]:
        """獲取品牌支持的寫作框架
        
        Returns:
            List[str]: 寫作框架ID列表
        """
        if not self.brand_config:
            return []
        
        return self.brand_config.get("writing_frameworks", [])
    
    def get_categories(self) -> List[str]:
        """獲取品牌內容分類
        
        Returns:
            List[str]: 內容分類列表
        """
        if not self.categories:
            return []
        
        return list(self.categories.keys())
    
    def get_subcategories(self, category: str) -> List[str]:
        """獲取特定分類下的子分類
        
        Args:
            category: 主分類名稱
            
        Returns:
            List[str]: 子分類列表
        """
        if not self.categories or category not in self.categories:
            return []
        
        subcategories = self.categories[category].get("子分類", [])
        if isinstance(subcategories, list):
            return subcategories
        return []
    
    def get_writing_style(self, style_id: str) -> Optional[Dict]:
        """獲取特定寫作風格的詳細信息
        
        Args:
            style_id: 寫作風格ID
            
        Returns:
            Dict 或 None: 寫作風格信息或None
        """
        if not self.writing_styles:
            return None
        
        for style in self.writing_styles:
            if style.get("id") == style_id:
                return style
        
        return None
    
    def get_reference_accounts(self) -> List[Dict[str, str]]:
        """獲取參考帳號清單
        
        Returns:
            List[Dict[str, str]]: 參考帳號清單，包含帳號名稱、關注理由和分類
        """
        if not self.brand_id:
            return []
        
        # 確定品牌目錄
        brand_dir = os.path.dirname(os.path.abspath(__file__))
        accounts_path = os.path.join(brand_dir, self.brand_id, "accounts.txt")
        
        if not os.path.exists(accounts_path):
            return []
        
        try:
            accounts = []
            with open(accounts_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    # 跳過空行和註解
                    if not line or line.startswith('#'):
                        continue
                    
                    parts = [part.strip() for part in line.split(',')]
                    if len(parts) >= 3:
                        accounts.append({
                            "username": parts[0],
                            "reason": parts[1],
                            "category": parts[2]
                        })
                    elif len(parts) == 2:
                        accounts.append({
                            "username": parts[0],
                            "reason": parts[1],
                            "category": ""
                        })
                    elif len(parts) == 1:
                        accounts.append({
                            "username": parts[0],
                            "reason": "",
                            "category": ""
                        })
            
            return accounts
        except Exception as e:
            print(f"讀取參考帳號清單時出錯: {str(e)}")
            return []

def create_brand():
    """創建新品牌的交互式函數"""
    print("\n== 創建新品牌 ==\n")
    
    # 收集基本信息
    brand_id = input("請輸入品牌ID (無空格，使用英文字母和下劃線): ").strip()
    if not brand_id or " " in brand_id:
        print("品牌ID不能為空或包含空格")
        return
    
    brand_name = input(f"請輸入品牌名稱 (默認: {brand_id}): ").strip()
    if not brand_name:
        brand_name = brand_id.replace("_", " ").title()
    
    # 建立品牌目錄
    brands_dir = os.path.dirname(os.path.abspath(__file__))
    brand_path = os.path.join(brands_dir, brand_id)
    
    if os.path.exists(brand_path):
        overwrite = input(f"'{brand_path}' 已存在，是否覆蓋? (y/n): ").strip().lower()
        if overwrite != 'y':
            print("已取消品牌創建")
            return
    
    try:
        # 創建必要的目錄
        dirs_to_create = [
            brand_path,
            os.path.join(brand_path, "templates"),
            os.path.join(brand_path, "examples")
        ]
        
        for dir_path in dirs_to_create:
            os.makedirs(dir_path, exist_ok=True)
        
        # 收集品牌價值觀
        print("\n請輸入品牌價值觀 (每行一項，空行結束):")
        values = _collect_multiline_input()
        
        # 收集品牌主題
        print("\n請輸入品牌主題 (每行一項，空行結束):")
        topics = _collect_multiline_input()
        
        # 收集品牌語調
        print("\n請輸入品牌語調 (每行一項，空行結束):")
        tone = _collect_multiline_input()
        
        # 創建brand_config.yaml (新格式)
        brand_config = {
            "id": brand_id,
            "name": brand_name,
            "values": "\n".join(values),
            "topics": "\n".join(topics),
            "tone": "\n".join(tone),
            "writing_frameworks": [
                "poetic_list",
                "metaphor_mirror",
                "insight_drop"
            ],
            "examples_path": "examples",
            "templates_path": "templates"
        }
        
        with open(os.path.join(brand_path, "brand_config.yaml"), 'w', encoding='utf-8') as f:
            yaml.dump(brand_config, f, default_flow_style=False, allow_unicode=True)
        
        # 創建persona.yaml
        persona = {
            "name": f"{brand_name}主理人",
            "tone": tone[0] if tone else "友好而專業",
            "values": values[:3] if len(values) >= 3 else values,
            "signature_phrases": [],
            "avoid": [
                "過度使用感嘆號",
                "說教式語氣",
                "商業化腔調"
            ],
            "voice": [
                "像對知心朋友說話",
                "提供洞察但不強加觀點"
            ]
        }
        
        with open(os.path.join(brand_path, "persona.yaml"), 'w', encoding='utf-8') as f:
            yaml.dump(persona, f, default_flow_style=False, allow_unicode=True)
        
        # 創建categories.yaml
        categories = {
            "內在覺察": {
                "子分類": ["自我療癒", "情緒", "身體訊號"],
                "default_structure": "共感情境→拆解→轉念"
            },
            "關係反思": {
                "子分類": ["投射", "分離", "好的關係", "衝突修復", "邊界設定"]
            },
            "生活方式": {
                "子分類": ["慢生活", "自選人生"],
                "default_structure": "故事引入→轉折→領悟"
            }
        }
        
        with open(os.path.join(brand_path, "categories.yaml"), 'w', encoding='utf-8') as f:
            yaml.dump(categories, f, default_flow_style=False, allow_unicode=True)
        
        # 創建writing_styles.yaml
        writing_styles = {
            "writing_styles": [
                {
                    "id": "poetic_list",
                    "name": "詩意列表式",
                    "description": "將抽象概念濃縮為詩意分行列表，適合情緒、哲思、生活主張",
                    "suitable_topics": ["內在覺察", "生活方式"],
                    "structure": [
                        "🎯 開場金句或主題句",
                        "✍️ 詩性列點（3～7點）",
                        "💥 Punchline 收尾"
                    ],
                    "template_dir": "templates/poetic_list"
                },
                {
                    "id": "metaphor_mirror",
                    "name": "自然比喻鏡像型",
                    "description": "用自然界現象對照人性或內在狀態，收尾帶洞察",
                    "suitable_topics": ["內在覺察", "關係反思"],
                    "structure": [
                        "🔍 描述一則自然現象",
                        "🌿 對應一種情緒/生命狀態",
                        "💥 洞察轉化的 punchline"
                    ],
                    "template_dir": "templates/metaphor_mirror"
                },
                {
                    "id": "insight_drop",
                    "name": "冷知識＋內在洞察型",
                    "description": "結合一則科學或心理冷知識與療癒洞察",
                    "suitable_topics": ["內在覺察", "關係反思"],
                    "structure": [
                        "💡 冷知識開場",
                        "🧠 對應情緒或人性觀察",
                        "💥 punchline 做出意義轉化"
                    ],
                    "template_dir": "templates/insight_drop"
                }
            ]
        }
        
        with open(os.path.join(brand_path, "writing_styles.yaml"), 'w', encoding='utf-8') as f:
            yaml.dump(writing_styles, f, default_flow_style=False, allow_unicode=True)
        
        # 創建topics_pool.csv
        with open(os.path.join(brand_path, "topics_pool.csv"), 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["主分類", "子分類", "主題", "關鍵詞", "季節適用性"])
            writer.writerow(["內在覺察", "情緒", "接納情緒的力量", "情緒接納;負面情緒;情緒療癒", "全年"])
            writer.writerow(["關係反思", "邊界設定", "在愛中保持自我", "關係邊界;自我保護;關係健康", "全年"])
            writer.writerow(["生活方式", "慢生活", "慢下來的勇氣", "慢生活;正念;生活步調", "全年"])
        
        # 創建参考帳號清單
        with open(os.path.join(brand_path, "accounts.txt"), 'w', encoding='utf-8') as f:
            f.write(f"# {brand_name} - 參考帳號清單\n")
            f.write("# 格式: 帳號名稱, 關注理由, 分類標籤\n\n")
            f.write("# 示例\n")
            f.write(f"{brand_id}_official, 官方帳號, 官方\n")
            f.write("example_account, 關注原因, 分類\n")
        
        # 創建README.md
        readme_content = f"""# {brand_name}內容生成系統

這是一個專為{brand_name}品牌設計的內容生成系統，旨在協助產生具有品牌一致性的高質量文案。

## 品牌核心價值

{chr(10).join(['- ' + value.strip() for value in values if value.strip()])}

## 寫作框架

1. **詩意列表式**：將抽象概念濃縮為詩意分行列表，適合情緒、哲思、生活主張
2. **自然比喻鏡像型**：用自然界現象對照人性或內在狀態，收尾帶洞察
3. **冷知識＋內在洞察型**：結合一則科學或心理冷知識與療癒洞察

## 目錄結構

```
{brand_id}/
├── brand_config.yaml      # 品牌配置檔案
├── persona.yaml           # 品牌人格定義
├── categories.yaml        # 內容分類系統
├── writing_styles.yaml    # 寫作框架定義
├── topics_pool.csv        # 主題庫
├── accounts.txt           # 參考帳號清單
├── templates/             # 寫作框架模板 
└── examples/              # 範例庫
```

## 使用方法

使用品牌管理模組載入並使用此品牌：

```python
from brands.brand_manager import BrandManager
brand = BrandManager("{brand_id}")
```
"""
        
        with open(os.path.join(brand_path, "README.md"), 'w', encoding='utf-8') as f:
            f.write(readme_content)
        
        # 複製框架模板
        templates_dir = os.path.join(brands_dir, "templates")
        if os.path.exists(templates_dir):
            for framework in ["poetic_list", "metaphor_mirror", "insight_drop"]:
                src_dir = os.path.join(templates_dir, framework)
                dst_dir = os.path.join(brand_path, "templates", framework)
                
                if os.path.exists(src_dir):
                    os.makedirs(dst_dir, exist_ok=True)
                    for item in os.listdir(src_dir):
                        src_item = os.path.join(src_dir, item)
                        dst_item = os.path.join(dst_dir, item)
                        if os.path.isfile(src_item):
                            shutil.copy2(src_item, dst_item)
        
        print(f"\n成功創建品牌 '{brand_name}' (ID: {brand_id})！\n")
        print(f"品牌資料夾位於: {os.path.abspath(brand_path)}")
        
        # 記錄品牌到資料庫
        try:
            from database.models import ThreadsDatabase
            db = ThreadsDatabase()
            db.add_brand(brand_id, brand_name)
            print(f"已將品牌 '{brand_name}' 記錄到資料庫")
        except Exception as e:
            print(f"記錄品牌到資料庫時出錯: {str(e)}")
        
        return True
    
    except Exception as e:
        print(f"創建品牌時發生錯誤: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def get_brand_manager(brand_id: Optional[str] = None, config_manager: Optional[ConfigManager] = None) -> BrandManager:
    """獲取品牌管理器
    
    Args:
        brand_id: 品牌ID，如果為None則使用默認品牌
        config_manager: 配置管理器實例
        
    Returns:
        BrandManager: 品牌管理器實例
    """
    # 如果未提供品牌ID，使用默認品牌
    if not brand_id and config_manager:
        brand_id = config_manager.get_default_brand()
    elif not brand_id:
        config = ConfigManager()
        brand_id = config.get_default_brand()
    
    return BrandManager(brand_id, config_manager)

def _collect_multiline_input() -> List[str]:
    """收集多行輸入，空行結束
    
    Returns:
        List[str]: 輸入行列表
    """
    lines = []
    while True:
        line = input().strip()
        if not line:
            break
        lines.append(line)
    return lines

if __name__ == "__main__":
    create_brand()
