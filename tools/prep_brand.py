"""把社群用的情境照、吉祥物、標準字轉成網站用的圖，輸出到 assets/img/。

情境照來自 IG 開幕九宮格（06｜社群內容/IG開幕九宮格），吉祥物和標準字來自定版素材包
（03｜品牌與設計/碗碗俠_行銷素材包_1220）。官網跟社群用同一套圖，從 IG 點進來才認得出是同一家店。

用法：python3 tools/prep_brand.py
iCloud 資料夾會改名，所以用檔名在 iCloud 底下找，不寫死路徑。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
ICLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"


def find(name: str) -> Path:
    hits = sorted(p for p in ICLOUD.glob(f"*碗碗俠*/**/{name}") if "過程檔" not in p.parts or "底圖" in name)
    if not hits:
        raise SystemExit(f"找不到 {name}")
    return hits[0]


def cover(im: Image.Image, rw: int, rh: int) -> Image.Image:
    w, h = im.size
    if w / h > rw / rh:
        nw = round(h * rw / rh)
        return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    nh = round(w * rh / rw)
    return im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))


# 九宮格情境照（沒有排字的版本）→ 4:5，1200×1500
SCENES = {
    "scene-window.jpg": "09_一人窗邊_v11.png",
    "scene-tray.jpg": "08_端托盤入座_v11.png",
    "scene-lunch.jpg": "06_白領午餐_v11.png",
    "scene-six.jpg": "02_真實菜色陣容_v11.png",
    "scene-mapo.jpg": "03_麻婆豆腐金黃硬光_v11.png",
    "scene-apron.jpg": "01_圍裙logo白邊_v11.png",
    "scene-fresh.jpg": "05_主視覺底圖.png",
    "scene-rice.jpg": "07_白飯底圖.png",
}

# 吉祥物（透明底）→ 寬 640，壓成 256 色
MASCOTS = {
    "m-eat.png": "碗碗俠_扒飯.png",
    "m-tray.png": "碗碗俠_拿托盤.png",
    "m-pick.png": "碗碗俠_選菜.png",
    "m-pay.png": "碗碗俠_結帳.png",
    "m-peek.png": "碗碗俠_探頭_笑.png",
    "m-stop.png": "碗碗俠_止步.png",
    "m-treat.png": "碗碗俠_請吃飯.png",
    "m-sword.png": "碗碗俠_拔筷出招.png",
}

# 標準字
MARKS = {
    "mark-color.png": ("標準字_碗碗俠_彩色版_透明底.png", 600),
    "mark-white.png": ("標準字_碗碗俠_白字_放深色底用_透明底.png", 600),
    "stamp-spicy.png": ("圓字章_辣_透明底.png", 320),
}


def small_png(src: Path, dst: Path, width: int):
    im = Image.open(src).convert("RGBA")
    box = im.getbbox()
    if box:
        im = im.crop(box)
    h = round(im.size[1] * width / im.size[0])
    im = im.resize((width, h), Image.LANCZOS)
    im.quantize(256, method=Image.Quantize.FASTOCTREE).save(dst, optimize=True)


def main():
    (OUT / "scene").mkdir(parents=True, exist_ok=True)
    (OUT / "mascot").mkdir(parents=True, exist_ok=True)
    for dst, name in SCENES.items():
        im = cover(Image.open(find(name)).convert("RGB"), 4, 5).resize((1200, 1500), Image.LANCZOS)
        im.save(OUT / "scene" / dst, "JPEG", quality=80, optimize=True, progressive=True)
    for dst, name in MASCOTS.items():
        small_png(find(name), OUT / "mascot" / dst, 640)
    for dst, (name, w) in MARKS.items():
        small_png(find(name), OUT / dst, w)
    print("done")


if __name__ == "__main__":
    main()
