# Thread 內容創作系統

一個用來整理 Threads 內容、分析爆文、管理品牌素材，並透過 AI 輔助生成內容的桌面工具。

這個專案的核心組成：

- `PyQt5`：桌面 GUI
- `SQLite`：本地資料儲存
- `OpenAI` / `Gemini`：AI 內容分析與生成
- `Playwright`：Threads 爬蟲

## 這個專案能做什麼

- 管理多個品牌的設定、寫作風格與主題池
- 整理與分析 Threads 內容資料
- 篩選爆文與品牌相關內容
- 用 AI 輔助生成內容
- 透過 GUI 操作主要流程

## 目前分享版狀態

目前確認可用：

- 專案可啟動
- `python3 run.py --mode check` 可通過
- GUI 可正常初始化
- 品牌設定可載入
- 本地資料庫結構可正常初始化
- AI client 可正常初始化

目前已知限制：

- AI 是否真的能生成內容，取決於你自己的 API key、quota、billing 與模型權限
- `Gemini` 在某些帳號下可能會遇到 `429 RESOURCE_EXHAUSTED`
- 爬蟲功能依賴本機 Playwright / Chromium 執行環境，不保證每台電腦都能直接跑
- 分享版不包含本機資料庫、log、媒體素材與暫存檔

## 系統需求

- Python 3.10 以上
- macOS、Windows 或 Linux
- 網路連線

## 快速開始

### 1. 下載專案

```bash
git clone https://github.com/didi1119/thread.git
cd thread
```

### 2. 建立虛擬環境

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows：

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. 安裝依賴

```bash
pip install -r requirements.txt
```

### 4. 安裝 Playwright 瀏覽器

```bash
playwright install chromium
```

如果系統找不到 `playwright` 指令，可改用：

```bash
python -m playwright install chromium
```

### 5. 設定 API Key

先建立自己的 `.env`：

macOS / Linux：

```bash
cp .env_example .env
```

Windows：

```bash
copy .env_example .env
```

接著打開 `.env`，填入你自己的 API key。

使用 OpenAI：

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key
GOOGLE_API_KEY=
```

使用 Gemini：

```env
AI_PROVIDER=gemini
OPENAI_API_KEY=
GOOGLE_API_KEY=your-google-api-key
```

### 6. 先做健康檢查

```bash
python3 run.py --mode check
```

### 7. 啟動程式

```bash
python3 run.py
```

也可以明確指定模式：

```bash
python3 run.py --mode modular
python3 run.py --mode legacy
python3 run.py --mode check
```

## 第一次使用建議流程

1. 建立虛擬環境
2. 安裝 `requirements.txt`
3. 安裝 Playwright Chromium
4. 複製 `.env_example` 成 `.env`
5. 填入自己的 API key
6. 跑 `python3 run.py --mode check`
7. 成功後再開 GUI

## 專案結構

```text
ai/          AI client 與 prompt 邏輯
assets/      圖示與靜態資源
brands/      品牌設定、主題池、寫作風格
content/     內容生成相關模組
core/        核心設定、路徑、工作流程
crawlers/    Threads 爬蟲
database/    SQLite 資料庫操作
docs/        補充文件
tools/       工具腳本
ui/          PyQt5 GUI
run.py       專案入口
```

## 常用指令

安裝依賴：

```bash
pip install -r requirements.txt
```

安裝瀏覽器：

```bash
python -m playwright install chromium
```

健康檢查：

```bash
python3 run.py --mode check
```

啟動 GUI：

```bash
python3 run.py
```

## 常見問題

### 1. `python3 run.py --mode check` 通過，但 AI 生成功能失敗

常見原因：

- API key 沒填
- API key 無效
- 供應商 quota 不足
- 帳單或權限未開啟
- 模型名稱或權限不符合帳號方案

### 2. 使用 Gemini 時出現 `429 RESOURCE_EXHAUSTED`

這通常不是程式碼錯誤，而是：

- 免費額度已用完
- 該專案沒有可用 quota
- billing 未啟用

請改用自己的可用 Gemini key，或切換到 OpenAI。

### 3. 爬蟲無法啟動

先確認：

```bash
python -m playwright install chromium
```

如果仍然失敗，通常是：

- 本機瀏覽器環境異常
- Playwright 安裝不完整
- Chromium 啟動時被系統或環境限制中斷

這類問題通常和本機環境有關，不一定是專案程式碼壞掉。

### 4. GUI 可以開，但沒有資料

這是正常的。

這份 GitHub 分享版故意沒有包含：

- `.env`
- `threads_viral_db.sqlite`
- `logs/`
- `media/`
- `temp_images/`
- `backups/`

所以你下載後可能會從空資料開始使用。

### 5. 為什麼 repo 裡沒有影音素材或資料庫？

因為這份是可分享版，不是原始工作目錄。這樣做有幾個目的：

- 避免把個人資料或本機執行資料公開
- 避免 repo 體積過大
- 避免把 API key、log、快取與媒體檔一起上傳

## 安全提醒

- 不要把自己的 `.env` 上傳到 GitHub
- 不要把真實 API key 寫進程式碼、README 或設定範本
- 如果你曾經把 key 放進專案資料夾並分享過，請直接 rotate key

## 分享版排除內容

這個 repo 已排除以下本機資料：

- `.env`
- `threads_viral_db.sqlite`
- `logs/`
- `media/`
- `temp_images/`
- `backups/`
- 執行產生的快取與 log

如果你需要示範資料，建議另外提供一份乾淨的測試資料，而不是直接把本機工作資料夾全部上傳。

## 備註

這份 repo 是整理後的分享版，目標是讓其他人可以：

- 下載
- 安裝依賴
- 填自己的 API key
- 先做健康檢查
- 再視自己環境決定是否啟用 AI 與爬蟲功能
