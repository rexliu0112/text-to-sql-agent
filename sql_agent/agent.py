"""
Text-to-SQL Agent 核心程式。

角色分工(沿用比喻):
- Gemini 模型 = 大腦:思考、寫 SQL,但碰不到資料庫。
- ADK = 助理/指揮:把工具介紹給大腦、實際執行工具。
- 兩個工具(下面的 Python 函式)= 助理能跑腿做的事:
    get_schema:告訴大腦資料庫有哪些表、欄位(讓它寫得出正確 SQL)。
    run_sql  :把大腦寫好的 SELECT 拿到 BigQuery 執行,回傳結果。

注意:這支程式刻意「不含任何內部資訊」。
- 連線設定(專案、金鑰路徑)放在 .env(不進版控)。
- 資料庫結構放在 schema.local.md(不進版控);找不到時退回 schema.example.md(通用範例)。
"""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.cloud import bigquery
from google.oauth2 import service_account

# ── 讀取 .env 設定 ───────────────────────────────────────────────
# override=True:即使系統已有同名環境變數(例如別的 GCP 金鑰),也以本專案 .env 為準
_here = os.path.dirname(__file__)
load_dotenv(os.path.join(_here, ".env"), override=True)

_CRED_PATH = os.environ["GOOGLE_APPLICATION_CREDENTIALS"]
_BILLING_PROJECT = os.environ["BQ_PROJECT"]        # 執行/計費專案(用誰的身分與額度跑查詢)

# 要用哪個 Gemini 模型;可在 .env 用 GEMINI_MODEL 覆寫。
# 註:每個模型的免費額度分開計算,最新的 gemini-3.5-flash 免費上限很低(每天 20 次),
#     學習用建議 gemini-2.5-flash(免費額度較寬鬆)。
_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

# 花費保護:單次查詢最多允許掃描的 GB 數,超過就直接拒絕執行(避免誤掃大表爆錢)
_MAX_GB = float(os.environ.get("BQ_MAX_GB", "20"))
_MAX_BYTES_BILLED = int(_MAX_GB * (1024 ** 3))

# ── 建立 BigQuery 連線客戶端(明確指定 SA 金鑰,不依賴系統環境變數)─────
_credentials = service_account.Credentials.from_service_account_file(_CRED_PATH)
_client = bigquery.Client(project=_BILLING_PROJECT, credentials=_credentials)


# ── 載入外部檔案(優先讀 .local 版,找不到退回 .example 版)──────────
def _load_doc(local_name: str, example_name: str, missing_hint: str) -> str:
    """優先讀真實版(不進版控);找不到就退回範例版(公開)。"""
    for fname in (local_name, example_name):
        path = os.path.join(_here, fname)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return f.read()
    return missing_hint


# 資料庫結構說明
SCHEMA_DOC = _load_doc(
    "schema.local.md", "schema.example.md",
    "(找不到 schema 說明檔:請建立 sql_agent/schema.local.md)",
)

# 給大腦的工作守則(instruction):思考模式、商業定義等寫在這裡
INSTRUCTION = _load_doc(
    "prompt.local.md", "prompt.example.md",
    "你是一個資料分析助理,請先呼叫 get_schema 看懂結構,再寫 SELECT 查詢並用繁體中文回答。",
)


def get_schema() -> str:
    """回傳資料庫的結構說明(有哪些表、欄位、型別、表之間如何 JOIN)。

    在寫任何 SQL 之前,一定要先呼叫這個工具看懂結構,才不會猜錯表名或欄位名。
    """
    return SCHEMA_DOC


def run_sql(sql: str) -> dict:
    """在 BigQuery 執行一段 SELECT 查詢,回傳查詢結果。

    只允許唯讀的 SELECT / WITH 查詢;任何寫入或修改資料的語句
    (INSERT / UPDATE / DELETE / DROP / ALTER / CREATE / MERGE / TRUNCATE 等)都會被拒絕。
    SQL 請使用 BigQuery 標準 SQL,表名用反引號寫成完整的 `專案.資料集.表名`。

    Args:
        sql: 要執行的 SELECT 查詢字串。

    Returns:
        成功時回傳 {"row_count": 筆數, "rows": [每列一個 dict]};
        失敗或被拒絕時回傳 {"error": 錯誤說明}。
    """
    # 安全檢查 1:去掉頭尾空白與結尾分號,只能是單一 SELECT / WITH 開頭
    cleaned = sql.strip().rstrip(";").strip()
    lowered = cleaned.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        return {"error": "只允許 SELECT 查詢(可用 WITH 開頭的 CTE)。"}

    # 安全檢查 2:擋掉任何寫入/修改/刪除的關鍵字(唯讀紅線)
    forbidden = [
        "insert", "update", "delete", "drop", "alter", "create",
        "merge", "truncate", "grant", "replace",
    ]
    for kw in forbidden:
        # 用空白包住比對,降低誤傷欄位名的機會
        if f" {kw} " in f" {lowered} " or lowered.startswith(kw + " "):
            return {"error": f"偵測到不被允許的關鍵字「{kw}」,只能做唯讀查詢。"}

    # 安全檢查 3:設定單次查詢的最大計費位元組(超過就直接失敗,保護荷包)
    job_config = bigquery.QueryJobConfig(maximum_bytes_billed=_MAX_BYTES_BILLED)

    try:
        job = _client.query(cleaned, job_config=job_config)
        result = job.result()  # 等查詢完成
    except Exception as e:
        return {"error": f"查詢執行失敗:{type(e).__name__}: {e}"}

    # 最多回傳 100 列,避免結果過大塞爆對話
    rows = []
    for i, row in enumerate(result):
        if i >= 100:
            break
        # 把每個值轉成字串,確保能被序列化(TIMESTAMP、數字等都轉字串)
        rows.append({k: (str(v) if v is not None else None) for k, v in dict(row).items()})

    return {"row_count": len(rows), "rows": rows}


# ── 定義 root_agent(ADK 會去找這個名字)──────────────────────────
root_agent = Agent(
    name="sql_agent",
    model=_MODEL,
    description="把使用者的白話問題轉成 SQL,到 BigQuery 查詢並用白話回答。",
    instruction=INSTRUCTION,
    tools=[get_schema, run_sql],
)
