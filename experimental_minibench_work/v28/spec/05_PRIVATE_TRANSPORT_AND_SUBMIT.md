# 取消加密與直接傳輸（正式提交工程契約）

## 首選：專用私人程式庫（不改公開庫可見性）
Codex 用已授權 GitHub CLI/帳戶建立或沿用一個真正 private 的專用 repo（建議名稱 Ting-YiLin/minibench-v28-private；不得碰無關私庫）。確定擁有者、visibility、Work 真實可讀/可寫通道與正式執行器可用；這是必要設定核對，不是額外合成題試跑。無法證實 Work 能使用私人 repo 不得宣稱完整部署。若專案私人檔案可持久、可供執行器安全讀取也可用，但不能只是暫存附件。使用同一私庫的 trace、aux_pending/results、live_pending；原始答案以 JSON 明文直接傳輸，不再進 sealed_queue，無公開金鑰、無密文中轉、無 Base64 密文。若平台傳檔介面需要通用傳輸編碼，可由程式處理，不令模型生成/轉抄大段編碼字串，不是自製加密。

## 隊列與執行器
- 固定新隊列 private live_pending/forecast-{qid}-{unique}.json；每題一個新增檔案、唯一識別，完整 JSON 原始 bytes 由程式傳，若 Work 只能使用內容工具則直接交完整結構化 JSON 並回讀，禁止預覽節錄。保留 V2.7 schema_version=3、ensemble author、A–C成員、evidence_sha256、預測數值/CDF、理由、來源、時間等欄位；可以新增 trace 引用，但缺 trace 不拒絕合法預測。新提交契約明確 plain-json/transport V2.8（可用文件命名/路由區分，不破壞既有 schema）。必須通過現有 `validate_data` / `validate_v3_contract` / `make_api_payload` / 官方題目當期尺度；禁止維護第二套不一致的 CDF 實作。hash 用於完整性與來源識別，不加密。提交資料不完整/JSON不合法時，優先用同一凍結原始檔重新傳輸，且先核對無任何POST/未知結果；不得改預測或自動重送。
- 私庫內新 live workflow 僅 push 新增的 live_pending/forecast-*.json 觸發，程式從 exact event SHA/新增清單取檔，忽略 trace/aux/程式推送，concurrency 串行且 cancel-in-progress=false；不得因任一題失敗阻止下一題。程式可將已凍結公開實驗分支版本的提交/格式模組同步至私庫（精確 commit、可核對 hash），解耦 `process_one` 的解密與核心，重用現有資料驗證/資格/格式/POST/GET/理由回讀邏輯；僅新入口讀明文，不重新實作預測算法。原 sealed_queue.py 及歷史工作流程保留唯讀稽核用途，停止接受新的舊信封正式提交，切換後不再需要公開金鑰。
- 存在 in-flight 或歷史不確定 POST：先 GET 官方帳戶狀態；不以 workflow success、發現新題或紀錄缺失當作可重送證據。對新題維持 OPEN、賽事、未投、截止與兩分鐘提交保留、精確格式、來源/理由合規、單次POST，任何不確定只GET。不手動代選預測數值。成功唯一標準 `FORECAST_AND_PRIVATE_COMMENT_CONFIRMED`。若只有預測已確認但理由未確認，保留分離狀態；不自動重送預測或留言。
- 逐階段安全收據：qid/post_id/queue_path/source_sha/run_id/processed_at，parse/contract/preflight/format/post/readback/comment 狀態及固定白名單錯誤碼；post_attempted true/false/unknown（不得推測），官方確認與實際模型路由/成員。捕捉例外保留具體階段；不要只記 ValueError。私庫可保存實際資料與理由；公開回報僅脫敏收據、狀態碼，不寫原始預測、理由、證據全文、秘密。若公開收據不能同步，私庫收據仍為權威，不影響後續題。官方工作流程成功≠預測成功。

## 權限及可行替代
- 私庫秘密變數 METACULUS_TOKEN / ARENA_API_KEY / GEMINI_API_KEY 由使用者/Codex已授權私人環境設定；GitHub Secrets 存在不等於 Work 能讀原文，禁止從秘密變數介面匯出或打印秘密。若本地沒有，回傳要設定的位置及名稱；不能假稱已注入。能用同一合法私人執行器直接呼叫官方 API 並完成同樣預檢/單次POST/回讀/私人理由時，可以不使用 GitHub queue；必須是真實權限且在切換收據明確指定唯一提交者。不能用公開庫保存明文當備援、不能回到新加密信封、不能假稱成功。若全部合法提交通道都不可用，研究、外掛及紀錄照常可行者繼續，僅該題提交標 BLOCKED_SUBMIT_TRANSPORT。部署狀態區分 code deployed / private repo configured / Work access verified / credentials configured / live confirmed。不得以缺採證作為停止正式排程理由。
