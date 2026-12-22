# 碗碗俠 BOWL HERO 官網

網址：https://bowlhero.ordersome.com.tw/
台中個人熱炒，漢口路一段 2–6 號，2027 年 1 月 10 日試營運開幕。

這是一個靜態網站：`build.py` 讀 `data/` 裡的 JSON 和 Markdown，產生 `docs/`，再由 GitHub Pages（main 分支的 `/docs`）發布。
DNS 設在 Cloudflare：`bowlhero` 的 CNAME 指到 `ordersome.github.io`，代理要關掉（DNS only）。

## 首頁架構（一頁式六段）

參考大米先生官網（csc100.com），把他各分頁的內容合成一頁：大圖輪播 → 關於＋三個數字 → 菜單（按鈕切換分類）→ 怎麼點 → 門市與地址 → 最新消息＋LINE。每段最多一兩句話，長文案留給社群貼文。

菜單併進首頁，`/menu/` 只留一頁自動跳到 `/#menu`，貼過的舊連結不會失效。

首頁菜單後面有一段「大菜手作」（3 支影片），完整的在 `/recipes/`：8 支在家做的教學影片，加上 LINE 的私房食譜清單。

## 大菜手作與食譜（`/recipes/`）

- **影片**：`data/videos.json`。來點什麼 IG 的教學 Reels，一道店裡的菜放一支，`reel` 是 IG 網址 `/reel/` 後面那段，`dish` 是店裡對應的菜（menu.json 代碼，用它的棚拍照當「店裡這碗」）。前三支會上首頁。影片下面一定要有「居家版跟碗碗俠版還是有些微不同喲」（阿寧原話，字不能改）。
- **食譜清單**：`data/recipes.json` 不要手改，從 LINE 食譜機器人抄過來：`python3 tools/sync_recipes.py`，再 build。官網只放菜名和介紹句（阿寧 12/22 選「只列菜名，全部導去 LINE」），完整食材和步驟只在 LINE；這個 repo 是公開的，不要把完整食譜放進來。
- 點菜名會開 `https://line.me/R/oaMessage/@032ijxjw/?菜名`：LINE 打開時菜名已經打好，送出去機器人就回那道食譜。

## 改內容、重建

```bash
python3 build.py        # 重新產生 docs/
cd docs && python3 -m http.server 8765   # 本機預覽 http://127.0.0.1:8765/
git add -A && git commit -m "..." && git push   # 推上去，一兩分鐘後網站就會更新
```

| 要改什麼 | 改哪個檔 |
|---|---|
| 店名、地址、營業時間、LINE、社群連結 | `data/site.json`（店名、地址、電話要跟 Google 商家檔案一字不差） |
| 菜單（31 道，不寫價格） | `data/menu.json`；「招牌」那一類是 `home_picks`，要挑有照片的菜 |
| 首頁大圖輪播 | `build.py` 的 `SLIDES` |
| 大菜手作影片、LINE 食譜清單 | `data/videos.json`；`tools/sync_recipes.py`（見上面「大菜手作與食譜」） |
| 菜單照片 | `tools/prep_dishes.py`（從定版棚拍照裁切）；沒照片的菜會自動排成文字，放在照片下面 |
| 首頁「最新消息」的本月新菜 | `data/monthly.json` |
| 新菜介紹頁 `/news/…/`（標題「本月新菜：菜名｜碗碗俠」） | `data/news/*.md` |
| 樣式、互動 | `assets/style.css`、`assets/app.js` |
| 菜品照、圓章、招牌字 | `tools/prep_images.py`（從 iCloud 的碗碗俠資料夾找原圖、裁切） |
| 分享預覽圖 og.png | `tools/og.html`，用 Chrome headless 截圖（指令寫在下面）；字是柑仔蜜，要在裝了字型的 Mac 上截。改地點或開幕日時，圖上的字要一起改 |
| 大標題的字（柑仔蜜） | `build.py` 裡的 `kt("h2", "標題")`，見下面「柑仔蜜標題圖」 |

## 每月新菜（跟新菜發文一起做）

對外一律寫「每月」：阿寧 12/22 定「寫每月換」，不寫每週、週週、本週。原本的 `data/weekly.json` 改名成 `data/monthly.json`，還有舊檔在的話 build 會停下來提醒。

阿寧或店長給菜名、一句介紹、實拍照之後：

1. 照片裁成 800×1000，放到 `assets/img/news/`。
2. 新增 `data/news/2027-01-12-菜名.md`：

   ```markdown
   ---
   dish: 菜名
   date: 2027-01-12
   summary: 一句話介紹（會變成搜尋結果的描述）
   image: 2027-01-12.jpg
   image_alt: 照片裡是什麼
   ---
   第一段介紹。

   第二段介紹。
   ```

3. 改 `data/monthly.json`：`month` 填月份（例如 `2027年2月`），`dishes` 放這個月新菜的 `{"name": "...", "desc": "..."}`，`news` 填上一步的檔名（不含 `.md`）。
4. 如果新菜要長期上菜單，也把它加進 `data/menu.json` 對應的區。
5. `python3 build.py`，推上去。sitemap.xml 和 llms.txt 會自動加上新頁。

文案照正本 `~/Projects/wanwanxia-post/文案風格.md`（品牌色、字體、菜品照分類也在裡面）：不寫價格；「現炒」只用在 U1–U6 這六道；全文不准出現「扛」；不寫尷尬。U 六道在素材包裡有些是外送限定、午後限定（統籌總表衝突 10、待決 18），定案前官網菜單照現在的寫法，定了再改 `data/menu.json`。

## 柑仔蜜標題圖
大標題（輪播大字、區塊標題、三個數字、怎麼點的步驟）用柑仔蜜 jf-kamabit。柑仔蜜是付費字型，授權只能裝兩台、不能分享，**字型檔不能放進這個公開 repo 或網站**。

做法：`python3 build.py` 時用這台 Mac 的 `~/Library/Fonts/jf-kamabit-1.0.otf` 把標題排成 PNG，放在 `assets/img/type/`。頁面放圖，旁邊放一段隱藏文字，給 Google 和讀屏軟體讀；沒用到的舊圖建置時會自動刪掉。

- 改標題：直接改 `build.py` 裡 `kt(...)` 的文字，重建就會出新圖。綠底上的標題要加 `color="white"` 或 `color="gold"`。
- 柑仔蜜缺「・」。缺字的標題會自動退回一般文字。
- 換到沒有柑仔蜜的電腦：出過的圖照用，新標題退回一般文字。
- 菜名、內文不用柑仔蜜，維持系統黑體。

## 其他

- og.png：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --window-size=1200,630 --screenshot=assets/img/og.png "file://$PWD/tools/og.html"`
- 每頁都有自己的 title、description、og、canonical；首頁有 Restaurant JSON-LD，裡面的 hasMenu 列出全部菜色。
- `docs/CNAME` 是 build.py 寫的，不要刪，刪了 GitHub Pages 的自訂網域就會不見。
