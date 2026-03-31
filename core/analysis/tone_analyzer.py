#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Thread內容創作系統 - 調性分析器
負責分析內容與品牌調性的匹配度
"""

import logging
from typing import Dict, Any, List, Optional, Tuple

# 配置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ToneAnalyzer:
    """調性分析器"""
    
    def __init__(self, db_manager=None, config=None):
        """
        初始化調性分析器
        
        Args:
            db_manager: 資料庫管理器實例
            config: 配置信息
        """
        self.db_manager = db_manager
        self.config = config or {}
        self.is_running = False
        self._progress = 0
        self._status = "準備中"
        logger.info("調性分析器初始化完成")
    
    def analyze_post_for_brand(self, post: Dict[str, Any], brand_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析單篇帖子與品牌調性的匹配度
        
        Args:
            post: 帖子數據字典
            brand_profile: 品牌調性字典
        
        Returns:
            分析結果字典
        """
        logger.info(f"分析帖子 {post.get('id', '未知')} 與品牌 {brand_profile.get('name', '未知')} 的調性匹配度")
        
        try:
            # TODO: 實現實際的調性分析邏輯，可集成 AI API
            # 現在使用簡單規則進行模擬分析
            
            # 提取帖子文本
            text = post.get('text', '')
            hashtags = post.get('hashtags', [])
            
            # 提取品牌關鍵詞和調性
            brand_keywords = brand_profile.get('keywords', [])
            brand_tone = brand_profile.get('tone', {})
            brand_taboo = brand_profile.get('taboo', [])
            
            # 計算匹配分數
            score = 70  # 基礎分數
            reasons = []
            
            # 1. 檢查關鍵詞匹配度
            keyword_matches = []
            for keyword in brand_keywords:
                if keyword.lower() in text.lower():
                    keyword_matches.append(keyword)
                    score += 3
            
            if keyword_matches:
                reasons.append(f"包含品牌關鍵詞: {', '.join(keyword_matches)}")
            
            # 2. 檢查標籤匹配度
            hashtag_matches = []
            for tag in hashtags:
                tag = tag.lower().replace('#', '')
                for keyword in brand_keywords:
                    if keyword.lower() in tag:
                        hashtag_matches.append(tag)
                        score += 2
            
            if hashtag_matches:
                reasons.append(f"標籤與品牌關鍵詞相關: {', '.join(hashtag_matches)}")
            
            # 3. 檢查禁忌詞
            taboo_matches = []
            for taboo in brand_taboo:
                if taboo.lower() in text.lower():
                    taboo_matches.append(taboo)
                    score -= 10
            
            if taboo_matches:
                reasons.append(f"包含品牌禁忌詞: {', '.join(taboo_matches)}")
            
            # 4. 調性評估
            if 'formal' in brand_tone and brand_tone['formal'] > 0.7:
                # 檢查文本是否正式
                informal_indicators = ['!', '!!', '...', 'lol', 'omg', 'wtf']
                informal_count = sum(1 for ind in informal_indicators if ind in text.lower())
                if informal_count > 2:
                    score -= 5
                    reasons.append("文本過於非正式，與品牌正式調性不符")
            
            # 限制分數範圍
            score = max(0, min(100, score))
            
            # 生成整體評價
            if score >= 85:
                overall = "非常適合"
            elif score >= 70:
                overall = "較為適合"
            elif score >= 50:
                overall = "一般適合"
            else:
                overall = "不太適合"
            
            # 組裝結果
            result = {
                'post_id': post.get('id'),
                'brand': brand_profile.get('name'),
                'relevance_score': score,
                'reasons': reasons,
                'overall': overall
            }
            
            # 儲存到資料庫（如果可用）
            if self.db_manager:
                self.db_manager.add_brand_viral_analysis(
                    post_id=post.get('id'),
                    brand=brand_profile.get('name'),
                    relevance_score=score,
                    reason="; ".join(reasons)
                )
            
            return result
            
        except Exception as e:
            logger.error(f"分析帖子時出錯: {str(e)}", exc_info=True)
            return {
                'post_id': post.get('id'),
                'brand': brand_profile.get('name'),
                'relevance_score': 0,
                'reasons': [f"分析出錯: {str(e)}"],
                'overall': "分析失敗"
            }
    
    def batch_analyze(self, posts: List[Dict[str, Any]], brand_profile: Dict[str, Any], callbacks=None) -> List[Dict[str, Any]]:
        """
        批量分析帖子與品牌調性的匹配度
        
        Args:
            posts: 帖子列表
            brand_profile: 品牌調性字典
            callbacks: 回調函數字典，包含：
                - on_progress: 進度更新回調 fn(progress, status)
                - on_complete: 完成回調 fn(results)
                - on_error: 錯誤回調 fn(error)
        
        Returns:
            分析結果列表
        """
        self.is_running = True
        self._progress = 0
        self._status = "開始分析"
        brand_name = brand_profile.get('name', '未知品牌')
        logger.info(f"開始批量分析 {len(posts)} 篇帖子與品牌 {brand_name} 的調性匹配度")
        
        try:
            results = []
            
            total_posts = len(posts)
            for idx, post in enumerate(posts):
                # 更新進度和狀態
                self._progress = (idx / total_posts) * 100
                self._status = f"正在分析第 {idx+1}/{total_posts} 篇帖子"
                logger.info(f"分析第 {idx+1}/{total_posts} 篇帖子")
                
                if callbacks and 'on_progress' in callbacks:
                    callbacks['on_progress'](self._progress, self._status)
                
                # 檢查是否被中斷
                if not self.is_running:
                    logger.info("分析過程被用戶中斷")
                    break
                
                # 分析單篇帖子
                result = self.analyze_post_for_brand(post, brand_profile)
                results.append(result)
            
            # 完成
            self._progress = 100
            self._status = "分析完成"
            logger.info(f"分析完成：共 {len(results)} 篇帖子")
            
            if callbacks and 'on_complete' in callbacks:
                callbacks['on_complete'](results)
            
            self.is_running = False
            return results
            
        except Exception as e:
            self._status = f"分析錯誤: {str(e)}"
            logger.error(f"批量分析過程出錯: {str(e)}", exc_info=True)
            
            if callbacks and 'on_error' in callbacks:
                callbacks['on_error'](e)
            
            self.is_running = False
            raise
    
    def get_progress(self) -> Dict[str, Any]:
        """獲取當前進度和狀態"""
        return {
            'progress': self._progress,
            'status': self._status,
            'is_running': self.is_running
        }
    
    def stop(self) -> None:
        """停止分析"""
        logger.info("用戶請求停止分析")
        self.is_running = False
        self._status = "已停止"


# 單例模式的調性分析器
_analyzer_instance = None

def get_tone_analyzer(db_manager=None, config=None) -> ToneAnalyzer:
    """
    獲取調性分析器單例
    
    Args:
        db_manager: 資料庫管理器實例
        config: 配置信息
    
    Returns:
        調性分析器實例
    """
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = ToneAnalyzer(db_manager, config)
    return _analyzer_instance


# 單元測試代碼
if __name__ == "__main__":
    # 簡單的測試調性分析器功能
    analyzer = ToneAnalyzer()
    
    # 測試品牌調性
    test_brand = {
        'name': '運動品牌',
        'keywords': ['運動', '健身', '活力', '挑戰'],
        'tone': {
            'formal': 0.3,
            'energetic': 0.9,
            'positive': 0.8
        },
        'taboo': ['懶惰', '放棄', '不健康']
    }
    
    # 測試帖子
    test_posts = [
        {
            'id': 'test_1',
            'text': '今天挑戰了10公里跑步，感覺充滿活力！',
            'hashtags': ['#運動', '#挑戰自我', '#健康生活']
        },
        {
            'id': 'test_2',
            'text': '今天真的好累，只想躺著放棄運動了...',
            'hashtags': ['#累了', '#放棄']
        },
        {
            'id': 'test_3',
            'text': '分享一些健身的小技巧，希望對大家有幫助！',
            'hashtags': ['#健身', '#運動', '#生活方式']
        }
    ]
    
    # 測試分析
    for post in test_posts:
        result = analyzer.analyze_post_for_brand(post, test_brand)
        print(f"帖子 {post['id']} 的分析結果:")
        print(f"  匹配分數: {result['relevance_score']}")
        print(f"  原因: {', '.join(result['reasons'])}")
        print(f"  整體評價: {result['overall']}")
        print()
    
    # 測試批量分析
    def on_progress(progress, status):
        print(f"進度: {progress:.1f}%, 狀態: {status}")
    
    results = analyzer.batch_analyze(
        test_posts, 
        test_brand,
        callbacks={'on_progress': on_progress}
    )
    
    print(f"批量分析結果: {len(results)} 篇帖子") 