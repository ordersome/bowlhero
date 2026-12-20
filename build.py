"""碗碗俠官網 bowlhero.ordersome.com.tw 的建置腳本。

讀 data/*.json 和 data/news/*.md，輸出靜態網站到 docs/（GitHub Pages 從 main 分支的 /docs 發布）。
用法：python3 build.py
"""
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "docs"
SITE = json.loads((DATA / "site.json").read_text("utf-8"))
MENU = json.loads((DATA / "menu.json").read_text("utf-8"))
WEEKLY = json.loads((DATA / "weekly.json").read_text("utf-8"))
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
N_FRESH = sum(len(s["items"]) for s in MENU["sections"] if s["kind"] == "fresh")
N_BOWL = sum(len(s["items"]) for s in MENU["sections"] if s["kind"] == "bowl")


# ---------- 柑仔蜜標題圖 ----------
# 柑仔蜜（jf-kamabit）是付費字型，授權不能公開分享，所以字型檔不上網站：
# 建置時在這台 Mac 用字型排成 PNG，頁面放圖，旁邊留隱藏文字給 Google 和讀屏軟體。
# 換到沒有字型的電腦建置：已經出過的圖照用，新的字就退回一般文字。

FONT = Path.home() / "Library/Fonts/jf-kamabit-1.0.otf"
TYPE_DIR = ROOT / "assets" / "img" / "type"
TYPE_INK = {"ink": (31, 86, 50, 255), "paper": (255, 255, 255, 255)}  # 綠字放白底、白字放綠底
TYPE_PX = 160
TYPE_USED = set()


def kama_png(text, color="ink"):
    import hashlib
    name = hashlib.md5(f"v1|{color}|{text}".encode()).hexdigest()[:12] + ".png"
    src = TYPE_DIR / name
    if not src.exists():
        if not FONT.exists():
            return None
        from fontTools.ttLib import TTFont
        from PIL import Image, ImageDraw, ImageFont
        cmap = TTFont(str(FONT)).getBestCmap()
        if any(ord(c) not in cmap for c in text if not c.isspace()):
            return None
        f = ImageFont.truetype(str(FONT), TYPE_PX)
        ref = f.getbbox("國")
        pad = round(TYPE_PX * .06)
        top, bottom = ref[1] - pad, ref[3] + pad
        l, _, r, _ = f.getbbox(text)
        im = Image.new("RGBA", (r - l + 2 * pad, bottom - top), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((pad - l, -top), text, font=f, fill=TYPE_INK[color])
        TYPE_DIR.mkdir(parents=True, exist_ok=True)
        im.save(src, optimize=True)
    from PIL import Image
    w, h = Image.open(src).size
    dst = OUT / "assets" / "img" / "type" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    TYPE_USED.add(name)
    return name, w, h


def kt(tag, text, cls="", color="ink"):
    """標題用柑仔蜜圖；text 用換行分行。"""
    lines = text.split("\n")
    imgs = []
    for ln in lines:
        r = kama_png(ln, color)
        if r is None:
            return f'<{tag}{f' class="{cls}"' if cls else ""}>{"<br>".join(E(x) for x in lines)}</{tag}>'
        name, w, h = r
        imgs.append(f'<img src="/assets/img/type/{name}" width="{w // 2}" height="{h // 2}" '
                    f'style="--w:{w / TYPE_PX:.3f}" alt="" aria-hidden="true">')
    return f'<{tag} class="kt{" " + cls if cls else ""}"><span class="vh">{E(" ".join(lines))}</span>{"<br>".join(imgs)}</{tag}>'


def clean_type_dir():
    for d in (TYPE_DIR, OUT / "assets" / "img" / "type"):
        if d.exists():
            for f in d.glob("*.png"):
                if f.name not in TYPE_USED:
                    f.unlink()


# ---------- 共用片段 ----------

def restaurant_ld(with_menu=False):
    ld = {
        "@context": "https://schema.org",
        "@type": "Restaurant",
        "@id": f"{URL}/#restaurant",
        "name": SITE["name"],
        "alternateName": f"{SITE['name']} {SITE['name_en']}",
        "description": "台中西屯的個人熱炒：現炒主菜六道，點了才下鍋；功夫小碗菜做成一人份，自己拿。",
        "url": f"{URL}/",
        "image": [f"{URL}/assets/img/og.png", f"{URL}/assets/img/hero-24.jpg"],
        "logo": f"{URL}/assets/img/emblem.png",
        "address": dict({"@type": "PostalAddress"}, **SITE["address_schema"]),
        "servesCuisine": ["台灣菜", "熱炒", "中式料理"],
        "hasMap": SITE["maps_url"],
        "hasMenu": f"{URL}/menu/",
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
    if with_menu:
        ld["hasMenu"] = {
            "@type": "Menu",
            "name": f"{SITE['name']}菜單",
            "url": f"{URL}/menu/",
            "inLanguage": "zh-Hant-TW",
            "hasMenuSection": [course_ld(k) for k in ("fresh", "bowl")],
        }
    return ld


def course_sections(kind):
    return [s for s in MENU["sections"] if ITEMS[s["items"][0]["code"]]["kind"] == kind]


def course_ld(kind):
    c = MENU["courses"][kind]
    item = lambda it: {"@type": "MenuItem", "name": it["name"], "description": it["desc"]}
    secs = course_sections(kind)
    ld = {"@type": "MenuSection", "name": c["name"], "description": c["intro"]}
    if kind == "fresh":
        ld["hasMenuItem"] = [item(it) for s in secs for it in s["items"]]
    else:
        ld["hasMenuSection"] = [{"@type": "MenuSection", "name": s["name"],
                                 "hasMenuItem": [item(it) for it in s["items"]]} for s in secs]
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
<meta name="theme-color" content="#1f5632">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/style.css?v={VER}">
{lds}
<script>document.documentElement.classList.add('js')</script>
</head>
"""


def hours_rows():
    h = SITE["hours"]
    rows = f'<div class="row"><span>{E(h["label"])}</span><span class="num">{E(h["opens"])}–{E(h["closes"])}</span></div>'
    if h.get("note"):
        rows += f'<div class="row"><span>公休日</span><span>開幕前公布</span></div>'
    return rows


def scallop(cls):
    return f'<div class="scallop {cls}" aria-hidden="true"></div>'


def footer():
    links = [f'<li><a href="{E(SITE["line_url"])}" rel="noopener">LINE 官方帳號 {E(SITE["line_id"])}</a></li>']
    for name, url in SITE["social"].items():
        handle = "@bowlhero_tw" if name != "Facebook" else "碗碗俠粉專"
        links.append(f'<li><a href="{E(url)}" rel="noopener">{name} {handle}</a></li>')
    links.append(f'<li><a href="{E(SITE["maps_url"])}" rel="noopener">{E(SITE["address_full"])}</a></li>')
    return f"""<footer class="foot">
  <div class="foot-panel" data-rise>
    {scallop('up')}
    <div class="foot-grid">
      <div class="foot-msg">
        {kt("h2", "大俠留步，吃完再走")}
        <p>碗碗俠是{E(SITE['company'])}的品牌，跟<a href="{E(SITE['company_url'])}">{E(SITE['sister_brand'])}</a>是姊妹品牌。</p>
        <p>開幕消息和每週新菜，加 LINE 好友第一個知道。</p>
      </div>
      <div class="foot-addr">
        <img class="stamp" src="/assets/img/emblem.png" width="88" height="82" alt="碗碗俠吉祥物：戴斗笠的碗" loading="lazy">
        <ul>{''.join(links)}</ul>
      </div>
    </div>
    <p class="imprint">© {E(SITE['company'])}</p>
  </div>
</footer>
<script src="/assets/app.js?v={VER}" defer></script>
</body>
</html>
"""


def menu_item(it, checkable=True):
    box = ""
    if checkable:
        kind = "現炒" if it["kind"] == "fresh" else "小碗"
        box = f'<input type="checkbox" class="pick" data-name="{E(it["name"])}" data-kind="{kind}"><span class="box" aria-hidden="true"></span>'
    return f"""<li><label class="item">{box}<span class="item-name">{E(it['name'])}</span><span class="item-desc">{E(it['desc'])}</span></label></li>"""


def tally():
    return """<div class="tally" hidden aria-live="polite">
  <p class="tally-head">我的一人桌：<span class="tally-count">還沒勾</span></p>
  <p class="tally-list"></p>
  <button type="button" class="tally-clear">清空</button>
</div>"""


# ---------- 首頁 ----------

def weekly_section():
    if not WEEKLY.get("dishes"):
        return ""
    lis = "".join(
        f'<li><span class="item-name">{E(d["name"])}</span><span class="item-desc">{E(d.get("desc", ""))}</span></li>'
        for d in WEEKLY["dishes"]
    )
    more = f'<p><a class="link" href="/news/{E(WEEKLY["news"])}/">看本週新菜介紹</a></p>' if WEEKLY.get("news") else ""
    return f"""<section class="weekly" id="weekly">
  <div class="weekly-inner" data-rise>
    {kt("h2", "本週菜色")}
    <p class="note">{E(WEEKLY.get('week', ''))} 這週新上的菜。</p>
    <ul class="weekly-list">{lis}</ul>
    {more}
  </div>
</section>"""


def build_home():
    title = f"{SITE['name']} {SITE['name_en']}｜台中個人熱炒・西屯漢口路"
    desc = (f"碗碗俠是台中西屯的個人熱炒，在漢口路一段、長榮桂冠旁，台灣大道飯店區附近。現炒主菜六道，點了才下鍋；"
            f"功夫小碗菜做成一人份小碗，自己拿，一個人也能點滿一桌。{SITE['opening_text']}。")
    picks = [ITEMS[c] for c in MENU["home_picks"]]
    fresh = "".join(menu_item(i) for i in picks if i["kind"] == "fresh")
    bowls = "".join(menu_item(i) for i in picks if i["kind"] == "bowl")
    hero_imgs = [("hero-24.jpg", "沙茶豬肉空心菜蓋在白飯上，綠邊碗碗俠飯碗的碗緣寫著一人開桌也澎湃"),
                 ("hero-03.jpg", "碗碗俠小碗裡的糖醋里肌和三色椒"),
                 ("hero-11.jpg", "碗碗俠小碗裡的麻婆豆腐"),
                 ("hero-23.jpg", "碗碗俠小碗裡的油潑花枝扯麵")]
    hero_html = "".join(
        f'<img src="/assets/img/{f}" alt="{E(a)}" width="1200" height="1500"{" fetchpriority=\"high\"" if i == 0 else " loading=\"lazy\""} class="{"on" if i == 0 else ""}">'
        for i, (f, a) in enumerate(hero_imgs))

    courses = [
        ("dish-20-sq.jpg", "蔥爆牛肉高麗菜蓋在白飯上，裝在綠邊碗碗俠飯碗", MENU["courses"]["fresh"],
         "為你一個人現炒上菜", "六道，蔥爆、沙茶、炒飯、蓋飯，點了才下鍋，一人一份。", "點現炒套餐，白飯吃到飽。"),
        ("dish-05-sq.jpg", "碗碗俠小碗裡的番茄炒蛋", MENU["courses"]["bowl"],
         "大菜小作，小碗自選", "辦桌、餐廳才點得到的功夫菜，做成一人份小碗，排好讓你自己拿。內用每週輪換 30 道。", "白飯加購 15 元，一樣吃到飽。"),
    ]
    course_html = "".join(
        f'<article class="course" data-rise><img src="/assets/img/{img}" alt="{E(alt)}" width="960" height="960" loading="lazy">'
        + kt("h3", c["name"]) + f'<p class="course-lead">{E(lead)}</p><p>{E(d)}</p><p class="course-rice">{E(r)}</p></article>'
        for img, alt, c, lead, d, r in courses)

    steps = [
        ("進門拿托盤", "進門先拿一個托盤，等一下整桌菜都放在上面。", "step-tray.jpg", "店裡的綠色指引燈箱，寫著拿取托盤 TAKE A TRAY", ""),
        ("功夫小碗菜，自己拿", "小碗菜一碗一碗排好，看到想吃的就往托盤上放。", "dish-16.jpg", "碗碗俠小碗裡的千層白菜", ""),
        ("想吃現炒，拿菜牌", "現炒主菜挑一道，把它的菜牌放上托盤，一起結帳。", "dish-22.jpg", "沙茶牛肉空心菜蓋在白飯上，裝在綠邊碗碗俠飯碗", ""),
        ("自助結帳", "托盤端過去，自己結帳。餓了不用忍，熱菜馬上來。", "step-pay.jpg", "店裡的綠色指引燈箱，寫著自助結帳 PAY HERE", ""),
        ("白飯、辣醬自己盛", "白飯和 30 號辣醬在自助區，自己盛、自己加。", "dish-25.jpg", "沙茶豬肉空心菜蓋在白飯上，裝在綠邊碗碗俠飯碗", ""),
        ("找位子坐下", "二樓也有座位，慢慢吃。", "seat-2f.jpg", "碗碗俠二樓客席的 3D 示意圖：長桌、綠色椅墊，盡頭牆上是書法山水和碗碗俠", "二樓客席 3D 示意圖"),
    ]
    step_html = "".join(
        f'<li class="step" data-rise>{kt("h3", h)}<p>{E(p)}</p>'
        f'<img src="/assets/img/{img}" alt="{E(alt)}" width="800" height="1000" loading="lazy">'
        + (f'<span class="cap">{E(cap)}</span>' if cap else "") + '</li>'
        for h, p, img, alt, cap in steps)

    body = f"""<body class="home">
<a class="skip" href="#main">跳到主要內容</a>
<main id="main">
<section class="hero">
  <div class="hero-card" data-rise>
    <div class="stripe" aria-hidden="true">{'<i></i>' * 24}</div>
    <div class="hero-body">
      <img class="wordmark" src="/assets/img/wordmark-green.png" width="463" height="150" alt="碗碗俠 BOWL HERO">
      {kt("h1", "台中個人熱炒\n一人開桌，熱炒自由")}
      <p class="lede">讓一個人，也能點一桌熱菜。碗碗俠 BOWL HERO 在台中西屯漢口路一段，長榮桂冠旁。{E(SITE['opening_text'])}。</p>
      <a class="btn" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
    </div>
    <nav class="hero-links" aria-label="頁面導覽">
      <a href="/menu/">菜單</a><a href="#how">怎麼點</a><a href="#visit">地址與營業時間</a>
    </nav>
  </div>
  <div class="hero-photo" data-fade>{hero_html}</div>
</section>

{weekly_section()}

<section class="two" id="ways">
  <div class="two-head" data-rise>
    {kt("h2", "兩種菜，一個托盤")}
    <p>點兩道吃不完，點一道又不甘心。</p>
  </div>
  <div class="two-cols">{course_html}</div>
  <div class="cells">
    <a class="cell ink" href="/menu/">看完整菜單</a>
    <a class="cell soft" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
  </div>
</section>

<section class="how" id="how">
  <div class="how-head" data-rise>
    {kt("h2", "走進碗碗俠")}
    <p class="how-lede">進門就看得到綠色指引燈箱，跟著走就點好了。</p>
  </div>
  <ol class="steps">{step_html}</ol>
</section>

<section class="sheet-wrap" id="menu">
  <div class="sheet" data-rise>
    {scallop('up')}
    {kt("h2", "首波菜單")}
    <p class="note">勾幾道，排一桌給自己。價格開幕前公布。</p>
    <div class="group"><h3>現炒主菜｜一人份</h3><ul>{fresh}</ul></div>
    <div class="group"><h3>功夫小碗菜｜大菜小作</h3><ul>{bowls}</ul></div>
    {tally()}
    <p class="rice">{E(MENU['rice'])}</p>
    <p class="takeout">{E(MENU['takeout'])}</p>
    <p class="sheet-hours">{E(SITE['hours']['label'])} {E(SITE['hours']['opens'])}–{E(SITE['hours']['closes'])}<br>{E(SITE['opening_text'])}</p>
    <a class="btn" href="/menu/">看完整菜單（{N_FRESH + N_BOWL} 道）</a>
    {scallop('down')}
  </div>
</section>

<section class="visit" id="visit">
  <iframe class="map" title="碗碗俠在 Google 地圖上的位置" src="{E(SITE['maps_embed'])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
  <div class="visit-card" data-rise>
    {kt("h2", "來店裡吃")}
    <p class="addr">{E(SITE['address_line1'])}<br>{E(SITE['address_line2'])}</p>
    <p class="landmark">{E(SITE['landmark'])}。</p>
    <div class="hours">{hours_rows()}</div>
    <a class="btn block" href="{E(SITE['maps_url'])}" rel="noopener">用 Google 地圖導航</a>
  </div>
</section>
</main>
"""
    page = head(title, desc, "/", [restaurant_ld()]) + body + footer()
    write("index.html", page)


# ---------- 菜單頁 ----------

def build_menu():
    title = f"菜單｜{SITE['name']} 個人熱炒・大菜小作"
    desc = (f"碗碗俠菜單：現炒主菜 {N_FRESH} 道一人份，功夫小碗菜 {N_BOWL} 道（家常熱炒、糖醋、川香、特色蒸菜、湯、冷盤）。"
            "內用白飯吃到飽，台中西屯漢口路一段。")
    groups = []
    intro = lambda t: f'<p class="group-intro">{E(t)}</p>' if t else ""
    ul = lambda s: "<ul>" + "".join(menu_item(ITEMS[i["code"]]) for i in s["items"]) + "</ul>"
    fc, bc = MENU["courses"]["fresh"], MENU["courses"]["bowl"]
    for s in course_sections("fresh"):
        groups.append(f'<div class="group" id="{s["id"]}" data-rise><h3>{E(fc["name"])}｜一人份</h3>{intro(fc["intro"])}{ul(s)}</div>')
    groups.append(f'<div class="course-head" id="bowls" data-rise><h3>{E(bc["name"])}｜大菜小作</h3>{intro(bc["intro"])}</div>')
    for s in course_sections("bowl"):
        groups.append(f'<div class="group sub" id="{s["id"]}" data-rise><h4>{E(s["name"])}</h4>{intro(s.get("intro"))}{ul(s)}</div>')
    left = [("dish-03.jpg", "碗碗俠小碗裡的糖醋里肌"),
            ("dish-07.jpg", "碗碗俠小碗裡的肉餅蒸雞蛋"),
            ("dish-10.jpg", "碗碗俠小碗裡的蒜苗炒臘肉")]
    right = [("dish-14.jpg", "碗碗俠小碗裡的高湯高麗菜"),
             ("dish-23.jpg", "碗碗俠小碗裡的油潑花枝扯麵"),
             ("dish-11.jpg", "碗碗俠小碗裡的麻婆豆腐")]
    col = lambda arr, cls: f'<div class="menu-plates {cls}" data-rise>' + "".join(
        f'<img src="/assets/img/{f}" alt="{E(a)}" width="800" height="1000" loading="lazy">' for f, a in arr) + '</div>'
    body = f"""<body class="menu-page">
<a class="skip" href="#main">跳到主要內容</a>
<header class="bar">
  <a class="bar-mark" href="/"><img src="/assets/img/wordmark-white.png" width="463" height="150" alt="碗碗俠 BOWL HERO 首頁"></a>
  <nav aria-label="網站導覽"><a href="/">首頁</a><a href="/#how">怎麼點</a><a href="/#visit">地址與營業時間</a></nav>
  <a class="btn small" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
</header>
<main id="main">
<section class="menu-top">
  <div class="menu-top-text" data-rise>
    {kt("h1", "碗碗俠菜單", color="paper")}
    <p class="lede">台中西屯的個人熱炒：現炒主菜 {N_FRESH} 道一人份，功夫小碗菜 {N_BOWL} 道自己拿，內用白飯吃到飽。</p>
    <p class="menu-jump"><a href="#fresh">現炒主菜</a><a href="#bowls">功夫小碗菜</a><a href="#steamed">特色蒸菜</a><a href="#soup">湯</a><a href="#rice">白飯與外帶</a></p>
  </div>
  <div class="menu-top-photo"><img src="/assets/img/hero-24.jpg" alt="沙茶豬肉空心菜蓋在白飯上，綠邊碗碗俠飯碗的碗緣寫著一人開桌也澎湃" width="1200" height="1500" fetchpriority="high"></div>
</section>
<div class="menu-main">
  {col(left, 'left')}
  <div class="sheet menu-sheet">
    {scallop('up')}
    {kt("h2", "首波菜色", "sheet-title")}
    <p class="note">{E(MENU['note'].removeprefix('首波菜色。'))}勾幾道，排一桌給自己。</p>
    {''.join(groups)}
    {tally()}
    <div class="group" id="rice" data-rise><h3>白飯與外帶</h3><p class="rice">{E(MENU['rice'])}</p><p class="rice">{E(MENU['takeout'])}</p></div>
    <p class="sheet-hours">{E(SITE['address_full'])}<br>{E(SITE['hours']['label'])} {E(SITE['hours']['opens'])}–{E(SITE['hours']['closes'])}・{E(SITE['opening_text'])}</p>
    {scallop('down')}
  </div>
  {col(right, 'right')}
</div>
</main>
"""
    page = head(title, desc, "/menu/", [restaurant_ld(with_menu=True)]) + body + footer()
    write("menu/index.html", page)


# ---------- 每週新菜文章（data/news/*.md） ----------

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
        title = f"本週新菜：{meta.get('dish', meta.get('title', slug))}｜{SITE['name']}"
        desc = meta.get("summary", paras[0] if paras else "")
        img = meta.get("image", "")
        img_html = f'<img src="/assets/img/news/{E(img)}" alt="{E(meta.get("image_alt", meta.get("dish", "")))}" width="800" height="1000">' if img else ""
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": title,
              "datePublished": meta.get("date", TODAY), "author": {"@type": "Organization", "name": SITE["name"]},
              "publisher": {"@id": f"{URL}/#restaurant"}, "mainEntityOfPage": f"{URL}/news/{slug}/"}
        body = f"""<body class="news-page">
<header class="bar">
  <a class="bar-mark" href="/"><img src="/assets/img/wordmark-white.png" width="463" height="150" alt="碗碗俠 BOWL HERO 首頁"></a>
  <nav aria-label="網站導覽"><a href="/">首頁</a><a href="/menu/">菜單</a><a href="/#visit">地址與營業時間</a></nav>
  <a class="btn small" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
</header>
<main id="main" class="news-main">
  <article class="sheet" data-rise>
    {scallop('up')}
    {kt("h1", "本週新菜\n" + meta.get('dish', slug))}
    <p class="note">{E(meta.get('date', ''))}</p>
    {img_html}
    {''.join(f'<p>{E(x)}</p>' for x in paras)}
    <a class="btn" href="/menu/">看完整菜單</a>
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
    build_menu()
    posts = build_news()
    urls = ["/", "/menu/"] + [f"/news/{s}/" for s in posts]
    sm = "\n".join(f"  <url><loc>{URL}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n")
    social = "\n".join(f"- {k}: {v}" for k, v in SITE["social"].items())
    write("llms.txt", f"""# {SITE['name']} {SITE['name_en']}

> 台中西屯的個人熱炒。現炒主菜六道，點了才下鍋；功夫小碗菜做成一人份小碗，自己拿，一個人也能點滿一桌。

- 地址：{SITE['address_full']}（{SITE['landmark']}）
- 開幕：{SITE['opening_text']}
- 營業時間：{SITE['hours']['label']} {SITE['hours']['opens']}–{SITE['hours']['closes']}，{SITE['hours']['note']}
- 菜單：{URL}/menu/（現炒主菜 {N_FRESH} 道、功夫小碗菜 {N_BOWL} 道，價格開幕前公布）
- 白飯：{MENU['rice']}
- LINE 官方帳號：{SITE['line_id']}（{SITE['line_url']}）
{social}
- 經營：{SITE['company']}（{SITE['company_url']}），姊妹品牌「{SITE['sister_brand']}」
""")
    write("CNAME", URL.split("//", 1)[1] + "\n")
    write(".nojekyll", "")
    write("404.html", head(f"找不到這一頁｜{SITE['name']}", "這一頁不存在。", "/404.html", []) +
          f"""<body class="menu-page"><main id="main" class="news-main"><div class="sheet">{scallop('up')}{kt("h1", "這一頁不存在")}
<p class="note">可能是網址打錯了。</p><a class="btn" href="/">回碗碗俠首頁</a>{scallop('down')}</div></main>""" + footer())
    clean_type_dir()
    print("built", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.html")))


if __name__ == "__main__":
    main()
