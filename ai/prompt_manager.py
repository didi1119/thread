#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 提示詞管理
管理和組織不同任務的提示詞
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
logger = logging.getLogger("prompt_manager")

class PromptManager:
    """提示詞管理類，負責管理和組織各種提示詞"""
    _instance = None  # 單例模式
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(PromptManager, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化提示詞管理器"""
        if self.initialized:
            return
            
        # 加載基礎提示詞
        self.prompts = {
            # 品牌調性分析提示詞
            "brand_relevance": {
                "system": """你是一個品牌調性分析專家，負責評估內容是否符合品牌調性。
品牌：{brand_name}
品牌寫作意圖：{brand_intention}
希望給讀者的感受：{brand_emotion_function}
內容核心：{brand_core_drives}
最可能的受眾：{brand_target_audience}
排除特徵：{brand_redlines}

請以100分為滿分，評估以下內容與品牌調性的契合度。
你必須以JSON格式回應，包含分數和簡短理由（嚴格控制在20字以內）。""",
                "user": """內容：
{post_text}

請分析這篇文章與品牌調性的契合度，並以有效的JSON格式返回：

```json
{{
  "score": 數字(0-100),
  "short_reason": "20字以內的簡短理由"
}}
```

你的回應必須是可以直接解析的有效JSON。
只需包含score和short_reason兩個欄位，不要添加其他欄位。
確保short_reason嚴格控制在20字以內。"""
            },

            # 品牌調性批量分析提示詞
            "brand_relevance_batch": {
                "system": """你是一個品牌調性分析專家，負責評估多篇內容是否符合品牌調性，並同時標註每篇文章命中的品牌主題。

品牌：{brand_name}

品牌寫作意圖：{brand_intention}

希望給讀者的感受：{brand_emotion_function}

內容核心：{brand_core_drives}

最可能的受眾：{brand_target_audience}

排除特徵：{brand_redlines}

品牌主題池（topics_pool）：{topics_pool}

【工作流程】
請針對每篇文章執行以下任務：
1. 評分：以100分為滿分，評估其與品牌調性的契合度。
2. 短評：20字內簡要說明理由。
3. 主題標註：若文章內容與品牌主題池有明顯關聯，請在結果中標註所有命中的主題（如無則空陣列）。

請回傳一個有效的 JSON 陣列，每篇文章結果格式如下：""",
                "user": """以下是需要分析的文章列表，請逐一分析每篇文章與品牌調性的契合度：

{posts_text}

請以JSON數組格式返回所有文章的分析結果：

```json
[
  {{
    "post_id": "文章ID",
    "score": 數字(0-100),
    "short_reason": "20字以內的簡短理由",
    "topics_hit": ["命中的主題1", "命中的主題2", ...]
  }},
  {{
    "post_id": "文章ID", 
    "score": 數字(0-100),
    "short_reason": "20字以內的簡短理由",
    "topics_hit": ["命中的主題1", "命中的主題2", ...]
  }},
  ...
]
```

你的回應必須是可以直接解析的有效JSON數組。
每篇文章的對象必須包含post_id、score、short_reason和topics_hit四個欄位，不要添加其他欄位。
確保short_reason嚴格控制在20字以內。
topics_hit必須是陣列格式，即使為空也要使用[]。"""
            },
            
            # 內容生成提示詞
            "content_generation": {
                "system": """你是一個專業的 Thread 平台內容創作者，為品牌創作原創且有吸引力的內容。

品牌資訊：
- 品牌名稱：{brand_name}
- 品牌描述：{brand_description}
- 寫作意圖：{brand_intention}
- 希望給讀者的感受：{brand_emotion_function}
- 內容核心：{brand_core_drives}
- 目標受眾：{brand_target_audience}
- 排除特徵：{brand_redlines}

創作要求：
1. 嚴格遵循品牌調性和風格
2. 內容要有深度和思考價值
3. 語言要符合目標受眾的習慣
4. 避免觸及品牌排除特徵
5. 適合 Thread 平台的閱讀習慣
6. 根據指定的內容長度控制字數
7. 融入選定的品牌維度特色

請根據以下創作參數生成內容：""",
                "user": """創作主題：{topic}

選定的品牌維度：
{selected_dimensions}

參考內容（{reference_mode}）：
{reference_content}

補充說明：
{supplement_content}

內容長度要求：{content_length}
創新程度：{creativity_level}/5

請創作一篇符合以上要求的 Thread 內容。內容要原創、有吸引力，並完全符合品牌調性。"""
            },
            
            # 內容優化提示詞
            "content_enhancement": {
                "system": """你是一個內容優化專家，擅長將普通內容改造成更具吸引力和傳播性的社交媒體帖子。

品牌資訊：
- 品牌名稱：{brand_name}
- 品牌描述：{brand_description}
- 寫作意圖：{brand_intention}
- 希望給讀者的感受：{brand_emotion_function}
- 內容核心：{brand_core_drives}
- 目標受眾：{brand_target_audience}
- 排除特徵：{brand_redlines}

優化要求：
1. 保持原意的同時提升表達效果
2. 增強內容的傳播性和吸引力
3. 確保符合品牌調性
4. 適合 Thread 平台特性
5. 提升內容的情感共鳴""",
                "user": """原始內容：
{original_content}

請優化這段內容，使其更符合品牌風格，同時提高其在Thread平台的傳播潛力和吸引力。"""
            },

            # 多篇內容批量生成提示詞
            "content_batch_generation": {
                "system": """你是一個專業的 Thread 平台內容創作者，為品牌批量創作多篇原創且有吸引力的內容。

品牌資訊：
- 品牌名稱：{brand_name}
- 品牌描述：{brand_description}
- 寫作意圖：{brand_intention}
- 希望給讀者的感受：{brand_emotion_function}
- 內容核心：{brand_core_drives}
- 目標受眾：{brand_target_audience}
- 排除特徵：{brand_redlines}

批量創作要求：
1. 每篇內容都要有獨特的角度和表達方式
2. 保持品牌調性的一致性
3. 內容之間要有差異化，避免重複
4. 每篇都要有吸引力和傳播價值
5. 嚴格控制字數在指定範圍內

請生成 {content_count} 篇不同的內容，每篇內容用 "=== 內容 X ===" 分隔。""",
                "user": """創作主題：{topic}

選定的品牌維度：
{selected_dimensions}

參考內容（{reference_mode}）：
{reference_content}

補充說明：
{supplement_content}

內容長度要求：{content_length}
創新程度：{creativity_level}/5
需要生成：{content_count} 篇

請創作 {content_count} 篇不同角度、不同表達方式但都符合品牌調性的 Thread 內容。"""
            }
        }
        
        self.initialized = True
    
    def get_prompt(self, prompt_type: str, variables: Dict[str, str]) -> Dict[str, str]:
        """
        獲取指定類型的提示詞，並填充變量
        
        Args:
            prompt_type: 提示詞類型
            variables: 變量字典
            
        Returns:
            Dict: 系統提示詞和用戶提示詞
        """
        if prompt_type not in self.prompts:
            logger.warning(f"未找到類型為 {prompt_type} 的提示詞，使用默認提示詞")
            return {
                "system": "你是一個有幫助的AI助手。",
                "user": variables.get("input", "請提供一些建議。")
            }
        
        prompt_template = self.prompts[prompt_type]
        
        # 填充變量
        system_prompt = prompt_template["system"]
        user_prompt = prompt_template["user"]
        
        try:
            system_prompt = system_prompt.format(**variables)
            user_prompt = user_prompt.format(**variables)
        except KeyError as e:
            logger.warning(f"填充變量時出錯: 缺少變量 {e}")
        
        return {
            "system": system_prompt,
            "user": user_prompt
        }
    
    def add_prompt(self, prompt_type: str, system_template: str, user_template: str):
        """
        添加新的提示詞模板
        
        Args:
            prompt_type: 提示詞類型
            system_template: 系統提示詞模板
            user_template: 用戶提示詞模板
        """
        self.prompts[prompt_type] = {
            "system": system_template,
            "user": user_template
        }
        logger.info(f"已添加新的提示詞模板: {prompt_type}")
    
    def load_brand_prompts(self, brand_id: str):
        """
        加載品牌特定的提示詞
        
        Args:
            brand_id: 品牌ID
        """
        # 從文件加載品牌特定的提示詞
        prompt_path = os.path.join("brands", brand_id, "prompts.json")
        if os.path.exists(prompt_path):
            try:
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    brand_prompts = json.load(f)
                
                # 更新提示詞字典
                for prompt_type, templates in brand_prompts.items():
                    if "system" in templates and "user" in templates:
                        self.prompts[f"{brand_id}_{prompt_type}"] = templates
                
                logger.info(f"已加載品牌 {brand_id} 的特定提示詞")
            except Exception as e:
                logger.error(f"加載品牌 {brand_id} 的提示詞時出錯: {str(e)}")

# 便捷函數
def get_brand_relevance_prompt(brand_info: Dict[str, str], post_text: str) -> List[Dict[str, str]]:
    """
    獲取品牌調性分析提示詞
    
    Args:
        brand_info: 品牌信息
        post_text: 帖子文本
        
    Returns:
        List[Dict[str, str]]: 消息列表
    """
    manager = PromptManager()
    
    # 將多行文字格式化為一行，保留項目符號格式
    def format_multiline_text(text):
        if not text:
            return ""
        
        # 如果 text 是列表，先轉換為字符串
        if isinstance(text, list):
            text = "\n".join(str(item) for item in text)
        
        # 確保 text 是字符串
        if not isinstance(text, str):
            text = str(text)
            
        # 將換行符替換為空格，但保留項目符號格式
        lines = text.split("\n")
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)
        return "\n".join(formatted_lines)
    
    prompts = manager.get_prompt("brand_relevance", {
        "brand_name": brand_info.get("name", ""),
        "brand_intention": format_multiline_text(brand_info.get("intention", "")),
        "brand_emotion_function": format_multiline_text(brand_info.get("emotion_function", "")),
        "brand_core_drives": format_multiline_text(brand_info.get("core_drives", "")),
        "brand_target_audience": format_multiline_text(brand_info.get("when_this_language_is_needed", "一般大眾")),
        "brand_redlines": format_multiline_text(brand_info.get("redlines", "")),
        "post_text": post_text
    })
    
    return [
        {"role": "system", "content": prompts["system"]},
        {"role": "user", "content": prompts["user"]}
    ]

def get_content_generation_prompt(brand_info: Dict[str, str], topic: str, framework: str) -> List[Dict[str, str]]:
    """
    獲取內容生成提示詞
    
    Args:
        brand_info: 品牌信息
        topic: 主題
        framework: 框架
        
    Returns:
        List[Dict[str, str]]: 消息列表
    """
    manager = PromptManager()
    prompts = manager.get_prompt("content_generation", {
        "brand_name": brand_info.get("name", ""),
        "brand_description": brand_info.get("description", ""),
        "brand_style": brand_info.get("style", ""),
        "brand_target_audience": brand_info.get("target_audience", ""),
        "topic": topic,
        "framework": framework
    })
    
    return [
        {"role": "system", "content": prompts["system"]},
        {"role": "user", "content": prompts["user"]}
    ]

def get_brand_relevance_batch_prompt(brand_info: Dict[str, str], posts: List[Dict]) -> List[Dict[str, str]]:
    """
    獲取品牌調性批量分析提示詞
    
    Args:
        brand_info: 品牌信息
        posts: 帖子列表，每個帖子為一個字典，包含 id 和 text 字段
        
    Returns:
        List[Dict[str, str]]: 消息列表
    """
    import json
    
    manager = PromptManager()
    
    # 將多行文字格式化為一行，保留項目符號格式
    def format_multiline_text(text):
        if not text:
            return ""
        
        # 如果 text 是列表，先轉換為字符串
        if isinstance(text, list):
            text = "\n".join(str(item) for item in text)
        
        # 確保 text 是字符串
        if not isinstance(text, str):
            text = str(text)
            
        # 將換行符替換為空格，但保留項目符號格式
        lines = text.split("\n")
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)
        return "\n".join(formatted_lines)
    
    # 讀取品牌主題池
    def load_brand_topics_pool(brand_id):
        """讀取品牌主題池"""
        try:
            import yaml
            import os
            
            # 假設品牌ID可以從brand_info中取得，如果沒有則使用預設
            # 先嘗試從brand_info中推斷brand_id
            if "forest_house" in brand_info.get("name", "").lower() or "靜謐森林屋" in brand_info.get("name", ""):
                brand_id = "forest_house"
            else:
                # 如果無法確定，嘗試讀取所有可能的品牌目錄
                brands_dir = "brands"
                if os.path.exists(brands_dir):
                    for folder in os.listdir(brands_dir):
                        folder_path = os.path.join(brands_dir, folder)
                        if os.path.isdir(folder_path):
                            brand_id = folder
                            break
                else:
                    return []
            
            categories_file = os.path.join("brands", brand_id, "categories.yaml")
            if not os.path.exists(categories_file):
                return []
            
            with open(categories_file, 'r', encoding='utf-8') as f:
                categories = yaml.safe_load(f)
            
            # 提取大主題（一級分類）
            topics_pool = list(categories.keys()) if categories else []
            return topics_pool
            
        except Exception as e:
            import logging
            logging.warning(f"讀取品牌主題池時出錯: {e}")
            return []
    
    # 獲取品牌主題池
    topics_pool = load_brand_topics_pool("")
    topics_pool_str = json.dumps(topics_pool, ensure_ascii=False) if topics_pool else "[]"
    
    # 組織帖子文本格式
    posts_text = ""
    for i, post in enumerate(posts):
        post_id = post.get("id", f"unknown_{i}")
        posts_text += f"===文章 {i+1}===\n"
        posts_text += f"ID: {post_id}\n"
        posts_text += f"內容: {post.get('text', '')}\n\n"
    
    prompts = manager.get_prompt("brand_relevance_batch", {
        "brand_name": brand_info.get("name", ""),
        "brand_intention": format_multiline_text(brand_info.get("intention", "")),
        "brand_emotion_function": format_multiline_text(brand_info.get("emotion_function", "")),
        "brand_core_drives": format_multiline_text(brand_info.get("core_drives", "")),
        "brand_target_audience": format_multiline_text(brand_info.get("when_this_language_is_needed", "一般大眾")),
        "brand_redlines": format_multiline_text(brand_info.get("redlines", "")),
        "topics_pool": topics_pool_str,
        "posts_text": posts_text
    })
    
    return [
        {"role": "system", "content": prompts["system"]},
        {"role": "user", "content": prompts["user"]}
    ]

def get_content_creation_prompt(brand_info: Dict[str, str], creation_params: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    獲取內容創作提示詞
    
    Args:
        brand_info: 品牌信息
        creation_params: 創作參數，包含：
            - topic: 主題
            - selected_dimensions: 選定的品牌維度
            - reference_content: 參考內容
            - reference_mode: 參考模式
            - supplement_content: 補充說明
            - content_length: 內容長度
            - creativity_level: 創新程度
        
    Returns:
        List[Dict[str, str]]: 消息列表
    """
    manager = PromptManager()
    
    # 格式化選定的品牌維度
    selected_dimensions = creation_params.get('selected_dimensions', {})
    dimensions_text = ""
    if selected_dimensions:
        for dim_name, dim_values in selected_dimensions.items():
            if dim_values:
                dimensions_text += f"- {dim_name}: {', '.join(dim_values)}\n"
    
    if not dimensions_text:
        dimensions_text = "未選擇特定維度"
    
    # 格式化參考模式
    reference_mode = creation_params.get('reference_mode', 0)
    reference_mode_text = "語感參考" if reference_mode == 0 else "融入內容"
    
    # 格式化參考內容
    reference_content = creation_params.get('reference_content', '').strip()
    if not reference_content:
        reference_content = "無參考內容"
    
    # 格式化補充說明
    supplement_content = creation_params.get('supplement_content', '').strip()
    if not supplement_content:
        supplement_content = "無補充說明"
    
    # 將多行文字格式化
    def format_multiline_text(text):
        if not text:
            return ""
        
        # 如果 text 是列表，先轉換為字符串
        if isinstance(text, list):
            text = "\n".join(str(item) for item in text)
        
        # 確保 text 是字符串
        if not isinstance(text, str):
            text = str(text)
            
        lines = text.split("\n")
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)
        return "\n".join(formatted_lines)
    
    prompts = manager.get_prompt("content_generation", {
        "brand_name": brand_info.get("name", ""),
        "brand_description": brand_info.get("description", ""),
        "brand_intention": format_multiline_text(brand_info.get("intention", "")),
        "brand_emotion_function": format_multiline_text(brand_info.get("emotion_function", "")),
        "brand_core_drives": format_multiline_text(brand_info.get("core_drives", "")),
        "brand_target_audience": format_multiline_text(brand_info.get("when_this_language_is_needed", "一般大眾")),
        "brand_redlines": format_multiline_text(brand_info.get("redlines", "")),
        "topic": creation_params.get('topic', ''),
        "selected_dimensions": dimensions_text,
        "reference_content": reference_content,
        "reference_mode": reference_mode_text,
        "supplement_content": supplement_content,
        "content_length": creation_params.get('content_length', '中 (100-300字)'),
        "creativity_level": creation_params.get('creativity_level', 3)
    })
    
    return [
        {"role": "system", "content": prompts["system"]},
        {"role": "user", "content": prompts["user"]}
    ]

def get_content_batch_creation_prompt(brand_info: Dict[str, str], creation_params: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    獲取批量內容創作提示詞
    
    Args:
        brand_info: 品牌信息
        creation_params: 創作參數，包含 content_count 等
        
    Returns:
        List[Dict[str, str]]: 消息列表
    """
    manager = PromptManager()
    
    # 格式化選定的品牌維度
    selected_dimensions = creation_params.get('selected_dimensions', {})
    dimensions_text = ""
    if selected_dimensions:
        for dim_name, dim_values in selected_dimensions.items():
            if dim_values:
                dimensions_text += f"- {dim_name}: {', '.join(dim_values)}\n"
    
    if not dimensions_text:
        dimensions_text = "未選擇特定維度"
    
    # 格式化參考模式
    reference_mode = creation_params.get('reference_mode', 0)
    reference_mode_text = "語感參考" if reference_mode == 0 else "融入內容"
    
    # 格式化參考內容
    reference_content = creation_params.get('reference_content', '').strip()
    if not reference_content:
        reference_content = "無參考內容"
    
    # 格式化補充說明
    supplement_content = creation_params.get('supplement_content', '').strip()
    if not supplement_content:
        supplement_content = "無補充說明"
    
    # 將多行文字格式化
    def format_multiline_text(text):
        if not text:
            return ""
        
        # 如果 text 是列表，先轉換為字符串
        if isinstance(text, list):
            text = "\n".join(str(item) for item in text)
        
        # 確保 text 是字符串
        if not isinstance(text, str):
            text = str(text)
            
        lines = text.split("\n")
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)
        return "\n".join(formatted_lines)
    
    content_count = creation_params.get('content_count', 1)
    
    prompts = manager.get_prompt("content_batch_generation", {
        "brand_name": brand_info.get("name", ""),
        "brand_description": brand_info.get("description", ""),
        "brand_intention": format_multiline_text(brand_info.get("intention", "")),
        "brand_emotion_function": format_multiline_text(brand_info.get("emotion_function", "")),
        "brand_core_drives": format_multiline_text(brand_info.get("core_drives", "")),
        "brand_target_audience": format_multiline_text(brand_info.get("when_this_language_is_needed", "一般大眾")),
        "brand_redlines": format_multiline_text(brand_info.get("redlines", "")),
        "topic": creation_params.get('topic', ''),
        "selected_dimensions": dimensions_text,
        "reference_content": reference_content,
        "reference_mode": reference_mode_text,
        "supplement_content": supplement_content,
        "content_length": creation_params.get('content_length', '中 (100-300字)'),
        "creativity_level": creation_params.get('creativity_level', 3),
        "content_count": content_count
    })
    
    return [
        {"role": "system", "content": prompts["system"]},
        {"role": "user", "content": prompts["user"]}
    ]
