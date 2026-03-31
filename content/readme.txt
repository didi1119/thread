重構Thread內容生成系統計劃架構

1. 系統結構設計
建立新的content/brand_style_generator.py模組
實現BrandStyleGenerator類，繼承自ContentGenerator基類
移除爆文相關功能，簡化架構

2. 提示詞生成設計
實現generate_prompt方法，從品牌資訊自動構建提示詞
系統提示詞包含：品牌資料、品牌調性、目標受眾、寫作風格、範例
用戶提示詞包含：主題要求、文章數量、格式規範

3. 內容生成功能
實現generate_content方法，調用OpenAI API
處理不同品牌的寫作風格和結構要求
支援自動選擇合適的發文方式

4. GUI整合
在gui_app.py的內容創作>主題生成頁面添加功能
新增「顯示提示詞」按鈕
優化生成內容的顯示和保存功能

5. 測試和優化
測試forest_house品牌的內容生成
確保正確處理列表格式的theme_types和structure
優化prompt結構提高生成質量