"""把 iCloud 的菜品照和 Logo 裁切、壓縮成網站用的圖，輸出到 assets/img/。

用法：python3 tools/prep_images.py
iCloud 資料夾會改名，所以用檔名在 iCloud 底下找，不寫死路徑。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
ICLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"


def find(name_glob: str) -> Path:
    hits = sorted(ICLOUD.glob(f"*碗碗俠*/**/{name_glob}"))
    if not hits:
        raise SystemExit(f"找不到 {name_glob}")
    return hits[0]


def dish_dir() -> Path:
    hits = [p for p in ICLOUD.glob("*碗碗俠*/*菜品實拍*") if p.is_dir()]
    if not hits:
        raise SystemExit("找不到 菜品實拍 資料夾")
    return hits[0]


def crop_ratio(im: Image.Image, rw: int, rh: int, cy: float = 0.5) -> Image.Image:
    w, h = im.size
    if w / h > rw / rh:
        nw = int(h * rw / rh)
        x = (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = int(w * rh / rw)
    y = int((h - nh) * cy)
    return im.crop((0, y, w, y + nh))


def save_jpg(im: Image.Image, path: Path, size, q=78):
    im = im.convert("RGB").resize(size, Image.LANCZOS)
    im.save(path, "JPEG", quality=q, optimize=True, progressive=True)


# 菜品照：照檔名排序後的序號（1 起算），對應網站用到的幾張
PORTRAIT = [3, 5, 7, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 23, 24, 25]
SQUARE = [5, 15, 20]
HERO = [24, 3, 11, 23]


def make_emblem():
    """吉祥物圓章：用定版素材包的透明底章圖，取上面的圓圈、四邊留邊，鋪鮮蔬綠底，正方形。

    只重做這一張：python3 -c "import sys; sys.path.insert(0, 'tools'); import prep_images; prep_images.make_emblem()"
    """
    im = Image.open(find("碗碗俠章_透明底.png")).convert("RGBA")
    side = im.width
    im = im.crop((0, 5, side, side + 5))  # 圓圈在 y 90～2886，下面是標準字，不取
    sq = Image.new("RGBA", im.size, (0, 104, 46, 255))
    sq.alpha_composite(im)
    sq = sq.convert("RGB")
    for name, px in (("emblem.png", 720), ("apple-touch-icon.png", 180), ("favicon.png", 64)):
        sq.resize((px, px), Image.LANCZOS).save(OUT / name, optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in dish_dir().iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    for n in PORTRAIT:
        im = Image.open(files[n - 1])
        save_jpg(crop_ratio(im, 4, 5), OUT / f"dish-{n:02d}.jpg", (800, 1000))
    for n in SQUARE:
        im = Image.open(files[n - 1])
        save_jpg(crop_ratio(im, 1, 1), OUT / f"dish-{n:02d}-sq.jpg", (960, 960))
    for n in HERO:
        im = Image.open(files[n - 1])
        save_jpg(crop_ratio(im, 4, 5), OUT / f"hero-{n:02d}.jpg", (1200, 1500), q=76)

    make_emblem()

    logo = Image.open(find("頭像_綠底_含字.png")).convert("RGB")
    # 招牌字：白字綠底 → 依亮度轉成透明底的綠字與白字兩版（不重畫字形）
    word = logo.crop((285, 765, 748, 915))
    bg = (31, 86, 50)
    w, h = word.size
    green = Image.new("RGBA", (w, h))
    white = Image.new("RGBA", (w, h))
    px = word.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            a = max(0.0, min(1.0, (min(r, g, b) - bg[0]) / (255 - bg[0])))
            A = int(a * 255)
            green.putpixel((x, y), (31, 86, 50, A))
            white.putpixel((x, y), (255, 255, 255, A))
    green.save(OUT / "wordmark-green.png", optimize=True)
    white.save(OUT / "wordmark-white.png", optimize=True)
    print("done", len(list(OUT.iterdir())), "files")


if __name__ == "__main__":
    main()
