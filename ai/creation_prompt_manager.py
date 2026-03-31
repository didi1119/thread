#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 二創模式提示詞管理器
專門處理二創模式的AI提示詞生成和管理
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("creation_prompt_manager")

class CreationPromptManager:
    """二創模式提示詞管理器"""
    
    def __init__(self):
        """初始化管理器"""
        self.styles_file = os.path.join('ai', 'creation_styles.json')
        self.styles_config = self._load_styles_config()
        
        # 延遲導入AI客戶端管理器，避免循環導入
        self.ai_client = None
        
    def _load_styles_config(self) -> Dict:
        """載入生成風格配置"""
        try:
            if os.path.exists(self.styles_file):
                with open(self.styles_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                logger.warning(f"配置文件不存在：{self.styles_file}")
                return self._get_default_config()
        except Exception as e:
            logger.error(f"載入配置文件失敗：{e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """返回預設配置"""
        return {
            "styles": {
                "破題式": {
                    "name": "破題式",
                    "description": "開場即破題，直接拋出觀點",
                    "system_prompt": "你是一個善於破題的內容創作者，擅長在開頭就拋出強烈觀點或引人深思的問題來吸引讀者。",
                    "user_prompt_template": "請將以下內容重新包裝成具有強烈開場吸引力的貼文，使用破題式開頭，直接拋出觀點或問題：\n原始內容：{original_content}",
                    "temperature": 0.8,
                    "max_tokens": 500
                }
            },
            "tones": {
                "專業": {
                    "name": "專業",
                    "description": "使用專業、正式的語調",
                    "tone_modifier": "請使用專業、正式的語調。"
                }
            },
            "length_controls": {
                "段落": {
                    "name": "段落",
                    "description": "150字左右的段落形式",
                    "length_modifier": "控制在150字左右。",
                    "max_tokens": 300
                }
            }
        }
    
    @property
    def client(self):
        """懶加載AI客戶端管理器"""
        if self.ai_client is None:
            try:
                from ai.ai_client_manager import ai_manager
                self.ai_client = ai_manager
                logger.info("AI客戶端管理器初始化成功")
            except ImportError as e:
                logger.error(f"無法導入AI客戶端管理器：{e}")
                self.ai_client = None
            except Exception as e:
                logger.error(f"AI客戶端管理器初始化失敗：{e}")
                self.ai_client = None
        return self.ai_client
    
    def get_available_styles(self) -> List[str]:
        """獲取可用的生成風格列表"""
        return list(self.styles_config.get("styles", {}).keys())
    
    def get_available_tones(self) -> List[str]:
        """獲取可用的語氣風格列表"""
        return list(self.styles_config.get("tones", {}).keys())
    
    def get_available_lengths(self) -> List[str]:
        """獲取可用的內容長度列表"""
        return list(self.styles_config.get("length_controls", {}).keys())
    
    def get_style_description(self, style_name: str) -> str:
        """獲取風格描述"""
        styles = self.styles_config.get("styles", {})
        return styles.get(style_name, {}).get("description", "")
    
    def get_tone_description(self, tone_name: str) -> str:
        """獲取語氣描述"""
        tones = self.styles_config.get("tones", {})
        return tones.get(tone_name, {}).get("description", "")
    
    def get_length_description(self, length_name: str) -> str:
        """獲取長度描述"""
        lengths = self.styles_config.get("length_controls", {})
        return lengths.get(length_name, {}).get("description", "")
    
    def generate_content_prompt(self, 
                              original_content: str,
                              style: str,
                              tone: str,
                              length: str,
                              use_brand_tone: bool = False,
                              brand_info: Optional[str] = None,
                              additional_requirements: str = "",
                              generation_count: int = 1) -> List[Dict[str, str]]:
        """
        生成內容創作的提示詞
        
        Args:
            original_content: 原始內容
            style: 生成風格
            tone: 語氣風格
            length: 內容長度
            use_brand_tone: 是否使用品牌調性
            brand_info: 品牌資訊
            additional_requirements: 額外要求
            generation_count: 生成數量
            
        Returns:
            生成的messages列表
        """
        try:
            # 特殊處理拆解重構風格和十式重構包
            if style in ["拆解重構", "十式重構包"]:
                return self._generate_special_style_prompt(
                    original_content, style, tone, length, use_brand_tone, 
                    brand_info, additional_requirements, generation_count
                )
            
            # 原有邏輯保持不變
            # 獲取風格配置
            style_config = self.styles_config.get("styles", {}).get(style, {})
            tone_config = self.styles_config.get("tones", {}).get(tone, {})
            length_config = self.styles_config.get("length_controls", {}).get(length, {})
            
            # 構建系統提示詞
            system_prompt = style_config.get("system_prompt", "你是一個專業的內容創作者。")
            
            # 構建用戶提示詞
            user_prompt_template = style_config.get("user_prompt_template", 
                "請改寫以下內容：\n\n{original_content}")
            
            # 添加語氣修飾
            tone_modifier = tone_config.get("tone_modifier", "")
            
            # 添加長度控制
            length_modifier = length_config.get("length_modifier", "")
            
            # 組合完整的用戶提示詞
            prompt_parts = []
            
            # 基礎改寫要求（不包含額外要求模板變量，避免重複）
            base_prompt = user_prompt_template.format(original_content=original_content)
            prompt_parts.append(base_prompt)
            
            # 生成要求（修正邏輯）
            if generation_count > 1:
                prompt_parts.append(f"\n生成要求：請一次性生成 {generation_count} 個不同的改寫版本，每個版本都要有獨特的風格和表達方式。")
                prompt_parts.append(f"\n格式要求：請在每篇文章之間使用「---分隔線---」進行分隔，格式如下：")
                prompt_parts.append(f"\n第一篇內容")
                prompt_parts.append(f"\n---分隔線---")
                prompt_parts.append(f"\n第二篇內容")
                prompt_parts.append(f"\n---分隔線---")
                prompt_parts.append(f"\n第三篇內容")
                prompt_parts.append(f"\n（以此類推，共{generation_count}篇）")
            else:
                prompt_parts.append(f"\n生成要求：請提供一個高質量的改寫版本。")
            
            # 語氣要求
            if tone_modifier:
                prompt_parts.append(f"\n語氣要求：{tone_modifier}")
            
            # 長度要求
            if length_modifier:
                prompt_parts.append(f"\n長度要求：{length_modifier}")
            
            # 品牌調性要求（修正整合邏輯）
            if use_brand_tone and brand_info and brand_info.strip():
                # 檢查是否是實際的品牌資料還是預設文字
                if "請參考品牌調性特色" not in brand_info:
                    prompt_parts.append(f"\n品牌調性參考：{brand_info}")
                else:
                    prompt_parts.append(f"\n品牌調性要求：請參考相關品牌的調性特色進行改寫。")
            
            # 額外要求（只添加一次，且只在有實際內容時添加）
            if additional_requirements and additional_requirements.strip():
                prompt_parts.append(f"\n額外要求：{additional_requirements}")
            
            # 組合最終提示詞
            final_user_prompt = "".join(prompt_parts)
            
            # 返回messages格式
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": final_user_prompt}
            ]
            
            logger.info(f"為風格'{style}'生成了提示詞")
            return messages
            
        except Exception as e:
            logger.error(f"生成提示詞時出錯：{e}")
            # 返回預設的提示詞
            return [
                {"role": "system", "content": "你是一個專業的內容創作者。"},
                {"role": "user", "content": f"請改寫以下內容：\n\n{original_content}"}
            ]
    
    def _generate_special_style_prompt(self,
                                     original_content: str,
                                     style: str,
                                     tone: str,
                                     length: str,
                                     use_brand_tone: bool,
                                     brand_info: Optional[str],
                                     additional_requirements: str,
                                     generation_count: int) -> List[Dict[str, str]]:
        """生成特殊風格（拆解重構、十式重構包）的專用提示詞"""
        
        # 獲取風格配置
        style_config = self.styles_config.get("styles", {}).get(style, {})
        
        # 系統提示詞
        system_prompt = style_config.get("system_prompt", "你是一個專業的內容創作者。")
        
        # 用戶提示詞模板
        user_prompt_template = style_config.get("user_prompt_template", 
            "請改寫以下內容：\n\n{original_content}")
        
        prompt_parts = []
        
        # 基礎提示詞（使用模板）
        base_prompt = user_prompt_template.format(original_content=original_content)
        prompt_parts.append(base_prompt)
        
        # 生成數量要求
        if style == "十式重構包":
            # 十式重構包固定生成10篇（十種風格）
            prompt_parts.append(f"\n生成要求：請嚴格按照上述十種風格各生成一篇，總共10篇內容。")
            prompt_parts.append("格式要求：請在每篇文章之間使用「---分隔線---」進行分隔，並在每篇開頭標註風格編號（如：1. 個人故事投射式）。")
        elif style == "拆解重構":
            # 拆解重構按用戶指定數量生成
            if generation_count > 1:
                prompt_parts.append(f"\n生成要求：請一次性生成 {generation_count} 篇不同主題的文章，每篇都依據上述要求重構。")
                prompt_parts.append("格式要求：請在每篇文章之間使用「---分隔線---」進行分隔。")
            else:
                prompt_parts.append("\n生成要求：請提供一篇高質量的重構文章。")
        
        # 語氣要求 - 只在不是"不限"時添加
        if tone != "不限":
            tone_config = self.styles_config.get("tones", {}).get(tone, {})
            tone_modifier = tone_config.get("tone_modifier", "")
            if tone_modifier:
                prompt_parts.append(f"\n語氣調整：{tone_modifier}")
        
        # 長度要求 - 只在不是"不限"時添加
        if length != "不限":
            length_config = self.styles_config.get("length_controls", {}).get(length, {})
            length_modifier = length_config.get("length_modifier", "")
            if length_modifier:
                prompt_parts.append(f"\n長度控制：{length_modifier}")
        
        # 品牌調性要求
        if use_brand_tone and brand_info and brand_info.strip():
            if "請參考品牌調性特色" not in brand_info:
                prompt_parts.append(f"\n品牌調性參考：{brand_info}")
            else:
                prompt_parts.append("\n品牌調性要求：請參考相關品牌的調性特色進行創作。")
        
        # 額外要求
        if additional_requirements and additional_requirements.strip():
            prompt_parts.append(f"\n額外要求：{additional_requirements}")
        
        # 組合最終提示詞
        final_user_prompt = "".join(prompt_parts)
        
        # 返回messages格式
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": final_user_prompt}
        ]
        
        logger.info(f"為{style}風格生成了提示詞，生成數量：{generation_count if style == '拆解重構' else '10（固定）'}")
        return messages
    
    def _generate_deconstruct_prompt(self,
                                   original_content: str,
                                   tone: str,
                                   length: str,
                                   use_brand_tone: bool,
                                   brand_info: Optional[str],
                                   additional_requirements: str,
                                   generation_count: int) -> List[Dict[str, str]]:
        """生成拆解重構風格的專用提示詞（保留作為備用方法）"""
        
        # 重定向到新的統一方法
        return self._generate_special_style_prompt(
            original_content, "拆解重構", tone, length, use_brand_tone,
            brand_info, additional_requirements, generation_count
        )
    
    def add_custom_style(self, name: str, description: str, system_prompt: str, 
                        user_prompt_template: str, temperature: float = 0.7, 
                        max_tokens: int = 500) -> bool:
        """
        添加自定義風格
        
        Args:
            name: 風格名稱
            description: 風格描述
            system_prompt: 系統提示詞
            user_prompt_template: 用戶提示詞模板
            temperature: 溫度參數
            max_tokens: 最大token數
            
        Returns:
            是否添加成功
        """
        try:
            if "styles" not in self.styles_config:
                self.styles_config["styles"] = {}
            
            self.styles_config["styles"][name] = {
                "name": name,
                "description": description,
                "system_prompt": system_prompt,
                "user_prompt_template": user_prompt_template,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            
            # 保存到文件
            return self._save_styles_config()
            
        except Exception as e:
            logger.error(f"添加自定義風格失敗：{e}")
            return False
    
    def remove_style(self, name: str) -> bool:
        """移除風格"""
        try:
            if name in self.styles_config.get("styles", {}):
                del self.styles_config["styles"][name]
                return self._save_styles_config()
            return False
        except Exception as e:
            logger.error(f"移除風格失敗：{e}")
            return False
    
    def _save_styles_config(self) -> bool:
        """保存配置到文件"""
        try:
            # 確保目錄存在
            os.makedirs(os.path.dirname(self.styles_file), exist_ok=True)
            
            with open(self.styles_file, 'w', encoding='utf-8') as f:
                json.dump(self.styles_config, f, ensure_ascii=False, indent=2)
            
            logger.info("配置文件保存成功")
            return True
            
        except Exception as e:
            logger.error(f"保存配置文件失敗：{e}")
            return False
    
    def reload_config(self):
        """重新載入配置"""
        self.styles_config = self._load_styles_config()
        logger.info("配置文件重新載入完成")


# 全局實例
_creation_prompt_manager = None

def get_creation_prompt_manager() -> CreationPromptManager:
    """獲取全局提示詞管理器實例"""
    global _creation_prompt_manager
    if _creation_prompt_manager is None:
        _creation_prompt_manager = CreationPromptManager()
    return _creation_prompt_manager 