"""碗碗俠官網 bowlhero.ordersome.com.tw 的建置腳本。

讀 data/*.json 和 data/news/*.md，輸出靜態網站到 docs/（GitHub Pages 從 main 分支的 /docs 發布）。
用法：python3 build.py
"""
import datetime as dt
import html
import json
from urllib.parse import quote
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "docs"
SITE = json.loads((DATA / "site.json").read_text("utf-8"))
MENU = json.loads((DATA / "menu.json").read_text("utf-8"))
RECIPES = json.loads((DATA / "recipes.json").read_text("utf-8"))
VIDEOS = json.loads((DATA / "videos.json").read_text("utf-8"))["videos"]
HOME_NOTE = "居家版跟碗碗俠版還是有些微不同喲"  # 阿寧 12/20 原話，在家做的跟店裡的菜一起出現就要放，字不能改
MONTHLY = json.loads((DATA / "monthly.json").read_text("utf-8"))
assert not (DATA / "weekly.json").exists(), "data/weekly.json 已改名 data/monthly.json（阿寧 12/22：新菜改寫每月），內容請搬過去"
URL = SITE["url"].rstrip("/")
TODAY = dt.date.today().isoformat()
VER = dt.datetime.now().strftime("%Y%m%d%H%M")
E = html.escape


def items_by_code():
    out = {}
    for sec in MENU["sections"]:
        for it in sec["items"]:
            out[it["code"]] = dict(it, kind=sec["kind"], section=sec["name"])
    return out


ITEMS = items_by_code()
# 道數只算頁面上看得到的（有照片的）菜（阿寧 12/22：數字改成跟菜單看得到的一致）；補了照片就會自動變多
_shown = lambda kind: sum(1 for s in MENU["sections"] if s["kind"] == kind for i in s["items"]
                          if (ROOT / "assets" / "img" / "menu" / f"{i['code']}.jpg").exists())
N_FRESH = _shown("fresh")
N_BOWL = _shown("bowl")
FRESH_ZH = "零一二三四五六七八九十"[N_FRESH] + "道" if N_FRESH <= 10 else f"{N_FRESH}道"


# ---------- 柑仔蜜標題圖 ----------
# 柑仔蜜（jf-kamabit）是付費字型，授權不能公開分享，所以字型檔不上網站：
# 建置時在這台 Mac 用字型排成 PNG，頁面放圖，旁邊留隱藏文字給 Google 和讀屏軟體。
# 換到沒有字型的電腦建置：已經出過的圖照用，新的字就退回一般文字。
# 文字裡用 {…} 包起來的字換成強調色（例如「白飯{吃到飽}」的吃到飽是紅字），跟 IG 圖卡一樣。

FONT = Path.home() / "Library/Fonts/jf-kamabit-1.0.otf"
TYPE_DIR = ROOT / "assets" / "img" / "type"
TYPE_INK = {  # 定版素材包的品牌色
    "g": (0, 104, 46, 255),        # 鮮蔬綠
    "white": (255, 255, 255, 255),
    "gold": (241, 194, 92, 255),   # 鍋氣金黃
    "red": (217, 70, 43, 255),     # 紅橘
    "deep": (2, 68, 32, 255),      # 吉祥物深綠
}
TYPE_PX = 160
TYPE_USED = set()
SEG = re.compile(r"\{(.+?)\}")


def plain(text):
    return SEG.sub(r"\1", text)


def kama_png(text, color="g", accent="red"):
    import hashlib
    name = hashlib.md5(f"v2|{color}|{accent}|{text}".encode()).hexdigest()[:12] + ".png"
    src = TYPE_DIR / name
    if not src.exists():
        if not FONT.exists():
            return None
        from fontTools.ttLib import TTFont
        from PIL import Image, ImageDraw, ImageFont
        cmap = TTFont(str(FONT)).getBestCmap()
        if any(ord(c) not in cmap for c in plain(text) if not c.isspace()):
            return None
        f = ImageFont.truetype(str(FONT), TYPE_PX)
        ref = f.getbbox("國")
        pad = round(TYPE_PX * .06)
        top, bottom = ref[1] - pad, ref[3] + pad
        l, _, r, _ = f.getbbox(plain(text))
        im = Image.new("RGBA", (r - l + 2 * pad, bottom - top), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = pad - l
        parts = SEG.split(text)  # 偶數位是一般字、奇數位是強調字
        for i, part in enumerate(parts):
            if part:
                d.text((x, -top), part, font=f, fill=TYPE_INK[accent if i % 2 else color])
                x += f.getlength(part)
        TYPE_DIR.mkdir(parents=True, exist_ok=True)
        im.save(src, optimize=True)
    from PIL import Image
    w, h = Image.open(src).size
    dst = OUT / "assets" / "img" / "type" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    TYPE_USED.add(name)
    return name, w, h


def kimgs(text, color="g", accent="red"):
    """回傳 (給 Google 的文字, 柑仔蜜圖 HTML)；缺字或沒有字型時圖 HTML 是 None。"""
    lines = text.split("\n")
    imgs = []
    for ln in lines:
        r = kama_png(ln, color, accent)
        if r is None:
            return " ".join(plain(x) for x in lines), None
        name, w, h = r
        imgs.append(f'<img src="/assets/img/type/{name}" width="{w // 2}" height="{h // 2}" '
                    f'style="--w:{w / TYPE_PX:.3f}" alt="" aria-hidden="true">')
    return " ".join(plain(x) for x in lines), "<br>".join(imgs)


def kt(tag, text, cls="", color="g", accent="red"):
    """標題用柑仔蜜圖；text 用換行分行。"""
    words, imgs = kimgs(text, color, accent)
    if imgs is None:
        lines = [E(plain(x)) for x in text.split("\n")]
        c = f' class="{cls}"' if cls else ""
        return f'<{tag}{c}>{"<br>".join(lines)}</{tag}>'
    return f'<{tag} class="kt{" " + cls if cls else ""}"><span class="vh">{E(words)}</span>{imgs}</{tag}>'


def clean_type_dir():
    for d in (TYPE_DIR, OUT / "assets" / "img" / "type"):
        if d.exists():
            for f in d.glob("*.png"):
                if f.name not in TYPE_USED:
                    f.unlink()


# ---------- 共用片段 ----------

def restaurant_ld():
    ld = {
        "@context": "https://schema.org",
        "@type": "Restaurant",
        "@id": f"{URL}/#restaurant",
        "name": SITE["name"],
        "alternateName": f"{SITE['name']} {SITE['name_en']}",
        "description": f"台中漢口的個人熱炒：現炒主菜{FRESH_ZH}，點了才下鍋；功夫小碗菜做成一人份，自己拿。",
        "url": f"{URL}/",
        "image": [f"{URL}/assets/img/og.png", f"{URL}/assets/img/scene/scene-window.jpg"],
        "logo": f"{URL}/assets/img/emblem.png",
        "address": dict({"@type": "PostalAddress"}, **SITE["address_schema"]),
        "servesCuisine": ["台灣菜", "熱炒", "中式料理"],
        "hasMap": SITE["maps_url"],
        "hasMenu": {
            "@type": "Menu",
            "name": f"{SITE['name']}菜單",
            "url": f"{URL}/#menu",
            "inLanguage": "zh-Hant-TW",
            "hasMenuSection": [course_ld(k) for k in ("fresh", "bowl")],
        },
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "opens": SITE["hours"]["opens"],
            "closes": SITE["hours"]["closes"],
            "validFrom": SITE["opening_date"],
        }],
        "sameAs": list(SITE["social"].values()),
        "parentOrganization": {"@type": "Organization", "name": SITE["company"], "url": SITE["company_url"]},
    }
    if SITE.get("telephone"):
        ld["telephone"] = SITE["telephone"]
    return ld


def course_sections(kind):
    return [s for s in MENU["sections"] if ITEMS[s["items"][0]["code"]]["kind"] == kind]


def course_ld(kind):
    c = MENU["courses"][kind]
    def item(it):
        d = {"@type": "MenuItem", "name": it["name"], "description": it["desc"]}
        if dish_src(it["code"]):
            d["image"] = f"{URL}/assets/img/{dish_src(it['code'])}"
        return d
    # 結構化資料只標頁面上看得到的菜：頁面只放有照片的（阿寧 12/22：沒有圖不用放），這裡跟著只列有照片的。
    # 完整菜單放 Google 商家的菜單。
    shown = lambda s: [it for it in s["items"] if dish_src(it["code"])]
    secs = [s for s in course_sections(kind) if shown(s)]
    ld = {"@type": "MenuSection", "name": c["name"], "description": c["intro"]}
    if kind == "fresh":
        ld["hasMenuItem"] = [item(it) for s in secs for it in shown(s)]
    else:
        ld["hasMenuSection"] = [{"@type": "MenuSection", "name": s["name"],
                                 "hasMenuItem": [item(it) for it in shown(s)]} for s in secs]
    return ld


def head(title, desc, path, ld_list, og_image="assets/img/og.png"):
    canon = f"{URL}{path}"
    lds = "\n".join(
        f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' for ld in ld_list
    )
    return f"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:locale" content="zh_TW">
<meta property="og:site_name" content="{E(SITE['name'])} {E(SITE['name_en'])}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{URL}/{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#00682E">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/style.css?v={VER}">
{lds}
<script>document.documentElement.classList.add('js')</script>
</head>
"""


def scallop(cls):
    return f'<div class="scallop {cls}" aria-hidden="true"></div>'


def topbar():
    return f"""<header class="bar"><div class="bar-in">
  <a class="bar-mark" href="/"><img src="/assets/img/mark-color.png" width="150" height="53" alt="碗碗俠 BOWL HERO 首頁"></a>
  <nav aria-label="網站導覽"><a href="/#menu">菜單</a><a href="/recipes/"><span class="nav-l">大菜手作</span><span class="nav-s">食譜</span></a><a href="/#visit">門市</a><a href="/#news">消息</a></nav>
  <a class="btn small" href="{E(SITE['line_url'])}" rel="noopener" aria-label="加碗碗俠 LINE 好友">LINE</a>
</div></header>"""


def footer():
    links = ['<li><a href="/#about">關於碗碗俠</a></li>', '<li><a href="/recipes/">大菜手作</a></li>',
             f'<li><a href="{E(SITE["line_url"])}" rel="noopener">LINE {E(SITE["line_id"])}</a></li>']
    for name, url in SITE["social"].items():
        links.append(f'<li><a href="{E(url)}" rel="noopener">{name}</a></li>')
    return f"""<footer class="foot"><div class="wrap foot-in">
  <img src="/assets/img/mark-white.png" width="600" height="169" alt="碗碗俠" loading="lazy">
  <ul class="foot-links">{''.join(links)}</ul>
  <p>{E(SITE['address_full'])}</p>
  <p class="foot-co">© {E(SITE['company'])}，姊妹品牌<a href="{E(SITE['company_url'])}">{E(SITE['sister_brand'])}</a></p>
</div></footer>
<script src="/assets/app.js?v={VER}" defer></script>
</body>
</html>
"""


def dish_src(code):
    """有棚拍照的菜回傳圖片路徑（tools/prep_dishes.py 裁好的），沒有回傳 None。"""
    f = f"menu/{code}.jpg"
    return f if (ROOT / "assets" / "img" / f).exists() else None


def dish_card(it):
    where = "碗碗俠綠邊飯碗裡的" if it["kind"] == "fresh" else "碗碗俠小碗裡的"
    return (f'<li class="dish"><span class="dish-photo">{img(dish_src(it["code"]), where + it["name"], 640, 800)}</span>'
            f'<span class="dish-name">{E(it["name"])}</span><span class="dish-desc">{E(it["desc"])}</span></li>')


def dish_grid(items):
    """同一類的菜只放有照片的（阿寧 12/22：沒有圖不用放）。菜單資料和結構化資料還是完整的。"""
    pics = [i for i in items if dish_src(i["code"])]
    return '<ul class="dish-grid">' + "".join(dish_card(i) for i in pics) + "</ul>" if pics else ""


def img(src, alt, w=1200, h=1500, cls="", lazy=True):
    c = f' class="{cls}"' if cls else ""
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    a = f'alt="{E(alt)}"' if alt else 'alt="" aria-hidden="true"'
    return f'<img src="/assets/img/{src}" {a} width="{w}" height="{h}"{c}{load}>'


# ---------- 首頁（一頁式） ----------
# 架構參考大米先生官網（csc100.com），把他各分頁的內容合成一頁六段：
# 大圖輪播 → 關於＋數字 → 菜單（按鈕切換分類）→ 怎麼點 → 門市與地址 → 最新消息。
# 阿寧 12/21：原本九段太長。每段最多一句話，長文案留給社群貼文。

SLIDES = [
    ("scene/scene-window.jpg", "窗邊桌上的黃色托盤，一盤炒飯配兩個碗碗俠小碗", "一人開桌\n熱炒自由", "2027.1.10 試營運開幕", "50% 88%"),
    ("scene/scene-fresh.jpg", "綠邊碗碗俠飯碗裡的蔥爆牛肉高麗菜，碗緣寫著碗碗好飯解千愁", "新鮮現炒\n碗碗管飽", f"現炒主菜{FRESH_ZH}，點了才下鍋", "50% 82%"),
    ("scene/scene-six.jpg", "深綠托盤上排著六個碗碗俠小碗，每碗一道不同的菜", "大菜小作\n小碗自選", "功夫菜做成一人份，自己拿", "50% 50%"),
]


def hero():
    slides = dots = ""
    for n, (src, alt, big, sub, pos) in enumerate(SLIDES):
        photo = img(src, alt, 1200, 1500, lazy=n > 0).replace("<img ", f'<img style="object-position:{pos}" ', 1)
        if n == 0:
            words, imgs = kimgs(big, "white")
            title = (f'<h1><span class="brand-line">碗碗俠｜台中個人熱炒</span><span class="kt big"><span class="vh">{E(words)}</span>{imgs or E(words)}</span></h1>')
        else:
            title = kt("h2", big, "big", "white")
        slides += (f'<div class="slide" role="group" aria-label="第 {n + 1} 張，共 {len(SLIDES)} 張">{photo}'
                   f'<div class="slide-text">{title}{kt("p", sub, "slide-sub", "gold")}</div></div>')
        dots += f'<button type="button" aria-label="看第 {n + 1} 張"{" aria-current=true" if n == 0 else ""}></button>'
    return f"""<section class="hero" aria-label="碗碗俠">
  <div class="track" tabindex="-1">{slides}</div>
  <div class="dots">{dots}</div>
</section>"""


def menu_tabs():
    """分頁：招牌功夫菜／小碗菜（其他功夫菜，蒸菜湯也在這）／現炒主菜，一道菜只出現一次（阿寧 12/22）。"""
    picks = [ITEMS[c] for c in MENU["home_picks"]]
    bowls = [ITEMS[i["code"]] for s in MENU["sections"] if s["id"] != "fresh" for i in s["items"]
             if i["code"] not in MENU["home_picks"]]
    fresh = [ITEMS[i["code"]] for s in MENU["sections"] if s["id"] == "fresh" for i in s["items"]]
    groups = [("star", "招牌功夫菜", picks), ("bowls", "小碗菜", bowls), ("fresh", "現炒主菜", fresh)]
    listed = [i["code"] for _, _, items in groups for i in items]
    assert sorted(listed) == sorted(ITEMS), "有菜沒排進菜單分類，或重複了"
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{k}" aria-controls="panel-{k}" aria-selected="{"true" if n == 0 else "false"}"{"" if n == 0 else " tabindex=-1"}>{E(name)}</button>'
        for n, (k, name, _) in enumerate(groups))
    panels = "".join(
        f'<div class="panel{" on" if n == 0 else ""}" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}"><h3 class="panel-name">{E(name)}</h3>{dish_grid(items)}</div>'
        for n, (k, name, items) in enumerate(groups))
    return f'<div class="tabs" role="tablist" aria-label="菜單分類">{tabs}</div>{panels}'


def reel_card(v):
    shop = ITEMS[v["dish"]]["name"]
    return (f'<li class="reel"><iframe src="https://www.instagram.com/reel/{E(v["reel"])}/embed/" '
            f'title="IG 影片：{E(v["title"])}" width="300" height="540" loading="lazy" scrolling="no" allowfullscreen></iframe>'
            f'<p class="reel-cap"><img src="/assets/img/{dish_src(v["dish"])}" alt="碗碗俠小碗裡的{E(shop)}" width="140" height="140" loading="lazy">'
            f'<span><span class="reel-name">{E(v["title"])}</span><span class="reel-shop">店裡這碗：{E(shop)}</span></span></p></li>')


def reels(videos):
    return f'<ul class="reels" data-rise>{"".join(reel_card(v) for v in videos)}</ul>'


def line_ask(name):
    """點了打開 LINE、菜名先打好，客人按送出，食譜機器人就回那道食譜。"""
    return f"https://line.me/R/oaMessage/{quote(SITE['line_id'])}/?{quote(name)}"


def recipe_tabs():
    cats = [(c["id"], c["name"], [x for x in RECIPES["recipes"] if x["cat"] == c["id"]]) for c in RECIPES["categories"]]
    assert sum(len(x) for _, _, x in cats) == len(RECIPES["recipes"]), "有食譜沒排進分類"
    li = lambda x: (f'<li><a href="{E(line_ask(x["name"]))}" rel="noopener"><span class="rc-name">{E(x["name"])}</span>'
                    f'<span class="rc-hook">{E(x["hook"])}</span></a></li>')
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{k}" aria-controls="panel-{k}" aria-selected="{"true" if n == 0 else "false"}"{"" if n == 0 else " tabindex=-1"}>{E(name)}</button>'
        for n, (k, name, _) in enumerate(cats))
    panels = "".join(
        f'<div class="panel{" on" if n == 0 else ""}" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}"><h3 class="panel-name">{E(name)}</h3>'
        f'<ul class="rc-list">{"".join(li(x) for x in rs)}</ul></div>'
        for n, (k, name, rs) in enumerate(cats))
    return f'<div class="tabs rc-tabs" role="tablist" aria-label="食譜分類">{tabs}</div>{panels}'


def news_cards():
    cards = []
    if MONTHLY.get("dishes"):
        names = "、".join(d["name"] for d in MONTHLY["dishes"])
        more = f'<a class="link" href="/news/{E(MONTHLY["news"])}/">看本月新菜</a>' if MONTHLY.get("news") else ""
        cards.append(("scene/scene-six.jpg", "碗碗俠小碗", f'{MONTHLY.get("month", "")} 本月新菜', names, more))
    else:
        cards.append(("scene/scene-lunch.jpg", "一個人吃一碗現炒蓋飯，配兩碗碗碗俠小碗", "1/10（日）試營運開幕", "開幕後，每月新菜也會放在這裡。", ""))
    return "".join(
        f'<article class="news-card">{img(src, alt, 1200, 1500)}<div><h3>{E(h)}</h3><p>{E(p)}</p>{more}</div></article>'
        for src, alt, h, p, more in cards)


def build_home():
    title = f"{SITE['name']} {SITE['name_en']}｜台中個人熱炒・漢口路一段"
    desc = (f"碗碗俠是台中漢口的個人熱炒，在漢口路一段、長榮桂冠旁，台灣大道飯店區附近。現炒主菜{FRESH_ZH}，點了才下鍋；"
            f"功夫小碗菜做成一人份小碗，自己拿，一個人也能點滿一桌。{SITE['opening_text']}。")
    # 量詞跟著數字放大（阿寧 12/22：量詞放數字旁邊）
    nums = [(str(N_FRESH), "道", "現炒主菜"), (str(N_BOWL), "道", "功夫小碗菜"), ("1", "個人", "就能開桌")]
    num_html = "".join(f'<li><span class="n-row">{kt("span", n, "n", "red")}{kt("span", u, "u", "red")}</span><span>{E(t)}</span></li>'
                       for n, u, t in nums)
    steps = [("拿托盤", "m-tray.png"), ("選菜", "m-pick.png"), ("結帳", "m-pay.png")]
    step_html = "".join(f'<li>{img("mascot/" + m, "", 640, 600)}{kt("h3", h)}</li>' for h, m in steps)
    note = MENU["note"].removeprefix("首波菜色。")

    body = f"""<body class="home">
<a class="skip" href="#main">跳到主要內容</a>
{topbar()}
<main id="main">
{hero()}

<section class="sec about" id="about">
  <div class="wrap about-in" data-rise>
    <div class="about-text">
      {kt("h2", "關於碗碗俠")}
      <p>讓一個人，也能點一桌熱菜。</p>
    </div>
    <ul class="nums">{num_html}</ul>
  </div>
</section>

<section class="sec menu" id="menu">
  <div class="wrap">
    {kt("h2", "每月出新菜")}
    {menu_tabs()}
    <p class="note">{E(note)}<br>{E(MENU['takeout'])}</p>
  </div>
</section>

<section class="sec dacai" id="dacai">
  <div class="wrap" data-rise>
    {kt("h2", "大菜手作")}
    <p class="lede">店裡這幾碗，在家也做得出來。影片看完，換你開火？</p>
  </div>
  {reels(VIDEOS[:3])}
  <div class="wrap dacai-foot">
    <p class="note">{E(HOME_NOTE)}</p>
    <a class="btn" href="/recipes/">看全部影片和{len(RECIPES["recipes"])}道食譜</a>
  </div>
</section>

<section class="sec how" id="how">
  <div class="wrap" data-rise>
    {kt("h2", "怎麼點", color="gold")}
    <ol class="steps">{step_html}</ol>
    <p><span class="nb">熱騰騰的餐廳功夫菜，</span><span class="nb">小碗小碗照顧到一人食的你</span><br><span class="nb">點一道現炒主菜、</span><span class="nb">拿兩道功夫小碗菜，</span><span class="nb">店內白飯吃到飽</span></p>
  </div>
</section>

<section class="sec visit" id="visit">
  <div class="wrap">
    {kt("h2", "我們的餐廳")}
    <div class="visit-grid">
      <figure>{img("seat-2f.jpg", "碗碗俠二樓客席的 3D 示意圖：長桌、綠色椅墊，盡頭牆上是書法山水和碗碗俠", 800, 1000)}</figure>
      <div class="store">
        <h3>碗碗俠漢口店</h3>
        <p class="addr">{E(SITE['address_full'])}</p>
        <p>{re.sub(r'([^，、]+[，、]?)', r'<span class="nb">\1</span>', E(SITE['landmark']))}</p>
        <p>{E(SITE['hours']['label'])} <span class="num">{E(SITE['hours']['opens'])}–{E(SITE['hours']['closes'])}</span></p>
        <a class="btn" href="{E(SITE['maps_url'])}" rel="noopener">用 Google 地圖導航</a>
      </div>
      <iframe class="map" title="碗碗俠在 Google 地圖上的位置" src="{E(SITE['maps_embed'])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
    </div>
  </div>
</section>

<section class="sec news" id="news">
  <div class="wrap">
    {kt("h2", "最新消息")}
    <div class="news-grid" data-rise>
      {news_cards()}
      <div class="line-card">
        {img("mascot/m-stop.png", "", 640, 513)}
        <div>{kt("h3", "大俠留步")}<p>開幕消息和每月新菜，加 LINE 第一個知道。</p>
        <a class="btn" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a></div>
      </div>
    </div>
  </div>
</section>
</main>
"""
    write("index.html", head(title, desc, "/", [restaurant_ld()]) + body + footer())


def build_recipes():
    n = len(RECIPES["recipes"])
    title = f"大菜手作｜{SITE['name']} 在家做得出來的私房菜"
    desc = (f"碗碗俠的大菜手作：客家老梅香骨、千層白菜、油潑花枝扯麵等在家做的教學影片，"
            f"還有{n}道私房食譜，打開 LINE 打菜名就拿得到。做累了的那天，來台中漢口的碗碗俠吃一碗。")
    body = f"""<body class="recipes-page">
<a class="skip" href="#main">跳到主要內容</a>
{topbar()}
<main id="main">
<section class="hero r-hero">
  <div class="slide">
    {img("scene/scene-apron.jpg", "穿著碗碗俠綠色圍裙的人站在廚房裡", 1200, 1500, lazy=False)}
    <div class="slide-text">
      <h1><span class="brand-line">碗碗俠｜在家做的私房菜</span>{kt("span", "大菜手作", "big", "white")}</h1>
      <p class="r-sub">一支影片一道菜，跟著做就會。做累了的那天，店裡有一碗等你。</p>
    </div>
  </div>
</section>

<section class="sec dacai" id="videos">
  <div class="wrap" data-rise>{kt("h2", "跟著影片做")}</div>
  {reels(VIDEOS)}
  <div class="wrap dacai-foot"><p class="note">{E(HOME_NOTE)}</p></div>
</section>

<section class="sec recipes" id="recipes">
  <div class="wrap" data-rise>
    {kt("h2", f"{n}道私房食譜")}
    <p class="lede">點菜名會打開 LINE，把菜名送出去，食譜馬上回給你。</p>
    {recipe_tabs()}
    <div class="line-card rc-line">
      {img("mascot/m-eat.png", "", 640, 600)}
      <div>{kt("h3", "想煮哪道打菜名")}<p>加碗碗俠 LINE 好友，打菜名或冰箱裡剩的食材，食譜直接回給你。</p>
      <a class="btn" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a></div>
    </div>
  </div>
</section>
</main>
"""
    write("recipes/index.html", head(title, desc, "/recipes/", []) + body + footer())


# ---------- 舊的菜單網址：菜單併進首頁了，貼過的 /menu/ 連結直接跳到首頁的菜單 ----------

def build_menu_redirect():
    write("menu/index.html", f"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>菜單｜{E(SITE['name'])}</title>
<link rel="canonical" href="{URL}/">
<meta http-equiv="refresh" content="0; url=/#menu">
<script>location.replace('/#menu')</script>
</head>
<body><p><a href="/#menu">看碗碗俠菜單</a></p></body>
</html>
""")


# ---------- 每月新菜文章（data/news/*.md） ----------

def parse_md(path):
    text = path.read_text("utf-8")
    meta, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = m.group(2)
    paras = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
    return meta, paras


def build_news():
    posts = []
    for p in sorted((DATA / "news").glob("*.md")):
        meta, paras = parse_md(p)
        slug = p.stem
        title = f"本月新菜：{meta.get('dish', meta.get('title', slug))}｜{SITE['name']}"
        desc = meta.get("summary", paras[0] if paras else "")
        img = meta.get("image", "")
        img_html = f'<img src="/assets/img/news/{E(img)}" alt="{E(meta.get("image_alt", meta.get("dish", "")))}" width="800" height="1000">' if img else ""
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": title,
              "datePublished": meta.get("date", TODAY), "author": {"@type": "Organization", "name": SITE["name"]},
              "publisher": {"@id": f"{URL}/#restaurant"}, "mainEntityOfPage": f"{URL}/news/{slug}/"}
        body = f"""<body class="news-page">
{topbar()}
<main id="main" class="news-main">
  <article class="sheet" data-rise>
    {scallop('up')}
    {kt("h1", "本月新菜\n" + meta.get('dish', slug))}
    <p class="note">{E(meta.get('date', ''))}</p>
    {img_html}
    {''.join(f'<p>{E(x)}</p>' for x in paras)}
    <a class="btn" href="/#menu">看完整菜單</a>
    {scallop('down')}
  </article>
</main>
"""
        write(f"news/{slug}/index.html", head(title, desc, f"/news/{slug}/", [ld]) + body + footer())
        posts.append(slug)
    return posts


# ---------- 輸出 ----------

def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    build_home()
    build_menu_redirect()
    build_recipes()
    posts = build_news()
    urls = ["/", "/recipes/"] + [f"/news/{s}/" for s in posts]
    sm = "\n".join(f"  <url><loc>{URL}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n")
    social = "\n".join(f"- {k}: {v}" for k, v in SITE["social"].items())
    write("llms.txt", f"""# {SITE['name']} {SITE['name_en']}

> 台中漢口的個人熱炒。現炒主菜{FRESH_ZH}，點了才下鍋；功夫小碗菜做成一人份小碗，自己拿，一個人也能點滿一桌。

- 地址：{SITE['address_full']}（{SITE['landmark']}）
- 開幕：{SITE['opening_text']}
- 營業時間：{SITE['hours']['label']} {SITE['hours']['opens']}–{SITE['hours']['closes']}
- 菜單：{URL}/#menu（現炒主菜{N_FRESH}道、功夫小碗菜{N_BOWL}道，價格開幕前公布）
- 白飯：{MENU['rice']}
- 大菜手作：{URL}/recipes/（在家做的私房菜影片，和{len(RECIPES['recipes'])}道私房食譜；食譜在 LINE 打菜名拿）
- LINE 官方帳號：{SITE['line_id']}（{SITE['line_url']}）
{social}
- 經營：{SITE['company']}（{SITE['company_url']}），姊妹品牌「{SITE['sister_brand']}」
""")
    write("CNAME", URL.split("//", 1)[1] + "\n")
    write(".nojekyll", "")
    write("404.html", head(f"找不到這一頁｜{SITE['name']}", "這一頁不存在。", "/404.html", []) +
          f"""<body class="news-page">{topbar()}<main id="main" class="news-main"><div class="sheet">{scallop('up')}{kt("h1", "這一頁不存在")}
<p class="note">可能是網址打錯了。</p><a class="btn" href="/">回碗碗俠首頁</a>{scallop('down')}</div></main>""" + footer())
    clean_type_dir()
    print("built", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.html")))


if __name__ == "__main__":
    main()
