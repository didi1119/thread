"""
分析統計數據管理器
統一管理調性分析的統計數據查詢和計算
"""

class AnalysisStatsManager:
    """分析統計數據管理器"""
    
    def __init__(self, db_manager=None):
        self.db_manager = db_manager
    
    def get_pending_posts_count(self, brand_id, min_likes=1000, exclude_filtered=True):
        """
        獲取待分析的文章數量
        
        Args:
            brand_id: 品牌ID
            min_likes: 最低讚數門檻
            exclude_filtered: 是否排除已篩選過的文章
            
        Returns:
            int: 待分析文章數量
        """
        try:
            if not self.db_manager:
                from database.models import ThreadsDatabase
                db = ThreadsDatabase()
            else:
                db = self.db_manager
            
            cursor = db.conn.cursor()
            
            if exclude_filtered:
                # 計算未被該品牌篩選過的爆文數量
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM viral_posts vp
                    JOIN posts p ON vp.post_id = p.id
                    LEFT JOIN brand_viral_posts bvp ON vp.post_id = bvp.post_id AND bvp.brand = ?
                    WHERE p.like_count >= ? AND bvp.post_id IS NULL
                """, (brand_id, min_likes))
            else:
                # 計算所有符合條件的爆文數量
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM viral_posts vp
                    JOIN posts p ON vp.post_id = p.id
                    WHERE p.like_count >= ?
                """, (min_likes,))
            
            count = cursor.fetchone()[0]
            
            if not self.db_manager:
                db.close()
                
            return count
            
        except Exception as e:
            print(f"獲取待分析文章數量時出錯: {e}")
            return 0
    
    def get_tone_analysis_stats(self, brand_id, min_likes=1000):
        """
        獲取調性分析統計數據
        
        Args:
            brand_id: 品牌ID
            min_likes: 最低讚數門檻
            
        Returns:
            dict: 包含統計數據的字典
        """
        try:
            if not self.db_manager:
                from database.models import ThreadsDatabase
                db = ThreadsDatabase()
            else:
                db = self.db_manager
            
            cursor = db.conn.cursor()
            
            # 獲取該品牌的總分析數量
            cursor.execute("""
                SELECT COUNT(*) FROM brand_viral_posts WHERE brand = ?
            """, (brand_id,))
            analyzed_posts = cursor.fetchone()[0]
            
            # 獲取該品牌符合調性的數量（分數>=70）
            cursor.execute("""
                SELECT COUNT(*) FROM brand_viral_posts 
                WHERE brand = ? AND relevance_score >= 70
            """, (brand_id,))
            matched_posts = cursor.fetchone()[0]
            
            # 獲取符合條件的總爆文數量
            cursor.execute("""
                SELECT COUNT(*) FROM viral_posts vp
                JOIN posts p ON vp.post_id = p.id
                WHERE p.like_count >= ?
            """, (min_likes,))
            total_posts = cursor.fetchone()[0]
            
            if not self.db_manager:
                db.close()
            
            return {
                'total_posts': total_posts,
                'analyzed_posts': analyzed_posts,
                'matched_posts': matched_posts,
                'analysis_rate': (analyzed_posts / total_posts * 100) if total_posts > 0 else 0,
                'match_rate': (matched_posts / analyzed_posts * 100) if analyzed_posts > 0 else 0
            }
            
        except Exception as e:
            print(f"獲取調性分析統計數據出錯: {e}")
            return {
                'total_posts': 0,
                'analyzed_posts': 0,
                'matched_posts': 0,
                'analysis_rate': 0,
                'match_rate': 0
            }
    
    def get_analysis_progress_summary(self, brand_id, min_likes=1000, exclude_filtered=True):
        """
        獲取分析進度摘要
        
        Args:
            brand_id: 品牌ID
            min_likes: 最低讚數門檻
            exclude_filtered: 是否排除已篩選過的文章
            
        Returns:
            dict: 進度摘要數據
        """
        stats = self.get_tone_analysis_stats(brand_id, min_likes)
        pending = self.get_pending_posts_count(brand_id, min_likes, exclude_filtered)
        
        return {
            **stats,
            'pending_posts': pending,
            'progress_percent': ((stats['analyzed_posts'] / (stats['analyzed_posts'] + pending)) * 100) if (stats['analyzed_posts'] + pending) > 0 else 100
        }
    
    def format_stats_summary(self, stats_data, brand_id):
        """
        格式化統計摘要文字
        
        Args:
            stats_data: 統計數據字典
            brand_id: 品牌ID
            
        Returns:
            str: 格式化的統計摘要
        """
        summary = []
        summary.append(f"=== 品牌 {brand_id} 分析統計 ===")
        summary.append(f"符合條件的總爆文: {stats_data['total_posts']:,} 篇")
        summary.append(f"已分析文章: {stats_data['analyzed_posts']:,} 篇 ({stats_data['analysis_rate']:.1f}%)")
        summary.append(f"符合調性文章: {stats_data['matched_posts']:,} 篇 ({stats_data['match_rate']:.1f}%)")
        
        if 'pending_posts' in stats_data:
            summary.append(f"待分析文章: {stats_data['pending_posts']:,} 篇")
            summary.append(f"整體進度: {stats_data['progress_percent']:.1f}%")
        
        return "\n".join(summary) 