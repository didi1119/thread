#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Thread內容創作系統 - 內容生成器
負責基於各種模式生成內容
"""

import logging
import time
import json
import random
from typing import Dict, Any, List, Optional, Tuple, Union

# 配置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ContentGenerator:
    """內容生成器"""
    
    def __init__(self, db_manager=None, config=None):
        """
        初始化內容生成器
        
        Args:
            db_manager: 資料庫管理器實例
            config: 配置信息
        """
        self.db_manager = db_manager
        self.config = config or {}
        self.is_running = False
        self._progress = 0
        self._status = "準備中"
        logger.info("內容生成器初始化完成")
    
    def generate_theme(self, brand_profile: Dict[str, Any], topic: str = None, count: int = 5) -> List[Dict[str, Any]]:
        """
        生成內容主題
        
        Args:
            brand_profile: 品牌調性資料
            topic: 指定主題範圍 (可選)
            count: 生成主題數量
            
        Returns:
            生成的主題列表
        """
        logger.info(f"為品牌 {brand_profile.get('name', '未知')} 生成 {count} 個主題")
        
        try:
            # TODO: 實現更先進的主題生成邏輯，建議使用AI API
            # 現在使用模擬數據
            
            # 模擬生成延遲
            time.sleep(1)
            
            # 品牌關鍵詞
            keywords = brand_profile.get('keywords', [])
            tone = brand_profile.get('tone', {})
            
            # 主題類型
            theme_types = [
                "{{關鍵詞}}如何幫助你{{效果}}",
                "為什麼{{關鍵詞}}讓你的{{效果}}更好",
                "{{數字}}個{{關鍵詞}}的秘密技巧",
                "{{關鍵詞}}專家的{{效果}}建議",
                "{{關鍵詞}}中的常見誤解"
            ]
            
            # 填充值
            effects = [
                "生活更美好", "工作更高效", "提升效率", 
                "健康發展", "釋放潛能", "成長進步"
            ]
            
            numbers = ["5", "7", "10", "3", "8"]
            
            # 生成主題
            themes = []
            for i in range(count):
                theme_type = random.choice(theme_types)
                effect = random.choice(effects)
                keyword = random.choice(keywords) if keywords else "產品"
                number = random.choice(numbers)
                
                # 替換模板
                theme_text = theme_type.replace("{{關鍵詞}}", keyword)
                theme_text = theme_text.replace("{{效果}}", effect)
                theme_text = theme_text.replace("{{數字}}", number)
                
                # 加入結果
                themes.append({
                    'id': f"theme_{int(time.time())}_{i}",
                    'title': theme_text,
                    'brand': brand_profile.get('name', '未知'),
                    'keywords': keywords,
                    'score': random.randint(70, 95)
                })
            
            logger.info(f"成功生成 {len(themes)} 個主題")
            return themes
            
        except Exception as e:
            logger.error(f"生成主題時出錯: {str(e)}", exc_info=True)
            return []
    
    def generate_content_from_viral(self, viral_post: Dict[str, Any], brand_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        基於爆文生成適合品牌的內容
        
        Args:
            viral_post: 爆文數據
            brand_profile: 品牌調性資料
            
        Returns:
            生成的內容
        """
        logger.info(f"基於爆文 {viral_post.get('id', '未知')} 為品牌 {brand_profile.get('name', '未知')} 生成內容")
        
        try:
            # TODO: 實現更先進的內容生成邏輯，建議使用AI API
            # 現在使用模擬數據
            
            # 模擬生成延遲
            time.sleep(1.5)
            
            original_text = viral_post.get('text', '')
            brand_name = brand_profile.get('name', '未知')
            keywords = brand_profile.get('keywords', [])
            
            # 模擬生成的內容
            generated_text = f"受到熱門貼文的啟發，我們想和大家分享關於{random.choice(keywords) if keywords else '這個主題'}的想法。\n\n"
            generated_text += f"原帖提到：「{original_text[:50]}...」，這讓我們思考了{brand_name}如何能夠...\n\n"
            generated_text += f"從{brand_name}的角度，我們認為...\n\n"
            generated_text += "希望這些想法對你有所啟發！"
            
            result = {
                'id': f"content_{int(time.time())}",
                'title': f"靈感來自熱門貼文的{brand_name}分享",
                'content': generated_text,
                'source_post_id': viral_post.get('id'),
                'brand': brand_name,
                'generated_at': time.strftime("%Y-%m-%d %H:%M:%S"),
                'quality_score': random.randint(70, 95)
            }
            
            logger.info(f"成功生成內容")
            return result
            
        except Exception as e:
            logger.error(f"基於爆文生成內容時出錯: {str(e)}", exc_info=True)
            return {
                'id': f"error_{int(time.time())}",
                'title': "生成失敗",
                'content': f"生成過程出錯: {str(e)}",
                'source_post_id': viral_post.get('id'),
                'brand': brand_profile.get('name', '未知'),
                'generated_at': time.strftime("%Y-%m-%d %H:%M:%S"),
                'quality_score': 0
            }
    
    def enhance_with_framework(self, draft_content: str, framework_type: str, brand_profile: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        使用寫作框架增強內容
        
        Args:
            draft_content: 草稿內容
            framework_type: 框架類型 (attention, story, benefit, outcome)
            brand_profile: 品牌調性資料 (可選)
            
        Returns:
            增強後的內容
        """
        logger.info(f"使用 {framework_type} 框架增強內容")
        
        try:
            # TODO: 實現更先進的框架增強邏輯，建議使用AI API
            # 現在使用模擬數據
            
            # 模擬增強延遲
            time.sleep(1.2)
            
            # 框架模板
            frameworks = {
                "attention": {
                    "description": "注意力框架 - 吸引用戶關注並產生興趣",
                    "structure": [
                        "引人注目的開場（問題/數據/故事）",
                        "為什麼這很重要",
                        "預告即將分享的內容",
                        "主要內容",
                        "行動號召"
                    ]
                },
                "story": {
                    "description": "故事框架 - 通過敘事傳達信息",
                    "structure": [
                        "設定場景",
                        "介紹挑戰/問題",
                        "展示解決方案",
                        "分享結果/成效",
                        "連接到當前情境"
                    ]
                },
                "benefit": {
                    "description": "利益框架 - 強調價值和好處",
                    "structure": [
                        "明確的價值主張",
                        "3-5個具體好處",
                        "支持這些好處的數據/證據",
                        "與競爭對手的對比",
                        "總結和行動號召"
                    ]
                },
                "outcome": {
                    "description": "結果框架 - 著重展示成果",
                    "structure": [
                        "明確的目標/期望成果",
                        "達成目標所需步驟",
                        "潛在的障礙和解決方案",
                        "實際案例/證明",
                        "具體下一步行動"
                    ]
                }
            }
            
            # 獲取選擇的框架
            framework = frameworks.get(framework_type, frameworks["attention"])
            
            # 分析草稿
            paragraphs = draft_content.split('\n\n')
            
            # 增強內容
            enhanced_content = ""
            framework_structure = framework["structure"]
            
            # 加入框架提示
            for i, section in enumerate(framework_structure):
                if i < len(paragraphs):
                    # 使用現有段落
                    enhanced_content += f"【{section}】\n{paragraphs[i]}\n\n"
                else:
                    # 新增框架部分
                    enhanced_content += f"【{section}】\n[在這裡添加{section}內容]\n\n"
            
            result = {
                'id': f"enhanced_{int(time.time())}",
                'original': draft_content,
                'enhanced': enhanced_content,
                'framework': {
                    'type': framework_type,
                    'description': framework["description"],
                    'structure': framework["structure"]
                },
                'generated_at': time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            logger.info(f"成功使用 {framework_type} 框架增強內容")
            return result
            
        except Exception as e:
            logger.error(f"增強內容時出錯: {str(e)}", exc_info=True)
            return {
                'id': f"error_{int(time.time())}",
                'original': draft_content,
                'enhanced': draft_content,
                'error': str(e),
                'generated_at': time.strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def get_progress(self) -> Dict[str, Any]:
        """獲取當前進度和狀態"""
        return {
            'progress': self._progress,
            'status': self._status,
            'is_running': self.is_running
        }


# 單例模式的內容生成器
_generator_instance = None

def get_content_generator(db_manager=None, config=None) -> ContentGenerator:
    """
    獲取內容生成器單例
    
    Args:
        db_manager: 資料庫管理器實例
        config: 配置信息
    
    Returns:
        內容生成器實例
    """
    global _generator_instance
    if _generator_instance is None:
        _generator_instance = ContentGenerator(db_manager, config)
    return _generator_instance


# 單元測試代碼
if __name__ == "__main__":
    # 簡單的測試內容生成器功能
    generator = ContentGenerator()
    
    # 測試品牌調性
    test_brand = {
        'name': '運動品牌',
        'keywords': ['運動', '健身', '活力', '挑戰'],
        'tone': {
            'formal': 0.3,
            'energetic': 0.9,
            'positive': 0.8
        }
    }
    
    # 測試生成主題
    themes = generator.generate_theme(test_brand, count=3)
    print("生成的主題:")
    for theme in themes:
        print(f"  - {theme['title']} (分數: {theme['score']})")
    print()
    
    # 測試基於爆文生成內容
    test_viral = {
        'id': 'viral_1',
        'text': '今天嘗試了新的訓練方法，效果驚人！只用了20分鐘就完成了平時45分鐘的訓練量。分享給大家，希望對你們也有幫助！',
        'username': 'fitness_expert',
        'likes': 1200
    }
    
    content = generator.generate_content_from_viral(test_viral, test_brand)
    print("基於爆文生成的內容:")
    print(f"標題: {content['title']}")
    print(f"內容:\n{content['content']}")
    print(f"品質分數: {content['quality_score']}")
    print()
    
    # 測試框架增強
    draft = "我最近發現了一個提高訓練效率的方法。\n\n這個方法結合了HIIT和傳統重訓，可以在短時間內達到很好的效果。\n\n我自己用了兩週，體能有明顯提升。"
    enhanced = generator.enhance_with_framework(draft, "story", test_brand)
    
    print("框架增強:")
    print(f"框架類型: {enhanced['framework']['type']}")
    print(f"框架描述: {enhanced['framework']['description']}")
    print(f"增強後內容:\n{enhanced['enhanced']}") 