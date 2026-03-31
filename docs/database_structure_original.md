# 🗂️ Threads 爬蟲系統 - 原版資料庫結構文檔

## 📋 概述

本文檔記錄 Threads 爬蟲系統的**原版資料庫結構**，基於 `threads_viral_db原版.sqlite`。
此文檔作為系統架構參考，確保所有後續修改都基於原始設計進行。

## 🗃️ 資料庫表結構

### 1. `posts` 表 (主要帖子表)
```sql
CREATE TABLE posts (
    id TEXT PRIMARY KEY,              -- 帖子唯一ID
    username TEXT,                    -- 用戶名
    text TEXT,                        -- 帖子內容
    created_at TEXT,                  -- 創建時間
    published_on INTEGER,             -- 發布時間戳
    like_count INTEGER,               -- 讚數
    reply_count INTEGER,              -- 回覆數
    repost_count INTEGER,             -- 轉發數
    share_count INTEGER,              -- 分享數
    media_urls TEXT,                  -- 媒體URL (JSON格式)
    added_time TEXT,                  -- 系統添加時間
    hashtags TEXT                     -- 標籤 (JSON格式)
);
```
**記錄數量**: 645 筆

### 2. `viral_posts` 表 (爆文表)
```sql
CREATE TABLE viral_posts (
    id TEXT PRIMARY KEY,              -- 爆文記錄ID
    post_id TEXT,                     -- 關聯帖子ID
    filter_date TEXT,                 -- 篩選日期
    original_engagement INTEGER,      -- 原始參與度
    FOREIGN KEY (post_id) REFERENCES posts (id)
);
```
**記錄數量**: 260 筆

### 3. `brand_viral_posts` 表 (品牌篩選後爆文)
```sql
CREATE TABLE brand_viral_posts (
    id TEXT PRIMARY KEY,              -- 篩選記錄ID
    post_id TEXT,                     -- 關聯帖子ID
    filter_date TEXT,                 -- 篩選日期
    brand TEXT,                       -- 品牌ID
    relevance_score INTEGER,          -- 相關性分數
    short_reason TEXT,                -- 篩選理由簡述
    topics_hit TEXT,                  -- 命中主題 (JSON格式)
    FOREIGN KEY (post_id) REFERENCES posts (id)
);
```
**記錄數量**: 744 筆

### 4. `polished_posts` 表 (修改後的帖子)
```sql
CREATE TABLE polished_posts (
    id TEXT PRIMARY KEY,              -- 修改記錄ID
    post_id TEXT,                     -- 關聯帖子ID
    original_text TEXT,               -- 原始文本
    polished_text TEXT,               -- 修改後文本
    brand TEXT,                       -- 品牌ID
    created_at TEXT,                  -- 創建時間
    status TEXT,                      -- 狀態
    scheduled_at TEXT,                -- 預定發布時間
    published INTEGER,                -- 是否已發布
    FOREIGN KEY (post_id) REFERENCES posts (id)
);
```
**記錄數量**: 4 筆

### 5. `crawler_accounts` 表 (爬蟲帳號)
```sql
CREATE TABLE crawler_accounts (
    id INTEGER PRIMARY KEY,           -- 帳號ID
    username TEXT NOT NULL,           -- 用戶名
    category TEXT,                    -- 類別
    added_at TIMESTAMP,               -- 添加時間
    last_crawled_at TIMESTAMP,        -- 最後爬取時間
    success_rate REAL,                -- 成功率
    crawl_count INTEGER,              -- 爬取次數
    is_active BOOLEAN,                -- 是否啟用
    notes TEXT                        -- 備註
);
```
**記錄數量**: 7 筆

### 6. `media_files` 表 (媒體檔案管理) - **新增**
```sql
CREATE TABLE media_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,    -- 媒體檔案ID
    post_id TEXT NOT NULL,                   -- 關聯帖子ID
    original_url TEXT NOT NULL,              -- 原始媒體URL
    local_path TEXT,                         -- 本地檔案路徑
    file_type TEXT,                          -- 檔案類型
    file_size INTEGER,                       -- 檔案大小
    mime_type TEXT,                          -- MIME類型
    download_status TEXT DEFAULT 'pending',  -- 下載狀態
    download_time TEXT,                      -- 下載時間
    file_hash TEXT,                          -- 檔案雜湊值
    thumbnail_path TEXT,                     -- 縮略圖路徑
    metadata TEXT,                           -- 媒體元數據
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, -- 創建時間
    FOREIGN KEY (post_id) REFERENCES posts (id)
);
```
**記錄數量**: 0 筆 (新表)

### 7. 其他表
- `tags` 表: 標籤管理
- `content_library` 表: 內容庫
- `db_version` 表: 資料庫版本控制
- `sqlite_sequence` 表: SQLite 自動遞增序列

## ⚠️ **重要發現：新增的表**

基於原版資料庫，系統新增了以下表以支援智能媒體下載功能：
- ✅ `media_files` 表 (媒體檔案管理) - **已添加**

## 🔄 系統工作流程

### 核心流程 (更新版)
1. **爬蟲階段**: 爬取帖子 → 存入 `posts` 表
2. **爆文篩選**: 讚數 ≥ 1000 → 存入 `viral_posts` 表  
3. **🆕 智能媒體檢測**: 狀態變化觸發 → 標記需要下載的媒體
4. **🆕 媒體下載**: 下載爆文媒體 → 存入 `media_files` 表
5. **品牌分析**: AI分析爆文適合度 → 存入 `brand_viral_posts` 表
6. **內容修改**: 人工修改適合的爆文 → 存入 `polished_posts` 表

### 資料流向 (更新版)
```
爬蟲帳號 (crawler_accounts) 
    ↓
原始帖子 (posts)
    ↓ (讚數篩選)
爆文 (viral_posts)
    ↓ (智能檢測)
🆕 媒體下載觸發 → 媒體檔案 (media_files)
    ↓ (AI品牌分析)
品牌適合爆文 (brand_viral_posts)
    ↓ (人工修改)
最終發布內容 (polished_posts)
```

### 🆕 智能媒體下載機制
**觸發條件：**
1. **狀態變化**: 帖子從非爆文變成爆文 (讚數跨越1000門檻)
2. **媒體不完整**: 爆文媒體未完整下載或檔案遺失

**處理邏輯：**
1. 每次帖子更新時檢查讚數變化
2. 智能判斷是否需要觸發媒體下載
3. 避免重複下載已完整的媒體
4. 批量處理並收集待下載清單

## 🎯 **關鍵設計原則** (更新版)

1. **數據完整性**: 所有表都有完整的主外鍵關係
2. **漸進式篩選**: 從原始帖子逐步篩選到最終內容
3. **🆕 智能觸發**: 基於狀態變化自動決定是否下載媒體
4. **追溯性**: 保留完整的處理歷程和時間戳記
5. **可擴展性**: 預留品牌、類別等分類欄位
6. **🆕 避免重複**: 智能檢測已下載媒體，避免浪費資源

## 📊 **統計數據 (更新版)**

- 總帖子數: 645 筆
- 爆文數: 260 筆 (破千讚)  
- 品牌分析數: 744 筆 (多品牌交叉分析)
- 🆕 媒體檔案: 0 筆 (新功能，等待使用)
- 爬蟲帳號: 7 個
- 最終內容: 4 篇

## 🚨 **後續修改注意事項** (更新版)

1. **✅ 智能媒體下載功能**已經完成實現並測試
2. **✅ media_files表**已添加，支援完整的媒體檔案管理
3. **避免新增download_tasks表**，保持架構簡潔
4. 所有修改都保持**向後兼容性**
5. 新功能遵循現有的**數據流向和命名規範**
6. **🆕 特殊情況處理**已完善：
   - 重複爬到相同文章，讚數增加變成爆文 → ✅ 自動觸發媒體下載
   - 本來就是爆文又被爬到 → ✅ 智能檢測跳過重複下載

---

**文檔版本**: v2.0 (加入智能媒體下載)  
**更新日期**: 2024-12-06  
**基於資料庫**: threads_viral_db.sqlite  
**記錄者**: AI Assistant 