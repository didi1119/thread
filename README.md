# Thread 內容創作系統

這是一個用來整理 Threads 內容、分析爆文、管理品牌素材，並透過 AI 輔助生成內容的桌面工具。介面使用 PyQt5，資料使用 SQLite，AI 可切換 OpenAI 或 Gemini，爬蟲使用 Playwright。

## 目前狀態

這份專案目前可以正常做的事：

- 啟動桌面 GUI
- 載入品牌設定
- 讀取本地資料庫
- 初始化 AI 客戶端

已知限制：

- Gemini 是否可用，取決於你自己的 API key、配額與 billing
- 爬蟲功能依賴本機 Playwright/Chromium 環境，不保證每台電腦都能直接跑

## 系統需求

- Python 3.10 以上
- macOS、Windows 或 Linux
- 網路連線

## 安裝步驟

1. 下載專案

可以直接下載 ZIP，或使用 git：

```bash
git clone <your-repo-url>
cd thread_auto_打包之前正式版
```

2. 安裝 Python 套件

建議先建立虛擬環境：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows 可改用：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. 安裝 Playwright 瀏覽器

```bash
playwright install chromium
```

如果系統找不到 `playwright` 指令，可改用：

```bash
python -m playwright install chromium
```

4. 設定 API Key

先複製範例設定：

```bash
cp .env_example .env
```

然後打開 `.env`，填入你自己的 key：

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key
GOOGLE_API_KEY=
```

或使用 Gemini：

```env
AI_PROVIDER=gemini
OPENAI_API_KEY=
GOOGLE_API_KEY=your-google-api-key
```

## 啟動方式

先做健康檢查：

```bash
python3 run.py --mode check
```

如果檢查正常，再啟動 GUI：

```bash
python3 run.py
```

也可以指定模式：

```bash
python3 run.py --mode modular
python3 run.py --mode legacy
python3 run.py --mode check
```

## 朋友第一次使用時建議流程

1. 安裝 Python 依賴
2. 安裝 Playwright Chromium
3. 複製 `.env_example` 成 `.env`
4. 填入自己的 API key
5. 先跑 `python3 run.py --mode check`
6. 成功後再打開 GUI

## 常見問題

### 1. `run.py --mode check` 通過，但 AI 生成功能失敗

通常是以下原因：

- API key 沒填
- API key 無效
- Gemini quota 不足
- 帳單或權限未開啟

### 2. 爬蟲無法啟動

先檢查：

```bash
python -m playwright install chromium
```

如果還是不行，通常是本機瀏覽器執行環境問題，不一定是專案程式碼壞掉。

### 3. GUI 可以打開，但沒有資料

這是正常的。`.gitignore` 已排除本機資料庫與 log，下載這份專案的人可能會從空資料開始使用。

## 專案結構

```text
ai/          AI client 與 prompt 邏輯
brands/      品牌設定與素材
core/        核心設定與流程
crawlers/    Threads 爬蟲
database/    SQLite 資料庫操作
ui/          PyQt5 GUI
run.py       專案入口
```

## 安全提醒

- 不要把自己的 `.env` 上傳到 GitHub
- 不要把真實 API key 寫進程式碼或 README
- 如果你曾經把 key 放進專案資料夾並分享過，請直接 rotate key

## 備註

這份分享版已刻意排除以下本機資料：

- `.env`
- `threads_viral_db.sqlite`
- `logs/`
- `media/`
- `temp_images/`

如果你需要一起分享示範資料，可以自行另外提供匯出的測試資料。
