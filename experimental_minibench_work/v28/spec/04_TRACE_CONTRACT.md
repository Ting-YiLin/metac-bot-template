# 任務二：非阻塞逐步可觀測性（Observability）

## 核心：邊研究邊記錄，而非最後一次寫摘要
在每次工具呼叫及每個模型階段完成時立即寫入其可查驗輸出。研究、原始資料、搜尋結果摘要、理由、計算與預測值為研究資產；不要求模型內部隱藏推理逐字稿。不因採證寫入失敗卡住主線，不為補紀錄重跑已完成的研究。每次實際失敗也留狀態。事件一旦保存不可覆蓋；修正用新事件引用原 event_id，避免事後修改證據。

## 存放位置與命名（建議實作，可依執行器調整）
專用私人 GitHub repo 的 trace/{run_id}/{question_id}/{event_id}.json；原始工具輸出/研究資料如較大，private blobs/同一題專用檔案，事件引用相對路徑＋SHA256；private forecast/{run_id}/{question_id}/A.json 至 G.json（不適用/失敗要標示）、evidence.json。每題/每事件唯一ID；不得覆蓋其他輪或其他題。題目尚未結算的全文留私人存取；公開收據只許安全元資料。

## 每題規劃事件（18個邏輯步驟，不等同搜尋請求數）
PLAN 1；SEARCH-A1/A2/A3、B1/B2/B3、C1/C2/C3、D1/D2（11輪）；MODEL-A/B/C（3個成員）；FUSION-D（1）；RESEARCH-F（1）；SUBMIT（1）。另有每次實際工具呼叫、每個平台 P1/P2/P3 嘗試、模型 retry、資料寫入、E/G比較、F補搜、官方GET與私人留言回讀等子事件，數量依實況，不設假想固定12次工具呼叫。1+11=12研究步驟，並非12次搜尋。四路是四條研究路徑，不保證四個獨立模型實例。實際工具呼叫計數應優先用原生工具收據；無收據時標自報/未核證。

## 事件欄位（見 TRACE_EVENT.schema.json）
run_id、question_id、post_id、event_id、parent_event_id、stage、round_id、attempt、started_at_utc、ended_at_utc、requested_model、actual_model、effort、attestation、status、input/output（可用私人文件引用）、tool_name、tool_call_id、query、來源網址/擷取時間/來源更新時間、原始資料或可查驗摘錄、資料新增量/重複量（能算才填）、結論與缺口、錯誤代碼。search 逐次記每個實際查詢、回傳結果、讀取頁面及新證據；D逐平台逐路徑記錄，包括無命中。模型原始答案（結構化數值/分位數、理由、支持證據、最強反例）與模型實際輸出元資料、API HTTP狀態/returned model/usage/request ID（若提供）、重試起迄/原因。不要記API密鑰、授權header或完整私人內部推理。

## 持久化策略（不阻斷）
先在可用私人工作區生成事件檔；立即嘗試直接將文件傳至私人 repo 或既有經驗證私人持久空間；可用程式直接傳完整 bytes 並回讀 hash（避免模型轉抄、預覽、省略、截斷）。模型文字輸出是原始研究結果，可直接作 JSON；密文或長檔絕不能手工重構。單次保存有短時限（建議5秒連線/15秒整體，非額外研究等待），失敗留在本輪私有暫存，下一階段自然機會批次補傳一次；不要等待所有保存結果才分析或提交。若沒有可用持久空間，至少在工作模式私人結果留下可查驗的分階段摘要、缺失及工具證據；當輪末嘗試一次批次回收。對實際無法保存的事件標 NOT_PERSISTED，不冒稱成功。
保存狀態（獨立於工作狀態）：PERSISTED_VERIFIED / WRITTEN_UNVERIFIED / BUFFERED / WRITE_FAILED / NOT_PERSISTED。任務狀態：STARTED / SUCCESS / PARTIAL / FAILED / SKIPPED / NOT_RUN / UNKNOWN；模型核證：RUNTIME_RECEIPT_CONFIRMED / MODEL_ID_NOT_ATTESTED。每次寫入嘗試留時間、目標、hash、錯誤類別；若寫入失敗連錯誤都不能持久化，在私人回報中明示。無法確認的階段不能倒填成功。每題末生成 manifest（事件索引），保留已存/缺失列表、各路邏輯輪完成率、實際工具呼叫、實際模型呼叫、實際保存率。索引生成失敗也不阻塞。

## 防止採證改變研究
不得因紀錄失敗取消合法預測、改動模型數字、排除有效成員、額外搜尋或放棄後續題。提交隊列自身必須是完整合法原始資料且可送達正式執行器（這不是採證關卡）；若只記錄失敗但提交資料本身有效，照常投。正式回讀安全機制保持。未結算原始數值、理由、證據全文不得進公開庫、公開工作流程日誌及聊天公開回報。只有使用者私人回收資料可讀明文。
