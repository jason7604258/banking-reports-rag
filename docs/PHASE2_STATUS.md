# 第二階段進度

兩年樣本涵蓋三個 PDF 頁面中的七個段落。關鍵字搜尋可指定一個年度及業務範圍，跨年比較與生成回答仍待開發。

## 你選的三題

DEV-001、DEV-002、DEV-003 仍是優先展示題。另已核對 DEV-006 的年報原文，其他六題待核對。選題紀錄放在 `evaluation/demo_priorities.json`，不會納入搜尋語料。

## 2024 與 2025 年合併樣本

在 2024 年報 PDF 第 62 頁（印刷第 60 頁）中欄，營運長的說明提及 LLM Suite 已向全球超過 20 萬名同事推出，並在受控環境中保護客戶和公司資料。這段證據屬於集團層級 `group`，無法據此判定英國員工的實際使用人數。

`data/two_year_additions.json` 記錄這段原文的起迄短語、頁碼、地區與業務範圍。對照 PDF 版面後，只在這段接回換行拆開的 environment 和 enterprise。測試還會核對推廣規模與資料保護兩個重點。

```bash
python scripts/prepare_pilot_chunks.py --two-year
python scripts/keyword_search.py "LLM Suite" --year 2024 --two-year
python scripts/filter_chunks.py --year 2024 --scope group --two-year
```

新版 `phase2-pilot-v2` 存在 `data/processed/phase2_two_year/`。它直接從兩份 PDF 建立段落，沿用原有六段的界線和文字，另加 `group-llm-suite`。段落名稱沿用，chunk ID 包含版本，因此新版會重建註腳連結。原始樣本可獨立重跑。

DEV-006 從查無結果變為找到第 62 頁，DEV-002 首筆仍是 2025 年 PDF 第 57 頁的 Chase UK 銀行資料。2024 年目前只有一段可供檢索，尚不足以判斷多段競爭時的排序品質。

## 原始 2025 年樣本

從 2025 年報 PDF 第 57、59 頁（已視覺核對的紙面第 55、57 頁），建立六個來源段落：

| 來源段落 ID | 內容 | 業務範圍 |
| --- | --- | --- |
| icb-platform | 國際數位業務與歐洲擴張平台 | ICB |
| ccb-icb-strategies | CCB 與 ICB 的不同策略及關係 | mixed |
| chase-uk-bank-metrics | Chase UK 的銀行客戶數與帳戶餘額 | Chase_UK |
| personal-investing | Personal Investing 的投資客戶數與資產 | JPM_Personal_Investing |
| icb-germany-plan | 原文中的德國擴張計畫 | ICB / Germany |
| icb-financial-reporting-note | 註腳 10 的 Corporate 列報說明 | ICB_reporting |

保留 Personal Investing 與德國計畫，是為了保留相鄰但不同範圍的來源，避免只挑選三題的答案文字。這六段只涵蓋人工選定的部分文字，沒有涵蓋兩頁所有內容。

程式直接讀取來源 PDF，核對 SHA-256，使用固定的 pypdf 6.10.0 版本。段落邊界、業務標籤、紙面頁碼及少量排版斷字修復，都是明列在 `data/pilot_passage_annotations.json` 的人工核對設定；**目前沒有宣稱可自動辨識所有年報章節或業務範圍**。

輸出會保留：原始頁文字與雜湊、原始段落與字元位置、清理後文字、已套用的修復、來源文件指紋與網址、報告年度、PDF 與紙面頁碼、章節和業務範圍。原始位置以固定版本抽取文字的 Unicode 字元為單位，不是 PDF 位元組位置；chunk 的清理後字元位置另以完整 clean passage 為基準。

註腳 10 使用「文件＋信件＋註腳號碼」連結，連回另一頁的獨立註腳段落，不把整份年報的所有註腳 10 混成同一個。來源中的德國擴張敘述保留為當時的未來計畫，沒有轉成已發生事實。未確認的 PDF 發布日期仍為空值。

切段支援可調整的字數上限與重疊，預設 180 個英文空白分詞、重疊 30；這不是 LLM token 數。本次六段都短於上限，所以產生六個 chunk。長段落切分另外有測試，但本次實際來源沒有用到重疊。

## 重建原始樣本

在專案資料夾、已完成第一階段下載及虛擬環境後執行：

```bash
source .venv/bin/activate
python scripts/prepare_pilot_chunks.py
python -m unittest discover -s tests -v
```

產物在 `data/processed/phase2_pilot/`：

- `raw_pages.jsonl`：兩頁原始抽取與版本資訊。
- `passages.jsonl`：六個清理後來源段落、原文與修復紀錄。
- `chunks.jsonl`：六個可供後續索引的段落及來源標籤。
- `summary.json`：實際處理範圍與限制。

上述 PDF、抽取全文及生成資料均維持 Git 忽略。程式不讀取 `evaluation/`、開發答案或舊的生成文字；測試另以無效評估檔與哨兵文字確認這點。

## 尚未完成

1. 處理更多代表性頁面，尤其 2025 PDF 第 54 頁的圖表重複、隱藏製作文字及跨欄閱讀順序。
2. 比較抽取方式，將本次人工核對的規則推廣為可抽樣驗證的流程；擴大到兩年所選主題語料。
3. 補足更多段落的章節、業務及頁碼標籤，檢查跨頁斷句與註腳。
4. 測試適合硬體的 embedding／回答模型，建立向量索引、檢索與附引用的第一版問答。
5. 建立保留測試集及後續的搜尋比較、API、介面與工程收尾。

兩版結果可用命令列查詢，詳細對照見[檢索紀錄](../evaluation/phase1_retrieval_notes.md)。目前尚無向量庫、線上服務或獨立測試集成績。
