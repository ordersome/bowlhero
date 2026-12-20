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

def restaurant_ld(with_menu=False):
    ld = {
        "@context": "https://schema.org",
        "@type": "Restaurant",
        "@id": f"{URL}/#restaurant",
        "name": SITE["name"],
        "alternateName": f"{SITE['name']} {SITE['name_en']}",
        "description": "台中西屯的個人熱炒：現炒主菜六道，點了才下鍋；功夫小碗菜做成一人份，自己拿。",
        "url": f"{URL}/",
        "image": [f"{URL}/assets/img/og.png", f"{URL}/assets/img/scene/scene-window.jpg"],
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
    def item(it):
        d = {"@type": "MenuItem", "name": it["name"], "description": it["desc"]}
        if dish_src(it["code"]):
            d["image"] = f"{URL}/assets/img/{dish_src(it['code'])}"
        return d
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
<meta name="theme-color" content="#00682E">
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


def topbar():
    return f"""<header class="bar">
  <a class="bar-mark" href="/"><img src="/assets/img/mark-color.png" width="150" height="53" alt="碗碗俠 BOWL HERO 首頁"></a>
  <nav aria-label="網站導覽"><a href="/menu/">菜單</a><a href="/#how">怎麼點</a><a href="/#visit">地址與營業時間</a></nav>
  <a class="btn small" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
</header>"""


def footer():
    links = [f'<li><a href="{E(SITE["line_url"])}" rel="noopener">LINE 官方帳號 {E(SITE["line_id"])}</a></li>']
    for name, url in SITE["social"].items():
        handle = "@bowlhero_tw" if name != "Facebook" else "碗碗俠粉專"
        links.append(f'<li><a href="{E(url)}" rel="noopener">{name} {handle}</a></li>')
    links.append(f'<li><a href="{E(SITE["maps_url"])}" rel="noopener">{E(SITE["address_full"])}</a></li>')
    return f"""<footer class="foot">
  <div class="foot-panel">
    <img class="foot-mascot" src="/assets/img/mascot/m-stop.png" width="320" height="300" alt="" aria-hidden="true" loading="lazy">
    <div class="foot-msg">
      {kt("h2", "大俠留步，吃完再走")}
      <p>開幕消息和每週新菜，加 LINE 好友第一個知道。</p>
      <p class="foot-co">碗碗俠是{E(SITE['company'])}的品牌，跟<a href="{E(SITE['company_url'])}">{E(SITE['sister_brand'])}</a>是姊妹品牌。</p>
    </div>
    <ul class="foot-links">{''.join(links)}</ul>
  </div>
  <p class="imprint">© {E(SITE['company'])}</p>
</footer>
<script src="/assets/app.js?v={VER}" defer></script>
</body>
</html>
"""


def dish_src(code):
    """有棚拍照的菜回傳圖片路徑（tools/prep_dishes.py 裁好的），沒有回傳 None。"""
    f = f"menu/{code}.jpg"
    return f if (ROOT / "assets" / "img" / f).exists() else None


def two_lines(name):
    """沒照片的菜，菜名字卡排兩行。"""
    n = len(name)
    if n <= 3:
        return name
    cut = {4: 2, 5: 2, 7: 4}.get(n, 4 if name.endswith("蓋飯") else n // 2)
    return name[:cut] + "\n" + name[cut:]


def dish_card(it, checkable=True):
    """菜單卡：照片＋菜名＋說明；可勾選的話右上角有圓圈，勾了算進「我的一人桌」。"""
    box = ""
    if checkable:
        kind = "現炒" if it["kind"] == "fresh" else "小碗"
        box = (f'<input type="checkbox" class="pick" data-name="{E(it["name"])}" data-kind="{kind}">'
               '<span class="box" aria-hidden="true"></span>')
    src = dish_src(it["code"])
    if src:
        where = "碗碗俠綠邊飯碗裡的" if it["kind"] == "fresh" else "碗碗俠小碗裡的"
        photo = f'<span class="dish-photo">{img(src, where + it["name"], 640, 800)}</span>'
    else:
        _, imgs = kimgs(two_lines(it["name"]), "deep")
        photo = (f'<span class="dish-photo none"><span class="dish-type">{imgs or E(it["name"])}</span>'
                 '<span class="soon">照片準備中</span></span>')
    return (f'<li><label class="dish">{box}{photo}<span class="dish-name">{E(it["name"])}</span>'
            f'<span class="dish-desc">{E(it["desc"])}</span></label></li>')


def dish_grid(items, cls=""):
    return f'<ul class="dish-grid{" " + cls if cls else ""}">' + "".join(dish_card(i) for i in items) + "</ul>"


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


def pill(text, cls=""):
    return f'<p class="pill{" " + cls if cls else ""}">{E(text)}</p>'


def img(src, alt, w=1200, h=1500, cls="", lazy=True):
    c = f' class="{cls}"' if cls else ""
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    a = f'alt="{E(alt)}"' if alt else 'alt="" aria-hidden="true"'
    return f'<img src="/assets/img/{src}" {a} width="{w}" height="{h}"{c}{load}>'


# ---------- 首頁 ----------
# 首頁照社群貼文的想法排：一個人梗（最上層）→ 大菜小作（中層）→ 怎麼點 → 情境 → 菜單 → 為什麼開這家店（最深層）。
# 文案規則跟三平台發文同一份：~/Projects/wanwanxia-post/文案風格.md。

def weekly_section():
    if not WEEKLY.get("dishes"):
        return ""
    lis = "".join(
        f'<li><span class="item-name">{E(d["name"])}</span><span class="item-desc">{E(d.get("desc", ""))}</span></li>'
        for d in WEEKLY["dishes"]
    )
    more = f'<p><a class="link" href="/news/{E(WEEKLY["news"])}/">看本週新菜介紹</a></p>' if WEEKLY.get("news") else ""
    return f"""<section class="weekly" id="weekly">
  <div class="wrap"><div class="weekly-inner card" data-rise>
    {pill("週週有新菜")}
    {kt("h2", "本週菜色")}
    <p class="note">{E(WEEKLY.get('week', ''))} 這週新上的菜。</p>
    <ul class="weekly-list">{lis}</ul>
    {more}
  </div></div>
</section>"""


def build_home():
    title = f"{SITE['name']} {SITE['name_en']}｜台中個人熱炒・西屯漢口路"
    desc = (f"碗碗俠是台中西屯的個人熱炒，在漢口路一段、長榮桂冠旁，台灣大道飯店區附近。現炒主菜六道，點了才下鍋；"
            f"功夫小碗菜做成一人份小碗，自己拿，一個人也能點滿一桌。{SITE['opening_text']}。")
    picks = [ITEMS[c] for c in MENU["home_picks"]]
    fresh = dish_grid([i for i in picks if i["kind"] == "fresh"], "cols3")
    bowls = dish_grid([i for i in picks if i["kind"] == "bowl"])
    hook_words, hook_imgs = kimgs("一個人吃飯很可憐？\n那是還沒看過這個托盤。")
    hook = f'<span class="vh">{E(hook_words)}</span><span class="hook-img">{hook_imgs}</span>' if hook_imgs else f'<span class="hook-txt">{E(hook_words)}</span>'

    joys = [("不用等人到齊", "坐下就開動"),
            ("最後一口，不用讓", "整桌都是自己的"),
            ("想點六碗，沒人攔", "一碗一人份，自己配")]
    joy_html = "".join(
        f'<li><span class="dot" aria-hidden="true">{n}</span><div>{kt("h3", t)}<p>{E(s)}</p></div></li>'
        for n, (t, s) in enumerate(joys, 1))

    steps = [("拿托盤", "Take a tray", "m-tray.png", "進門先拿一個托盤，等一下整桌菜都放在上面。"),
             ("自選菜品", "Pick your dishes", "m-pick.png", "小碗菜看到想吃的就往托盤上放。想吃現炒，拿那道的菜牌放上托盤。"),
             ("自助結帳", "Pay here", "m-pay.png", "托盤端去自助結帳。結完帳，端上桌，開吃。")]
    step_html = "".join(
        f'<li class="step card" data-rise><span class="dot" aria-hidden="true">{n}</span>{kt("h3", h)}'
        f'<p class="en">{en}</p>{img("mascot/" + m, "", 640, 600)}<p>{E(p)}</p></li>'
        for n, (h, en, m, p) in enumerate(steps, 1))

    moods = [("scene-lunch.jpg", "掛著識別證的上班族，一個人吃一碗現炒蓋飯配兩碗碗碗俠小碗", "午休",
              "午休群組又在投票吃什麼。\n我先走了。", "一份現炒配白飯，或兩三碗小碗菜自己配。這一小時，只對自己的胃負責。"),
             ("scene-rice.jpg", "一碗盛得滿滿的白飯，木杓正舀起一口", "下班",
              "自己煮一鍋，\n要吃三天。", "來這裡盛一碗，吃完就走。下班了，今天不洗鍋。"),
             ("scene-tray.jpg", "雙手端著黃色托盤，上面是一碗現炒和兩個碗碗俠小碗", "獨旅・出差",
              "想吃的菜，\n都是四人份？", "來台中獨旅、出差，晚餐交給我們。碗碗俠在長榮桂冠、永豐棧旁，一道一小碗，看到想吃的就點。")]
    mood_html = "".join(
        f'<article class="mood" data-rise>{img("scene/" + f, a, 1200, 1500)}{pill(tag, "soft")}{kt("h3", h)}<p>{E(p)}</p></article>'
        for f, a, tag, h, p in moods)

    body = f"""<body class="home">
<a class="skip" href="#main">跳到主要內容</a>
{topbar()}
<main id="main">
<section class="hero">
  <div class="hero-head">
    <h1><span class="pill">碗碗俠｜台中個人熱炒</span>{hook}</h1>
  </div>
  <div class="hero-photo">
    {img("scene/scene-window.jpg", "窗邊桌上的黃色托盤，一盤炒飯配兩個碗碗俠小碗", lazy=False)}
    <img class="peek" src="/assets/img/mascot/m-peek.png" width="320" height="250" alt="" aria-hidden="true">
  </div>
  <div class="hero-body">
    <p class="hero-lede">炒飯一盤，小碗兩碗。<br>不用等人到齊，最後一口也不用讓。</p>
    <p class="hero-sub">碗碗俠，一個人的熱炒店。在台中西屯漢口路一段，長榮桂冠旁。</p>
    <div class="actions"><a class="btn" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a><a class="btn ghost" href="/menu/">看菜單</a></div>
    <p class="date-line"><strong>2027.1.10（日）</strong>試營運開幕</p>
  </div>
</section>

{weekly_section()}

<section class="joy">
  <div class="wrap joy-grid">
    <div class="joy-text" data-rise>
      {pill("一個人吃飯")}
      {kt("h2", "爽在哪？")}
      <ol class="joy-list">{joy_html}</ol>
      {kt("p", "一個人吃飯，也可以很澎湃。", "joy-end", "red")}
    </div>
    <div class="joy-art" data-rise>{img("mascot/m-eat.png", "", 640, 620)}</div>
  </div>
</section>

<section class="rules">
  <div class="wrap rules-grid">
    <div class="rules-text" data-rise>
      {pill("菜單的規矩", "gold")}
      {kt("h2", "熱炒的菜單，\n從來不是寫給一個人看的。", color="white")}
      {kt("p", "我們寫了一份。", "rules-turn", "gold")}
      <div class="rule-cols">
        <div><h3 class="mini">桌菜的老規矩</h3><ul class="old-rules"><li>合菜四人份起跳</li><li>一盤菜，是一桌人的份量</li><li>蒸魚一上，就是一整條</li></ul></div>
        <div><h3 class="mini">碗碗俠只有一條</h3>{kt("p", "一碗，\n剛好一個人。", "rule-one", "gold")}</div>
      </div>
    </div>
    <div class="rules-photo" data-rise>{img("scene/scene-six.jpg", "深綠托盤上排著六個碗碗俠小碗，每碗一道不同的菜")}</div>
  </div>
</section>

<section class="craft" id="ways">
  <div class="wrap">
    <div class="sec-head" data-rise>
      {pill("大菜小作")}
      {kt("h2", "館子飯，家常吃\n功夫菜，每天吃")}
    </div>
    <div class="craft-cards">
      <article class="card craft-card" data-rise>
        {pill(MENU['courses']['bowl']['name'], 'tag')}
        {img("scene/scene-mapo.jpg", "金黃色底上一碗碗碗俠小碗麻婆豆腐，筷子夾起一塊豆腐")}
        {kt("h3", "大菜小作，小碗自選")}
        <p>要蒸、要燉、要顧火的功夫菜，做成一人份小碗，排好讓你自己拿。千層白菜、樹子蒸鱸魚、蒜蓉鮮蝦粉絲煲、塔香三杯雞，看到想吃的就往托盤放。</p>
        <p class="meta">內用每週輪換 30 道</p>
        {kt("p", "白飯加購 15 元，{吃到飽}", "card-rice")}
      </article>
      <article class="card craft-card" data-rise>
        {pill(MENU['courses']['fresh']['name'], 'tag')}
        {img("scene/scene-fresh.jpg", "綠邊碗碗俠飯碗裡的蔥爆牛肉高麗菜，碗緣寫著碗碗好飯解千愁")}
        {kt("h3", "新鮮現炒，碗碗管飽")}
        <p>蔥爆、沙茶、炒飯、蓋飯，六道現炒，點了才下鍋，一份剛好一個人。</p>
        <p class="meta">蔥爆豬肉／牛肉高麗菜、沙茶豬肉／牛肉空心菜、香腸蛋炒飯、麻婆豆腐蓋飯</p>
        {kt("p", "點現炒套餐，白飯{吃到飽}", "card-rice")}
      </article>
    </div>
    <p class="center" data-rise><a class="btn ghost" href="/menu/">看完整菜單（{N_FRESH + N_BOWL} 道）</a></p>
  </div>
</section>

<section class="how" id="how">
  <div class="wrap">
    <div class="sec-head" data-rise>
      {pill("碗碗俠怎麼點？三步驟")}
      {kt("h2", "跟著綠色燈箱走")}
    </div>
    <ol class="steps">{step_html}</ol>
    <div class="extras">
      <div class="card rice-card" data-rise>
        {pill("白飯")}
        {kt("h3", "吃到飽，怎麼算？")}
        <div class="rbox"><p class="rbox-tag">點現炒套餐</p>{kt("p", "白飯{吃到飽}")}</div>
        <div class="rbox"><p class="rbox-tag">點小碗菜</p>{kt("p", "加購 15 元，白飯{吃到飽}")}</div>
        <p>白飯自己盛，餓了不用忍。</p>
      </div>
      <div class="card gold-card" data-rise>
        {pill("30 號辣醬")}
        {img("stamp-spicy.png", "", 320, 320, "stamp")}
        {kt("h3", "台灣人一吃\n就想起的那款辣")}
        <p>白飯和 30 號辣醬都在自助區，想加多少，加多少。</p>
      </div>
      <div class="card seat-card" data-rise>
        {pill("漢口店")}
        {kt("h3", "兩層樓，\n挑個自己的位子")}
        {img("seat-2f.jpg", "碗碗俠二樓客席的 3D 示意圖：長桌、綠色椅墊，盡頭牆上是書法山水和碗碗俠", 800, 1000)}
        <p>二樓也有座位，慢慢吃。<span class="cap">二樓客席 3D 示意圖</span></p>
      </div>
    </div>
  </div>
</section>

<section class="moods">
  <div class="wrap">
    <div class="sec-head" data-rise>
      {pill("一個人的時候")}
      {kt("h2", "你是哪一種一個人？")}
    </div>
    <div class="mood-grid">{mood_html}</div>
  </div>
</section>

<section class="sheet-wrap" id="menu">
  <div class="sheet wide" data-rise>
    {scallop('up')}
    {kt("h2", "首波菜單")}
    <p class="note">你第一碗點什麼？點照片右上角的＋，排一桌給自己。價格開幕前公布。</p>
    <div class="group">{kt("h3", "現炒主菜")}<p class="group-intro">一人一份，點了才下鍋</p>{fresh}</div>
    <div class="group">{kt("h3", "功夫小碗菜")}<p class="group-intro">大菜小作，排好讓你自己拿</p>{bowls}</div>
    {tally()}
    <p class="rice">{E(MENU['rice'])}</p>
    <p class="takeout">{E(MENU['takeout'])}</p>
    <a class="btn" href="/menu/">看完整菜單（{N_FRESH + N_BOWL} 道）</a>
    {scallop('down')}
  </div>
</section>

<section class="why">
  <div class="wrap why-grid">
    <div class="why-photo">{img("scene/scene-apron.jpg", "店員繫上綠色的碗碗俠圍裙")}</div>
    <div class="why-text">
      {pill("為什麼開碗碗俠", "gold")}
      {kt("h2", "每個人來到這個世界，\n都是一個人。", color="white")}
      <p>吃飯也是。所以我們把熱炒、桌菜、功夫菜，都做成一個人的份量。不用湊人數，想吃什麼，自己開一桌。</p>
      {kt("p", "一人開桌，熱炒自由。", "why-end", "gold")}
    </div>
  </div>
</section>

<section class="visit" id="visit">
  <div class="wrap visit-grid">
    <div class="open-card">
      {pill("碗碗俠漢口店", "gold")}
      {kt("h2", "{2027.1.10（日）}\n試營運開幕", color="white", accent="gold")}
      <p class="addr">{E(SITE['address_full'])}</p>
      <p class="landmark">{E(SITE['landmark'])}。</p>
      <div class="hours">{hours_rows()}</div>
      <a class="btn block" href="{E(SITE['maps_url'])}" rel="noopener">用 Google 地圖導航</a>
    </div>
    <iframe class="map" title="碗碗俠在 Google 地圖上的位置" src="{E(SITE['maps_embed'])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
  </div>
  <div class="ask">
    {kt("p", "你一個人最多點過幾道菜？", "ask-q")}
    <p>開幕那天，來開你自己的一桌。先加 LINE，開幕消息第一個知道。</p>
    <a class="btn" href="{E(SITE['line_url'])}" rel="noopener">加 LINE 好友</a>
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
    ul = lambda s, cls="": dish_grid([ITEMS[i["code"]] for i in s["items"]], cls)
    fc, bc = MENU["courses"]["fresh"], MENU["courses"]["bowl"]
    for s in course_sections("fresh"):
        groups.append(f'<div class="group" id="{s["id"]}" data-rise>{kt("h3", fc["name"])}{intro(fc["intro"])}{ul(s, "cols3")}</div>')
    groups.append(f'<div class="course-head" id="bowls" data-rise>{kt("h3", bc["name"])}{intro(bc["intro"])}</div>')
    for s in course_sections("bowl"):
        groups.append(f'<div class="group sub" id="{s["id"]}" data-rise>{pill(s["name"])}{intro(s.get("intro"))}{ul(s)}</div>')
    body = f"""<body class="menu-page">
<a class="skip" href="#main">跳到主要內容</a>
{topbar()}
<main id="main">
<section class="menu-top">
  <div class="menu-top-text" data-rise>
    {pill("台中個人熱炒", "gold")}
    {kt("h1", "碗碗俠菜單", color="white")}
    <p class="lede">台中西屯的個人熱炒：現炒主菜 {N_FRESH} 道一人份，功夫小碗菜 {N_BOWL} 道自己拿，內用白飯吃到飽。</p>
    <p class="menu-jump"><a href="#fresh">現炒主菜</a><a href="#bowls">功夫小碗菜</a><a href="#steamed">特色蒸菜</a><a href="#soup">湯</a><a href="#rice">白飯與外帶</a></p>
  </div>
  <div class="menu-top-photo">{img("scene/scene-six.jpg", "深綠托盤上排著六個碗碗俠小碗，每碗一道不同的菜", lazy=False)}</div>
</section>
<div class="menu-main">
  <div class="sheet wide menu-sheet">
    {scallop('up')}
    {kt("h2", "首波菜色", "sheet-title")}
    <p class="note">{E(MENU['note'].removeprefix('首波菜色。'))}點照片右上角的＋，排一桌給自己。</p>
    {''.join(groups)}
    {tally()}
    <div class="group" id="rice" data-rise><h3>白飯與外帶</h3><p class="rice">{E(MENU['rice'])}</p><p class="rice">{E(MENU['takeout'])}</p></div>
    <p class="sheet-hours">{E(SITE['address_full'])}<br>{E(SITE['hours']['label'])} {E(SITE['hours']['opens'])}–{E(SITE['hours']['closes'])}・{E(SITE['opening_text'])}</p>
    {scallop('down')}
  </div>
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
{topbar()}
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
          f"""<body class="menu-page">{topbar()}<main id="main" class="news-main"><div class="sheet">{scallop('up')}{kt("h1", "這一頁不存在")}
<p class="note">可能是網址打錯了。</p><a class="btn" href="/">回碗碗俠首頁</a>{scallop('down')}</div></main>""" + footer())
    clean_type_dir()
    print("built", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.html")))


if __name__ == "__main__":
    main()
