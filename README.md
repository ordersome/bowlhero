# 碗碗俠 BOWL HERO 官網

網址：https://bowlhero.ordersome.com.tw/
台中個人熱炒，漢口路一段 2–6 號，2027 年 1 月 10 日試營運開幕。

這是一個靜態網站：`build.py` 讀 `data/` 裡的 JSON 和 Markdown，產生 `docs/`，再由 GitHub Pages（main 分支的 `/docs`）發布。
DNS 設在 Cloudflare：`bowlhero` 的 CNAME 指到 `ordersome.github.io`，代理要關掉（DNS only）。

## 改內容、重建

```bash
python3 build.py        # 重新產生 docs/
cd docs && python3 -m http.server 8765   # 本機預覽 http://127.0.0.1:8765/
git add -A && git commit -m "..." && git push   # 推上去，一兩分鐘後網站就會更新
```

| 要改什麼 | 改哪個檔 |
|---|---|
| 店名、地址、營業時間、LINE、社群連結 | `data/site.json`（店名、地址、電話要跟 Google 商家檔案一字不差） |
| 菜單（31 道，不寫價格） | `data/menu.json` |
| 首頁「本週菜色」 | `data/weekly.json` |
| 每週新菜介紹頁 `/news/…/` | `data/news/*.md` |
| 樣式、互動 | `assets/style.css`、`assets/app.js` |
| 菜品照、圓章、招牌字 | `tools/prep_images.py`（從 iCloud 的碗碗俠資料夾找原圖、裁切） |
| 分享預覽圖 og.png | `tools/og.html`，用 Chrome headless 截圖（指令寫在下面）；字是柑仔蜜，要在裝了字型的 Mac 上截。改地點或開幕日時，圖上的字要一起改 |
| 大標題的字（柑仔蜜） | `build.py` 裡的 `kt("h2", "標題")`，見下面「柑仔蜜標題圖」 |

## 每週新菜（跟每週發文一起做）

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

3. 改 `data/weekly.json`：`week` 填那週星期一的日期，`dishes` 放這週新菜的 `{"name": "...", "desc": "..."}`，`news` 填上一步的檔名（不含 `.md`）。
4. 如果新菜要長期上菜單，也把它加進 `data/menu.json` 對應的區。
5. `python3 build.py`，推上去。sitemap.xml 和 llms.txt 會自動加上新頁。

文案照正本 `~/Projects/wanwanxia-post/文案風格.md`（品牌色、字體、菜品照分類也在裡面）：不寫價格；「現炒」只用在 U1–U6 這六道；全文不准出現「扛」；不寫尷尬。U 六道在素材包裡有些是外送限定、午後限定（統籌總表衝突 10、待決 18），定案前官網菜單照現在的寫法，定了再改 `data/menu.json`。

## 柑仔蜜標題圖
大標題（首頁主標、區塊標題、兩種菜名、走進碗碗俠的步驟、頁尾那句）用柑仔蜜 jf-kamabit。柑仔蜜是付費字型，授權只能裝兩台、不能分享，**字型檔不能放進這個公開 repo 或網站**。

做法：`python3 build.py` 時用這台 Mac 的 `~/Library/Fonts/jf-kamabit-1.0.otf` 把標題排成 PNG，放在 `assets/img/type/`。頁面放圖，旁邊放一段隱藏文字，給 Google 和讀屏軟體讀；沒用到的舊圖建置時會自動刪掉。

- 改標題：直接改 `build.py` 裡 `kt(...)` 的文字，重建就會出新圖。綠底上的標題要加 `color="paper"` 出白字。
- 柑仔蜜缺「・」。缺字的標題會自動退回一般文字。
- 換到沒有柑仔蜜的電腦：出過的圖照用，新標題退回一般文字。
- 菜名、內文、勾選單不用柑仔蜜，維持系統黑體。

## 其他

- og.png：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --window-size=1200,630 --screenshot=assets/img/og.png "file://$PWD/tools/og.html"`
- 每頁都有自己的 title、description、og、canonical；首頁和菜單頁有 Restaurant JSON-LD，菜單頁另外有 hasMenu。
- `docs/CNAME` 是 build.py 寫的，不要刪，刪了 GitHub Pages 的自訂網域就會不見。
