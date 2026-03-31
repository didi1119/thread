#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 品牌風格生成器
根據品牌調性和主題生成原創內容
"""

import os
import json
import yaml
import random
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from content.generator import ContentGenerator
from ai.openai_client import OpenAIClient
from core.config import ConfigManager

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("brand_style_generator")

class BrandStyleGenerator(ContentGenerator):
    """品牌風格內容生成器，根據品牌調性生成原創內容"""
    
    def __init__(self, brand_id: str):
        """初始化品牌風格生成器
        
        Args:
            brand_id: 品牌ID
        """
        super().__init__(brand_id)
        self.openai_client = OpenAIClient()
        self.config_manager = ConfigManager()
        
        # 品牌資訊路徑
        self.examples_path = self.brand_path / "examples"
        self.categories_path = self.brand_path / "categories.yaml"
        self.topics_pool_path = self.brand_path / "topics_pool.txt"
        
        # 預載一些設定和資料
        self._load_examples()
        self._load_categories()
        self._load_topics_pool()
    
    def _load_examples(self):
        """載入品牌內容範例"""
        self.examples = []
        
        if not self.examples_path.exists():
            logger.warning(f"找不到範例資料夾: {self.examples_path}")
            return
            
        # 遍歷範例資料夾中的所有檔案
        example_files = list(self.examples_path.glob("*.txt")) + list(self.examples_path.glob("*.md"))
        
        for example_file in example_files:
            try:
                with open(example_file, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    
                    if content:
                        self.examples.append({
                            "filename": example_file.name,
                            "content": content
                        })
                        logger.info(f"已載入範例: {example_file.name}")
            except Exception as e:
                logger.error(f"載入範例 {example_file} 時出錯: {str(e)}")
        
        logger.info(f"共載入 {len(self.examples)} 個內容範例")
    
    def _load_categories(self):
        """載入主題類別"""
        self.categories = {}
        self.theme_types = []
        
        if not self.categories_path.exists():
            logger.warning(f"找不到類別文件: {self.categories_path}")
            # 使用默認主題類型
            self.theme_types = ["自我對話型", "自然隱喻型", "哲思提問型"]
            return
            
        try:
            with open(self.categories_path, "r", encoding="utf-8") as f:
                self.categories = yaml.safe_load(f) or {}
            
            # 使用類別名稱作為主題類型
            self.theme_types = list(self.categories.keys())
            logger.info(f"已載入 {len(self.theme_types)} 個主題類型")
        except Exception as e:
            logger.error(f"載入類別時出錯: {str(e)}")
            # 使用默認主題類型
            self.theme_types = ["自我對話型", "自然隱喻型", "哲思提問型"]
    
    def _load_topics_pool(self):
        """載入主題池"""
        self.topics_pool = []
        
        if not self.topics_pool_path.exists():
            logger.warning(f"找不到主題池文件: {self.topics_pool_path}")
            return
            
        try:
            with open(self.topics_pool_path, "r", encoding="utf-8") as f:
                self.topics_pool = [line.strip() for line in f if line.strip()]
            
            logger.info(f"已載入 {len(self.topics_pool)} 個主題")
        except Exception as e:
            logger.error(f"載入主題池時出錯: {str(e)}")
    
    def get_available_theme_types(self) -> List[str]:
        """獲取可用的主題類型
        
        Returns:
            List[str]: 主題類型列表
        """
        if self.theme_types:
            return self.theme_types
        else:
            # 返回默認主題類型
            return ["自我對話型", "自然隱喻型", "哲思提問型"]
    
    def get_random_topic(self) -> str:
        """獲取隨機主題
        
        Returns:
            str: 隨機主題
        """
        # 優先從主題池中選擇
        if self.topics_pool:
            return random.choice(self.topics_pool)
        
        # 如果沒有主題池，從類別中選擇
        if self.categories:
            # 隨機選擇一個類別
            category_name = random.choice(list(self.categories.keys()))
            category_data = self.categories[category_name]
            
            # 從該類別的子分類中選擇
            if isinstance(category_data, dict) and "子分類" in category_data:
                subcategories = category_data["子分類"]
                if subcategories:
                    return random.choice(subcategories)
        
        # 如果都沒有，返回默認主題
        return "人生意義與存在感"
    
    def _get_theme_config(self, theme_type: str) -> Dict[str, Any]:
        """獲取指定主題類型的配置
        
        Args:
            theme_type: 主題類型
            
        Returns:
            Dict[str, Any]: 主題配置
        """
        # 檢查該主題類型是否在類別中
        if self.categories and theme_type in self.categories:
            category_data = self.categories[theme_type]
            
            # 構建主題配置
            config = {
                "description": f"{theme_type} 類別的主題",
                "structure": ["開頭", "展開", "轉折", "結尾"]
            }
            
            # 如果類別數據中有子分類，可以用於結構參考
            if isinstance(category_data, dict) and "子分類" in category_data:
                # 簡單使用子分類作為主題相關關鍵詞
                keywords = category_data["子分類"]
                if keywords:
                    config["keywords"] = keywords
            
            return config
        
        # 預設主題配置
        default_configs = {
            "自我對話型": {
                "description": "以自我對話的方式探討內心感受和思考",
                "structure": {
                    "開場": "以一個細微的觀察或感受開始",
                    "展開": "深入探索這個感受的層次",
                    "轉折": "加入一個自然的思考轉折",
                    "結尾": "留下一個開放的思考空間"
                }
            },
            "自然隱喻型": {
                "description": "用自然現象作為隱喻，映射人生經驗",
                "structure": {
                    "開場": "描述一個自然現象或場景",
                    "連結": "將自然現象與人的情感連結",
                    "深化": "探索這個連結的深層意義",
                    "結尾": "回到自然，但帶著新的理解"
                }
            },
            "哲思提問型": {
                "description": "以哲學提問引發深度思考",
                "structure": {
                    "開場": "提出一個看似簡單但深刻的問題",
                    "反思": "加入個人或讀者的經驗",
                    "探索": "從不同角度思考這個問題",
                    "結尾": "留下更多思考的空間"
                }
            }
        }
        
        # 返回預設配置或通用配置
        return default_configs.get(theme_type, {
            "description": f"{theme_type} 主題",
            "structure": ["開頭段落", "中間段落", "結尾段落"],
            "prompt_template": "請根據品牌風格創作一篇{theme_type}主題的內容"
        })
    
    def generate_theme(self, 
                       topic: str, 
                       sub_topic: Optional[str] = None,
                       theme_type: Optional[str] = None,
                       additional_instructions: Optional[str] = None,
                       count: int = 1) -> Dict[str, Any]:
        """生成主題內容
        
        Args:
            topic: 主題
            sub_topic: 子主題（可選）
            theme_type: 主題類型（可選，如果未指定則自動選擇）
            additional_instructions: 額外指示（可選）
            count: 生成內容數量
            
        Returns:
            Dict[str, Any]: 生成結果，包含提示詞和生成的內容
        """
        # 如果未指定主題類型，使用預設值或隨機選擇
        available_types = self.get_available_theme_types()
        if not theme_type or theme_type not in available_types:
            # 使用第一個可用的主題類型
            theme_type = available_types[0] if available_types else "自我對話型"
            logger.info(f"未指定有效的主題類型，使用: {theme_type}")
        
        # 獲取主題類型的配置
        theme_config = self._get_theme_config(theme_type)
        
        # 組合主題和子主題
        full_topic = topic
        if sub_topic:
            full_topic = f"{topic} - {sub_topic}"
        
        # 生成提示詞
        prompt = self.generate_prompt(
            full_topic, 
            theme_type,
            theme_config,
            additional_instructions,
            count
        )
        
        # 使用OpenAI API生成內容
        try:
            response = self.openai_client.chat_completion(
                messages=prompt,
                is_content_generation=True,
                temperature=0.7
            )
            
            content = response["content"]
            
            # 返回結果
            return {
                "success": True,
                "content": content,
                "prompt": prompt,
                "theme_type": theme_type,
                "topic": full_topic,
                "raw_response": response
            }
            
        except Exception as e:
            logger.error(f"生成內容時出錯: {str(e)}")
            return {
                "success": False,
                "content": f"生成內容時發生錯誤: {str(e)}",
                "prompt": prompt,
                "theme_type": theme_type,
                "topic": full_topic,
                "error": str(e)
            }
    
    def generate_prompt(self, 
                        topic: str, 
                        theme_type: str,
                        theme_config: Dict[str, Any],
                        additional_instructions: Optional[str] = None,
                        count: int = 1) -> List[Dict[str, str]]:
        """生成提示詞
        
        Args:
            topic: 主題
            theme_type: 主題類型
            theme_config: 主題配置
            additional_instructions: 額外指示（可選）
            count: 生成內容數量
            
        Returns:
            List[Dict[str, str]]: 生成的提示詞消息列表
        """
        # 構建系統提示詞
        system_prompt = self._build_system_prompt(theme_type, theme_config)
        
        # 構建用戶提示詞
        user_prompt = self._build_user_prompt(topic, theme_type, theme_config, additional_instructions, count)
        
        # 返回消息列表
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    
    def _build_system_prompt(self, theme_type: str, theme_config: Dict[str, Any]) -> str:
        """構建系統提示詞
        
        Args:
            theme_type: 主題類型
            theme_config: 主題配置
            
        Returns:
            str: 系統提示詞
        """
        # 基本系統提示詞
        system_prompt = f"""你是一個專業的 Thread 平台內容創作者，為「{self.brand_config.get('name', '')}」品牌創作原創且有吸引力的內容。

===品牌資訊===
品牌名稱：{self.brand_config.get('name', '')}
品牌描述：{self.brand_config.get('description', '')}
"""
        
        # 添加核心驅動力
        core_drives = self.brand_config.get('core_drives', [])
        if core_drives:
            if isinstance(core_drives, list):
                core_drives_text = "\n".join([f"- {drive}" for drive in core_drives])
            else:
                core_drives_text = str(core_drives)
            system_prompt += f"\n核心驅動力：\n{core_drives_text}\n"
        
        # 添加語言精髓
        if "language_essence" in self.brand_config:
            language_essence = self.brand_config["language_essence"]
            
            # 添加意圖 (intention)
            if "intention" in language_essence:
                intention = language_essence["intention"]
                if isinstance(intention, list):
                    intention_text = "\n".join([f"- {item}" for item in intention])
                else:
                    intention_text = str(intention)
                system_prompt += f"\n寫作意圖：\n{intention_text}\n"
        
        # 添加情感功能
        emotion_function = self.brand_config.get('emotion_function', {})
        if emotion_function:
            if isinstance(emotion_function, dict):
                # 如果是字典形式（舊格式），只提取值，移除 layer 前綴
                emotion_text = "\n".join([f"- {value}" for key, value in emotion_function.items()])
            elif isinstance(emotion_function, list):
                emotion_text = "\n".join([f"- {item}" for item in emotion_function])
            else:
                emotion_text = str(emotion_function)
            system_prompt += f"\n情感功能：\n{emotion_text}\n"
        
        # 添加目標受眾
        target_audience = self.brand_config.get('when_this_language_is_needed', [])
        if target_audience:
            if isinstance(target_audience, list):
                audience_text = "\n".join([f"- {audience}" for audience in target_audience])
            else:
                audience_text = str(target_audience)
            system_prompt += f"\n目標受眾：\n{audience_text}\n"
        
        # 添加寫作風格
        writing_styles = []
        if self.writing_styles:
            # 檢查writing_styles是字典還是列表
            if isinstance(self.writing_styles, dict):
                for style_id, style_info in self.writing_styles.items():
                    if isinstance(style_info, dict):
                        style_name = style_info.get("name", style_id)
                        style_desc = style_info.get("description", "")
                        writing_styles.append(f"{style_name}：{style_desc}")
                    else:
                        # 如果style_info是字符串
                        writing_styles.append(f"{style_id}：{style_info}")
            elif isinstance(self.writing_styles, list):
                for style in self.writing_styles:
                    if isinstance(style, dict):
                        # 處理字典風格
                        if len(style.keys()) > 0:
                            style_id = list(style.keys())[0]
                            style_info = style[style_id]
                            if isinstance(style_info, dict):
                                style_name = style_info.get("name", style_id)
                                style_desc = style_info.get("description", "")
                                writing_styles.append(f"{style_name}：{style_desc}")
                            else:
                                # 如果style_info是字符串
                                writing_styles.append(f"{style_id}：{style_info}")
                    elif isinstance(style, str):
                        # 處理字符串風格
                        writing_styles.append(style)
        
        if writing_styles:
            system_prompt += "\n寫作風格：\n" + "\n".join([f"- {style}" for style in writing_styles]) + "\n"
        
        # 添加排除特徵
        if "flexibility" in self.brand_config and "redlines" in self.brand_config["flexibility"]:
            redlines = self.brand_config["flexibility"]["redlines"]
            if isinstance(redlines, list):
                redlines_text = "\n".join([f"- {line}" for line in redlines])
            else:
                redlines_text = str(redlines)
            system_prompt += f"\n避免特徵：\n{redlines_text}\n"
        
        # 添加主題類型說明
        system_prompt += f"\n===主題類型===\n{theme_type}：{theme_config.get('description', '')}\n"
        
        # 添加結構說明
        structure = theme_config.get('structure', [])
        if structure:
            if isinstance(structure, list):
                structure_text = "\n".join([f"- {part}" for part in structure])
            elif isinstance(structure, dict):
                structure_text = "\n".join([f"- {key}：{value}" for key, value in structure.items()])
            else:
                structure_text = str(structure)
            system_prompt += f"\n內容結構：\n{structure_text}\n"
        
        # 添加主題關鍵詞（如果有）
        keywords = theme_config.get('keywords', [])
        if keywords:
            if isinstance(keywords, list):
                keywords_text = ", ".join(keywords)
                system_prompt += f"\n主題相關關鍵詞：{keywords_text}\n"
        
        # 添加內容範例（如果有）
        if self.examples:
            # 最多使用3個範例避免提示詞過長
            max_examples = min(3, len(self.examples))
            examples_text = "\n\n".join([f"範例 {i+1}：\n{example['content']}" for i, example in enumerate(self.examples[:max_examples])])
            system_prompt += f"\n===內容範例===\n{examples_text}\n"
        
        # 添加通用指示
        system_prompt += """
===創作要求===
1. 內容應符合品牌調性和寫作風格
2. 內容應簡潔有力，適合Thread平台閱讀
3. 應包含思想深度和情感觸動
4. 避免使用過多的hashtag或標籤
5. 避免過度使用表情符號
6. 保持語言的自然流暢
7. 考慮如何激發讀者互動和回應
"""
        
        return system_prompt
    
    def _build_user_prompt(self, 
                         topic: str, 
                         theme_type: str, 
                         theme_config: Dict[str, Any],
                         additional_instructions: Optional[str] = None,
                         count: int = 1) -> str:
        """構建用戶提示詞
        
        Args:
            topic: 主題
            theme_type: 主題類型
            theme_config: 主題配置
            additional_instructions: 額外指示（可選）
            count: 生成內容數量
            
        Returns:
            str: 用戶提示詞
        """
        # 使用主題配置中的提示詞模板，如果沒有則使用默認模板
        prompt_template = theme_config.get(
            "prompt_template", 
            "請根據品牌風格創作一篇{theme_type}主題的內容"
        )
        
        # 替換模板中的變量
        user_prompt = prompt_template.format(
            theme_type=theme_type,
            topic=topic
        )
        
        # 添加主題
        user_prompt += f"\n\n主題：{topic}"
        
        # 添加生成數量
        if count > 1:
            user_prompt += f"\n\n請生成 {count} 篇不同的Thread內容，每篇之間用「---」分隔。"
        else:
            user_prompt += "\n\n請生成一篇Thread內容。"
        
        # 添加額外指示
        if additional_instructions:
            user_prompt += f"\n\n額外指示：{additional_instructions}"
        
        # 添加格式要求
        user_prompt += """

請注意以下格式要求：
1. 不需要添加標題
2. 內容應適合Thread平台的呈現方式
3. 不需要添加任何前綴（如"Thread:"）
4. 直接以正文內容開始
5. 保持語言的自然流暢，避免刻意的格式化"""
        
        return user_prompt
    
    def save_content(self, content: str, filename: Optional[str] = None) -> str:
        """保存生成的內容
        
        Args:
            content: 生成的內容
            filename: 文件名（可選），如果未指定則自動生成
            
        Returns:
            str: 保存的文件路徑
        """
        # 創建輸出目錄
        outputs_dir = self.brand_path / "outputs"
        if not outputs_dir.exists():
            os.makedirs(outputs_dir)
        
        # 如果未指定文件名，則自動生成
        if not filename:
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"thread_{timestamp}.txt"
        
        # 確保文件名以.txt結尾
        if not filename.endswith(".txt"):
            filename += ".txt"
        
        # 保存文件
        file_path = outputs_dir / filename
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"內容已保存到: {file_path}")
        return str(file_path) 