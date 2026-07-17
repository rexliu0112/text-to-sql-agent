# CLAUDE.md — Text-to-SQL Agent 專案

> 這份檔案給 Claude Code 讀,讓你一打開就懂整個專案的背景、目標與慣例。
> 使用者是 AI agent 的新手,請用白話解釋、一步一步帶,不要跳步驟。
>
> 注意:這個 repo 是**公開**的。真實的內部資訊(GCP 專案 ID、dataset、表名、資料庫結構)
> 一律不寫進本檔或任何會上傳的檔案,而是放在 gitignore 的
> `sql_agent/.env` 與 `sql_agent/schema.local.md`(以及 Claude 的專案記憶)。

## 使用者背景(很重要,請遵守)

- 使用者第一次做 AI agent,把他當「完全沒碰過 AI」的新手對待。
- 每次要動手前,先用白話說明「這步在做什麼、為什麼」,再動手。
- 一次只推進一小步,做完等使用者確認再繼續,不要一口氣改一大堆檔案。
- 使用繁體中文溝通。程式碼註解也用繁體中文。
- 使用者的開發環境是 WSL(Linux),不是原生 Windows。所有指令請給 Linux/bash 版本。

## 專案目標

打造一支「Text-to-SQL」的 AI agent:使用者用白話問問題,
agent 自動產生對應的 SQL 查詢、到資料庫執行、再把結果用白話講回來。

這是學習專案,重點是「跑得起來、看得懂原理」,不是上線產品。

## 技術選型(已確定,不要擅自更換)

- **框架**:Google ADK(Agent Development Kit),Python 版。ADK 2.x。
- **模型後端**:Gemini,透過 Google AI Studio 的免費 API key(不是 Vertex AI)。
  用 `gemini-flash-latest`,免費、速度快、對學習夠用。
- **資料庫**:GCP 上的 **BigQuery**。透過 `google-cloud-bigquery` 套件連線。
  - 認證:用 service account 金鑰檔(放在 `config/`,已 gitignore,絕不上傳)。
  - BigQuery 階層是「專案 → dataset → table」;查詢時表名要寫成
    `` `專案.dataset.table` ``(反引號包住)。
  - 有兩種專案角色:**執行/計費專案**(用哪個身分與額度跑查詢)和**資料所在專案**
    (dataset/table 實際住哪),兩者可以不同(跨專案讀取)。實際值見 `.env` 與 `schema.local.md`。
- **開發環境**:WSL + Python 3.10+ + venv 虛擬環境。
- **一起開發的工具**:VS Code + Claude Code 擴充套件(必須透過 Remote-WSL 進到 WSL 環境)。

## 核心運作原理(給後續對話參考)

整個資料流:
使用者提問 → ADK Agent(指揮中心)→ 工具 get_schema(先看資料庫結構)
→ Gemini 模型(依結構寫出 SQL)→ 工具 run_sql(執行查詢)→ BigQuery(GCP)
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
5. `.env` 放金鑰與連線設定,`schema.local.md` 放資料庫結構,都不寫死在程式裡(安全 + 方便更換)。

## 專案結構

```
text2sql-agent/           ← 專案根目錄
├── venv/                 ← Python 虛擬環境(自動產生,不進版控)
├── config/               ← GCP service account 金鑰(gitignore,不上傳)
└── sql_agent/            ← agent 的家(ADK 要求 agent 放在獨立子資料夾)
    ├── __init__.py       ← 內容:from . import agent
    ├── agent.py          ← 核心程式:root_agent + 兩個工具(不含任何內部資訊)
    ├── .env              ← 金鑰與連線設定(gitignore);範本見 .env.example
    ├── .env.example      ← 設定範本(公開,佔位符)
    ├── schema.local.md   ← 真實資料庫結構(gitignore,不上傳)
    └── schema.example.md ← 範例資料庫結構(公開,通用假資料)
```

> 另有 `requirements/`、`pre_result/` 等內部文件夾與 `probe_*.py` 探測腳本,皆已 gitignore、只留本機。

## 版控

- **GitHub**:repo `git@github.com:rexliu0112/text-to-sql-agent.git`(SSH),預設分支 `main`。
- **這是公開 repo**:任何內部資訊都不能上傳。`.gitignore` 已忽略 `.env`、`config/`、
  `schema.local.md`、`requirements/`、`pre_result/`、`probe_*.py`、`venv/`、`.adk/`、`*.db` 等。
- `agent.py` 刻意寫成通用程式:結構從 `schema.local.md` 讀(沒有就退回 `schema.example.md`),
  連線設定從 `.env` 讀。所以公開的程式碼看不出是哪家公司的什麼資料。

## 環境設定

`.env` 內容範本見 `sql_agent/.env.example`。要點:
- `GOOGLE_GENAI_USE_VERTEXAI=FALSE`、`GOOGLE_API_KEY=<AI Studio 金鑰>`
- `GOOGLE_APPLICATION_CREDENTIALS=config/<sa 金鑰>.json`
- `BQ_PROJECT=<執行/計費專案 id>`、`BQ_MAX_GB=20`(單次查詢掃描上限,保護荷包)

資料庫實際結構寫在 `sql_agent/schema.local.md`(不進版控)。

## 安全紅線(務必遵守)

- `run_sql` 工具只允許執行 SELECT,必須擋掉任何 INSERT/UPDATE/DELETE/DROP 等寫入或刪除操作。
- 不要把 `.env`、金鑰內容、或任何內部資料結構寫進會被分享或上傳的地方。
- 產生的 SQL 若有疑慮,寧可保守,不要對資料庫做出不可逆的動作。

## 常用指令

```bash
# 進入專案並啟動虛擬環境(每次開新終端機都要做)
cd /mnt/d/text2sql-agent && source venv/bin/activate

# 安裝套件
pip install google-adk google-cloud-bigquery

# 啟動 agent 的網頁除錯介面(在 sql_agent 的上一層執行)
adk web
# 然後瀏覽器開 http://localhost:8000,左上角選 sql_agent

# 命令列互動模式
adk run sql_agent
```

## 目前進度

- [x] 討論並確定技術選型
- [x] 理解核心觀念(agent / 工具 / 模型分工)
- [x] 建立專案資料夾、接上 GitHub、加入 `.gitignore`(2026-07-06)
- [x] 資料庫從本機 MySQL 改為 GCP BigQuery、機密與內部文件納入 gitignore(2026-07-17)
- [x] 安裝環境(venv + google-adk 2.5.0 + google-cloud-bigquery 3.42.2)(2026-07-17)
- [x] 取得並填入 Gemini API key、用 SA 金鑰接上 BigQuery 驗證成功(2026-07-17)
- [x] 確定核心表的正確來源與 join 關係(依內部資料字典 + 探測驗證)(2026-07-17)
- [x] 建立 sql_agent(agent.py + get_schema + run_sql 只准 SELECT + instruction),adk web 測試成功(2026-07-17)
- [x] 把內部資訊抽離到 gitignore 檔案,讓 repo 可公開/可 demo(2026-07-17)
- [ ] 用內部問題清單逐題測試、觀察 agent 表現(不用答案預先優化)← **下一步**
- [ ] 依測試結果調整 instruction / schema
- [ ] (進階)查詢結果視覺化 / 上線部署

> 接手時,請先確認使用者環境裝到哪一步,從未完成的第一項開始,一步一步帶。
> 目前狀態:第一版 agent 已能連 BigQuery 查詢並回答;內部資訊已抽離,repo 可安全公開。
