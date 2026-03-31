"""
OpenAI API 費用計算器
統一管理不同模型的費率和費用計算邏輯
"""

class OpenAIPricingCalculator:
    """OpenAI API費用計算器"""
    
    # 模型費率配置（每1K tokens的美金價格）
    MODEL_PRICING = {
        "gpt-4.1-nano": {
            "prompt": 0.0015,    # $0.0015 per 1K prompt tokens
            "completion": 0.006   # $0.006 per 1K completion tokens
        },
        "gpt-4.1-mini": {
            "prompt": 0.003,     # $0.003 per 1K prompt tokens  
            "completion": 0.012   # $0.012 per 1K completion tokens
        },
        "gpt-4.1": {
            "prompt": 0.03,      # $0.03 per 1K prompt tokens
            "completion": 0.06    # $0.06 per 1K completion tokens
        }
    }
    
    # 匯率配置
    USD_TO_TWD_RATE = 31.0
    
    @classmethod
    def calculate_cost(cls, model_name, prompt_tokens=0, completion_tokens=0):
        """
        計算API使用費用
        
        Args:
            model_name: 模型名稱
            prompt_tokens: Prompt tokens數量
            completion_tokens: Completion tokens數量
            
        Returns:
            dict: 包含費用詳細信息的字典
        """
        # 獲取模型費率，如果模型不存在則使用mini作為預設
        pricing = cls.MODEL_PRICING.get(model_name, cls.MODEL_PRICING["gpt-4.1-mini"])
        
        # 計算費用
        prompt_cost = (prompt_tokens * pricing["prompt"]) / 1000
        completion_cost = (completion_tokens * pricing["completion"]) / 1000
        total_cost_usd = prompt_cost + completion_cost
        
        # 換算台幣
        total_cost_twd = total_cost_usd * cls.USD_TO_TWD_RATE
        prompt_cost_twd = prompt_cost * cls.USD_TO_TWD_RATE
        completion_cost_twd = completion_cost * cls.USD_TO_TWD_RATE
        
        return {
            "model_name": model_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "prompt_cost_usd": prompt_cost,
            "completion_cost_usd": completion_cost,
            "total_cost_usd": total_cost_usd,
            "prompt_cost_twd": prompt_cost_twd,
            "completion_cost_twd": completion_cost_twd,
            "total_cost_twd": total_cost_twd,
            "usd_to_twd_rate": cls.USD_TO_TWD_RATE,
            "prompt_rate": pricing["prompt"],
            "completion_rate": pricing["completion"]
        }
    
    @classmethod
    def estimate_cost_for_posts(cls, model_name, post_count, avg_tokens_per_post=150):
        """
        估算分析指定數量文章的費用
        
        Args:
            model_name: 模型名稱
            post_count: 文章數量
            avg_tokens_per_post: 每篇文章平均token數
            
        Returns:
            dict: 估算費用信息
        """
        total_tokens = post_count * avg_tokens_per_post
        estimated_prompt_tokens = int(total_tokens * 0.8)  # 假設80%是prompt
        estimated_completion_tokens = int(total_tokens * 0.2)  # 假設20%是completion
        
        return cls.calculate_cost(model_name, estimated_prompt_tokens, estimated_completion_tokens)
    
    @classmethod
    def format_cost_summary(cls, cost_data, analyzed_posts=0):
        """
        格式化費用摘要文字
        
        Args:
            cost_data: calculate_cost返回的費用數據
            analyzed_posts: 分析的文章數量
            
        Returns:
            str: 格式化的費用摘要
        """
        summary = []
        summary.append(f"=== 費用統計 (模型: {cost_data['model_name']}) ===")
        summary.append(f"Prompt費用: ${cost_data['prompt_cost_usd']:.4f} (NT${cost_data['prompt_cost_twd']:.2f}) - {cost_data['prompt_tokens']:,} tokens @ ${cost_data['prompt_rate']}/1K")
        summary.append(f"Completion費用: ${cost_data['completion_cost_usd']:.4f} (NT${cost_data['completion_cost_twd']:.2f}) - {cost_data['completion_tokens']:,} tokens @ ${cost_data['completion_rate']}/1K")
        summary.append(f"總費用: ${cost_data['total_cost_usd']:.4f} 美金 (NT${cost_data['total_cost_twd']:.2f} 台幣，匯率1:{cost_data['usd_to_twd_rate']})")
        
        if analyzed_posts > 0:
            avg_cost_usd = cost_data['total_cost_usd'] / analyzed_posts
            avg_cost_twd = cost_data['total_cost_twd'] / analyzed_posts
            summary.append(f"平均每篇文章費用: ${avg_cost_usd:.4f} 美金 (NT${avg_cost_twd:.2f} 台幣)")
        
        return "\n".join(summary)
    
    @classmethod
    def get_token_stats_for_ui(cls, cost_data, analyzed_posts=0):
        """
        為UI組件準備token統計數據
        
        Args:
            cost_data: calculate_cost返回的費用數據
            analyzed_posts: 分析的文章數量
            
        Returns:
            dict: UI所需的統計數據格式
        """
        return {
            'total_tokens': cost_data['total_tokens'],
            'total_prompt_tokens': cost_data['prompt_tokens'],
            'total_completion_tokens': cost_data['completion_tokens'],
            'analyzed_posts': analyzed_posts,
            'average_tokens_per_post': cost_data['total_tokens'] / analyzed_posts if analyzed_posts > 0 else 0,
            'estimated_cost_usd': cost_data['total_cost_usd'],
            'estimated_cost_twd': cost_data['total_cost_twd'],
            'usd_to_twd_rate': cost_data['usd_to_twd_rate'],
            'model_name': cost_data['model_name'],
            'prompt_rate': cost_data['prompt_rate'],
            'completion_rate': cost_data['completion_rate'],
            'note': f'Token使用量：總計{cost_data["total_tokens"]:,}tokens，費用${cost_data["total_cost_usd"]:.4f}美金（約NT${cost_data["total_cost_twd"]:.2f}），模型{cost_data["model_name"]}費率Prompt${cost_data["prompt_rate"]}/1K+Completion${cost_data["completion_rate"]}/1K'
        } 