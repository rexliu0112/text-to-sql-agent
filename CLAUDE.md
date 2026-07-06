# CLAUDE.md — Text-to-SQL Agent 專案

> 這份檔案給 Claude Code 讀,讓你一打開就懂整個專案的背景、目標與慣例。
> 使用者是 AI agent 的新手,請用白話解釋、一步一步帶,不要跳步驟。

## 使用者背景(很重要,請遵守)

- 使用者第一次做 AI agent,把他當「完全沒碰過 AI」的新手對待。
- 每次要動手前,先用白話說明「這步在做什麼、為什麼」,再動手。
- 一次只推進一小步,做完等使用者確認再繼續,不要一口氣改一大堆檔案。
- 使用繁體中文溝通。程式碼註解也用繁體中文。
- 使用者的開發環境是 WSL(Linux),不是原生 Windows。所有指令請給 Linux/bash 版本。

## 專案目標

打造一支「Text-to-SQL」的 AI agent:使用者用白話問問題(例如「Taipei 的客戶有誰?」),
agent 自動產生對應的 SQL 查詢、到資料庫執行、再把結果用白話講回來。

這是學習專案,重點是「跑得起來、看得懂原理」,不是上線產品。

## 技術選型(已確定,不要擅自更換)

- **框架**:Google ADK(Agent Development Kit),Python 版。ADK 2.0(2026 年 5 月 GA)。
- **模型後端**:Gemini,透過 Google AI Studio 的免費 API key(不是 Vertex AI)。
  用 `gemini-flash-latest`,免費、速度快、對學習夠用。
- **資料庫**:本機 MySQL。透過 SQLAlchemy + pymysql 連線。
- **開發環境**:WSL + Python 3.10+ + venv 虛擬環境。
- **一起開發的工具**:VS Code + Claude Code 擴充套件(必須透過 Remote-WSL 進到 WSL 環境)。

## 核心運作原理(給後續對話參考)

整個資料流:
使用者提問 → ADK Agent(指揮中心)→ 工具 get_schema(先看資料庫結構)
→ Gemini 模型(依結構寫出 SQL)→ 工具 run_sql(執行查詢)→ MySQL
→ 結果回傳 → Gemini 翻成白話 → 回答使用者

三個角色分工,請在解釋時沿用這個比喻:
- **Gemini 模型 = 大腦**:負責思考、寫 SQL,但碰不到資料庫,也不會自己執行工具。
- **ADK = 助理/指揮**:把工具「介紹」給大腦、實際去執行工具、管理流程與對話狀態。
- **工具(Python 函式)= 助理能跑腿做的事**:查結構、執行 SQL。

關鍵觀念(使用者已理解,不用重講,但別講錯):
1. 大腦不會自己執行工具,它只會「說出想用哪個工具」,真正執行的是 ADK。
2. 工具函式的 docstring(說明文字)是大腦判斷「何時該用這個工具」的依據,一定要寫清楚。
3. `get_schema` 這一步是 text-to-SQL 成敗核心——不先讀結構,大腦會猜錯欄位名導致查詢失敗。
4. `instruction` 是給大腦的工作守則,要調整 agent 行為就改這裡。
5. `.env` 放金鑰與資料庫連線,不寫死在程式裡(安全 + 方便更換)。

## 專案結構

```
text2sql-agent/           ← 專案根目錄
├── venv/                 ← Python 虛擬環境(自動產生)
└── sql_agent/            ← agent 的家(ADK 要求 agent 放在獨立子資料夾)
    ├── __init__.py       ← 內容:from . import agent
    ├── agent.py          ← 核心程式:定義 root_agent、兩個工具
    └── .env              ← GOOGLE_API_KEY、DB_URL 等機密設定
```

## 專案實際位置與版控(2026-07-06 設定)

- **專案實際路徑**:放在 Windows 磁碟 `D:\text2sql-agent`。
  - 在 WSL 裡的路徑是 `/mnt/d/text2sql-agent`(開發都在 WSL 進行)。
  - Claude Code 若透過 Windows 呼叫,操作時走 `/mnt/d/text2sql-agent`。
- **GitHub**:已接上使用者的 repo `git@github.com:rexliu0112/text-to-sql-agent.git`(SSH,金鑰已設好可直接 push)。預設分支 `main`。
- **已建立 `.gitignore`**:忽略 `.env`、`venv/`、`__pycache__/` 等,確保機密與虛擬環境不進版控。

## 環境設定備忘

`.env` 檔內容範本:
```
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=<使用者的 AI Studio 金鑰>
DB_URL=mysql+pymysql://agent:agentpass@localhost/shop
```

練習用資料庫(已建立):資料庫名 `shop`,帳號 `agent`/密碼 `agentpass`,
有兩張表:`customers`(id, name, city)、`orders`(id, customer_id, amount, created_at)。

## 安全紅線(務必遵守)

- `run_sql` 工具只允許執行 SELECT,必須擋掉任何 INSERT/UPDATE/DELETE/DROP 等寫入或刪除操作。
- 不要把 `.env` 或任何金鑰內容寫進會被分享或上傳的地方。
- 產生的 SQL 若有疑慮,寧可保守,不要對資料庫做出不可逆的動作。

## 常用指令

```bash
# 進入專案並啟動虛擬環境(每次開新終端機都要做)
cd /mnt/d/text2sql-agent && source venv/bin/activate

# 安裝套件
pip install google-adk pymysql sqlalchemy

# 確認 MySQL 有在跑
sudo service mysql start

# 啟動 agent 的網頁除錯介面(在 sql_agent 的上一層執行)
adk web
# 然後瀏覽器開 http://localhost:8000,左上角選 sql_agent

# 命令列互動模式
adk run sql_agent
```

## 目前進度

- [x] 討論並確定技術選型
- [x] 理解核心觀念(agent / 工具 / 模型分工)
- [x] 建立專案資料夾 `D:\text2sql-agent`、接上 GitHub、加入 `.gitignore`(2026-07-06)
- [ ] 安裝環境(在 `D:\text2sql-agent` 建 venv、裝 google-adk 等套件)← **下一步從這裡開始**
- [ ] 建立專案結構與三個檔案(sql_agent/__init__.py、agent.py、.env)
- [ ] 取得並填入 Gemini API key
- [ ] 建立 MySQL 練習資料庫
- [ ] 用 adk web 跑起第一版並測試
- [ ] (進階)換 PostgreSQL / 查詢結果視覺化 / 上線部署

> 接手時,請先確認使用者環境裝到哪一步,從未完成的第一項開始,一步一步帶。
> 目前狀態:專案骨架與版控已就緒(空專案,只有 CLAUDE.md 與 .gitignore),
> 下一步是在 `/mnt/d/text2sql-agent` 建立 venv 並安裝套件。
