from PyQt5.QtCore import QThread, pyqtSignal
import os
import sys


class AnalysisThread(QThread):
    """調性分析執行緒，執行實際的分析工作"""
    
    # 自定義訊號
    update_progress = pyqtSignal(int)  # 更新進度條
    update_status = pyqtSignal(str)    # 更新狀態文字
    update_detail = pyqtSignal(dict)   # 更新詳細資訊
    analysis_finished = pyqtSignal(bool, dict)  # 分析完成信號 (成功與否, 結果摘要)
    token_stats_updated = pyqtSignal(dict)  # 新增：token統計更新信號
    
    def __init__(self, brand_id, min_likes=1000, limit=None, batch_size=200, exclude_filtered=True, model="gpt-4.1-nano"):
        super().__init__()
        self.brand_id = brand_id
        self.min_likes = min_likes
        self.limit = limit
        self.batch_size = batch_size
        self.exclude_filtered = exclude_filtered
        self.model = model
        self.is_running = False
        
        # 初始化統計管理器
        from core.analysis_stats import AnalysisStatsManager
        self.stats_manager = AnalysisStatsManager()

    def run(self):
        """執行調性分析工作"""
        self.is_running = True
        print(f"調性分析執行緒啟動，品牌: {self.brand_id}")
        
        try:
            self.update_status.emit(f"開始分析品牌 {self.brand_id} 的調性")
            self.update_progress.emit(5)  # 開始進度
            
            # 獲取初始統計數據
            try:
                initial_stats = self.stats_manager.get_tone_analysis_stats(self.brand_id, self.min_likes)
                initial_analyzed = initial_stats['analyzed_posts']
                initial_matched = initial_stats['matched_posts']
                
                print(f"初始狀態: 總帖子數={initial_stats['total_posts']}, 已分析={initial_analyzed}, 符合調性={initial_matched}")
                
                # 更新分析詳情
                self.update_detail.emit({
                    'brand_id': self.brand_id,
                    'total_posts': initial_stats['total_posts'],
                    'analyzed_posts': initial_analyzed,
                    'matched_posts': initial_matched,
                    'progress_percent': 5
                })
            except Exception as e:
                print(f"獲取初始分析狀態失敗: {e}")
                initial_analyzed = 0
                initial_matched = 0
            
            # 檢查是否有待分析的文章
            try:
                from core.workflow import run_brand_analysis_workflow
                print(f"開始執行品牌分析工作流: {self.brand_id}")
                
                # 先檢查是否有未分析的文章
                pending_posts = self.stats_manager.get_pending_posts_count(
                    self.brand_id, self.min_likes, self.exclude_filtered
                )
                
                if pending_posts == 0:
                    # 沒有待分析的文章
                    self.update_progress.emit(100)
                    self.update_status.emit("✅ 所有文章已分析完成，無需重複分析")
                    
                    # 獲取最終統計
                    final_stats = self.stats_manager.get_tone_analysis_stats(self.brand_id, self.min_likes)
                    result_summary = {
                        'brand_id': self.brand_id,
                        'total_posts': final_stats['total_posts'],
                        'analyzed_posts': final_stats['analyzed_posts'],
                        'new_analyzed': 0,
                        'matched_posts': final_stats['matched_posts'],
                        'new_matched': 0,
                        'status': 'already_complete'
                    }
                    self.analysis_finished.emit(True, result_summary)
                    return
                
                self.update_status.emit(f"發現 {pending_posts} 篇待分析文章，開始分析...")
                
                # 手動進度更新
                self.update_progress.emit(10)
                self.update_status.emit("正在分析爆文...")
                
                # 執行分析 - 使用workflow模組
                workflow_result = self._execute_workflow()
                success = workflow_result.get("success", False) if isinstance(workflow_result, dict) else workflow_result
                
                # 模擬進度更新
                self._update_progress_simulation()
                
                # 處理分析結果
                self._process_analysis_results(workflow_result, initial_analyzed, initial_matched, success)
                
            except Exception as e:
                self._handle_analysis_error(e)
                
        except Exception as e:
            self._handle_thread_error(e)
        
        self.is_running = False
    
    def _execute_workflow(self):
        """執行分析工作流"""
        try:
            from core.workflow import run_brand_analysis_workflow
            import inspect
            
            sig = inspect.signature(run_brand_analysis_workflow)
            params = list(sig.parameters.keys())
            print(f"run_brand_analysis_workflow 函數參數: {params}")
            print(f"傳遞的參數值 - brand_id: {self.brand_id}, min_likes: {self.min_likes}, limit: {self.limit}, batch_size: {self.batch_size}, exclude_filtered: {self.exclude_filtered}, model: {self.model}")
            
            # 調用工作流
            return run_brand_analysis_workflow(
                self.brand_id, 
                min_likes=self.min_likes,
                limit=self.limit,
                batch_size=self.batch_size,
                exclude_filtered=self.exclude_filtered,
                model=self.model
            )
            
        except Exception as e:
            print(f"調用 run_brand_analysis_workflow 函數時出錯: {e}")
            return None
    
    def _update_progress_simulation(self):
        """模擬進度更新"""
        for progress in range(10, 100, 10):
            if not self.is_running:
                break
            self.update_progress.emit(progress)
            self.update_status.emit(f"分析進行中... {progress}%")
            # 小延遲，避免UI卡頓
            import time
            time.sleep(0.1)
    
    def _process_analysis_results(self, workflow_result, initial_analyzed, initial_matched, success):
        """處理分析結果"""
        # 獲取最終結果
        final_stats = self.stats_manager.get_tone_analysis_stats(self.brand_id, self.min_likes)
        
        # 計算新增的分析數量
        new_analyzed = final_stats['analyzed_posts'] - initial_analyzed
        new_matched = final_stats['matched_posts'] - initial_matched
        
        # 更新最終進度和狀態
        self.update_progress.emit(100)
        
        if success:
            result_summary = {
                'brand_id': self.brand_id,
                'total_posts': final_stats['total_posts'],
                'analyzed_posts': final_stats['analyzed_posts'],
                'new_analyzed': new_analyzed,
                'matched_posts': final_stats['matched_posts'],
                'new_matched': new_matched,
                'status': 'success'
            }
            self.update_status.emit(f"分析完成，新分析 {new_analyzed} 個帖子，其中 {new_matched} 個符合調性")
            
            # 處理token統計信息
            self._process_token_stats(workflow_result, new_analyzed)
            
            self.analysis_finished.emit(True, result_summary)
        else:
            self.update_status.emit("分析過程中出現問題")
            self.analysis_finished.emit(False, {
                'brand_id': self.brand_id,
                'error': "分析過程中出現問題，請檢查日誌",
                'status': 'error'
            })
    
    def _process_token_stats(self, workflow_result, new_analyzed):
        """處理token統計信息"""
        try:
            from core.pricing_calculator import OpenAIPricingCalculator
            
            if isinstance(workflow_result, dict) and "token_stats" in workflow_result:
                # 使用真實的token統計信息
                token_stats = workflow_result["token_stats"]
                
                cost_data = OpenAIPricingCalculator.calculate_cost(
                    self.model,
                    token_stats.get("total_prompt_tokens", 0),
                    token_stats.get("total_completion_tokens", 0)
                )
                
                ui_stats = OpenAIPricingCalculator.get_token_stats_for_ui(cost_data, new_analyzed)
                ui_stats.update({
                    'api_calls_count': token_stats.get("api_calls_count", 0),
                    'note': f'真實Token使用量：總計{cost_data["total_tokens"]:,}tokens，費用${cost_data["total_cost_usd"]:.4f}美金（約NT${cost_data["total_cost_twd"]:.2f}），模型{self.model}費率Prompt${cost_data["prompt_rate"]}/1K+Completion${cost_data["completion_rate"]}/1K'
                })
                
                self.token_stats_updated.emit(ui_stats)
            else:
                # 使用估算的token統計信息
                cost_data = OpenAIPricingCalculator.estimate_cost_for_posts(self.model, new_analyzed)
                ui_stats = OpenAIPricingCalculator.get_token_stats_for_ui(cost_data, new_analyzed)
                ui_stats['note'] = f'估算Token使用量（無法獲取真實數據），預計費用約${cost_data["total_cost_usd"]:.4f}美金（約NT${cost_data["total_cost_twd"]:.2f}），模型{self.model}，詳細數據請查看執行日誌'
                
                self.token_stats_updated.emit(ui_stats)
                
        except Exception as e:
            print(f"處理token統計時出錯: {e}")
    
    def _handle_analysis_error(self, error):
        """處理分析錯誤"""
        import traceback
        traceback.print_exc()
        error_msg = f"執行品牌分析時出錯: {str(error)}"
        print(error_msg)
        self.update_status.emit(error_msg)
        self.update_progress.emit(0)
        self.analysis_finished.emit(False, {
            'brand_id': self.brand_id,
            'error': error_msg,
            'status': 'error'
        })
    
    def _handle_thread_error(self, error):
        """處理執行緒錯誤"""
        import traceback
        traceback.print_exc()
        error_msg = f"調性分析執行緒發生嚴重錯誤: {str(error)}"
        print(error_msg)
        self.update_status.emit(error_msg)
        self.update_progress.emit(0)
        self.analysis_finished.emit(False, {
            'brand_id': self.brand_id,
            'error': error_msg,
            'status': 'error'
        })

    def stop(self):
        """停止分析執行"""
        if self.is_running:
            self.terminate()
            self.is_running = False
            print("調性分析執行緒被強制停止") 