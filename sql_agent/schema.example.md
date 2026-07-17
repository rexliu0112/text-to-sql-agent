# 資料庫結構(BigQuery)— 範例版

> 這是「公開展示用」的假資料結構,用來示範這支 text-to-SQL agent 的運作方式。
> 真實專案請把自己的結構寫成同目錄的 `schema.local.md`(該檔會被 gitignore、不上傳),
> agent 啟動時會優先讀 `schema.local.md`,找不到才退回這份範例。

共 3 張表(虛構的電商情境)。SQL 表名請用反引號寫成完整的 `專案.資料集.表名`。
串接使用者與事件的共同主 key 是 user_id。「人數」通常指不重複的 user_id。

## 1. 會員表 `my-demo-project.demo_dataset.customers`
一位會員一列。
- user_id (STRING) 使用者 ID,主 key
- name (STRING) 姓名
- gender (STRING, ENUM) 性別:male / female / unknown
- age (INTEGER) 年齡
- city (STRING) 居住城市
- register_dt (TIMESTAMP) 註冊時間(UTC)
- member_level (STRING) 會員等級

## 2. 事件表 `my-demo-project.demo_dataset.events`
一個行為一列,用 event_name 區分(如 add_to_cart、purchase、page_view)。
- user_id (STRING) 使用者 ID
- event_name (STRING) 事件名稱
- created_at (TIMESTAMP) 事件發生時間(UTC)
- amount (INTEGER) 金額(purchase 事件才有)
- product_id (STRING) 商品 ID,對應商品維度表 product_id

## 3. 商品維度 `my-demo-project.demo_dataset.products`
- product_id (STRING) 商品 ID,主 key(對應事件表 product_id)
- product_name (STRING) 商品名稱
- category (STRING) 商品分類
- price (INTEGER) 售價

## 表關聯(JOIN)
- 事件表.product_id = 商品維度.product_id
- 會員表 與 事件表 以 user_id 串接

## 注意
- 所有 TIMESTAMP 欄位存的是 UTC 時間;以當地日期篩選或顯示時請自行轉時區。
