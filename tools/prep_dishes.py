"""把定版棚拍菜品照裁成菜單用的直式 4:5 小圖，輸出到 assets/img/menu/<代碼>.jpg。

用法：python3 tools/prep_dishes.py
來源：素材包 03_菜品照/棚拍照_有背景（跟 04｜菜品實拍 的 hf_ 照片同一批）。
代碼和菜名的對照照 04｜菜品實拍/菜名對照.md；對外菜名以店內菜名小卡為準。
iCloud 資料夾會改名，所以用檔名在 iCloud 底下找，不寫死路徑。
沒列在這裡的菜（還沒有棚拍照），菜單上會用柑仔蜜菜名字卡代替。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "menu"
ICLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"

# 菜單代碼 → 棚拍照檔名（不含 .png）
PHOTOS = {
    "U2": "蔥爆牛肉高麗菜",
    "U3": "沙茶豬肉空心菜蓋飯",
    "U4": "沙茶牛肉空心菜蓋飯",
    "U5": "香腸炒飯",  # 菜名對照.md 標「推定」
    "OP1": "辣椒炒肉",
    "OP2": "番茄炒蛋",
    "OP3": "塔香三杯雞",
    "OP4": "客家老梅香骨",
    "OP5": "糖醋里肌",
    "OP6": "醬爆牛肉",
    "OP8": "客家小炒",
    "OP9": "肉餅蒸雞蛋",
    "OP10": "樹子蒸鱸魚",
    "OP11": "脆筍排骨湯",
    "OP12": "蒜蓉鮮蝦粉絲煲",
    "OP13": "千層白菜",
    "OP14": "油潑花枝扯麵",
    "OP22": "高湯高麗菜",
    "OP25": "麻婆豆腐",
    "OP27": "蒜苗炒臘肉",
}
SIZE = 640


def find(stem: str) -> Path:
    hits = sorted(ICLOUD.glob(f"*碗碗俠*/**/棚拍照_有背景/**/{stem}.png"))
    if not hits:
        raise SystemExit(f"找不到 {stem}.png")
    return hits[0]


def bowl_box(im: Image.Image):
    """找碗的範圍：比背景深或顏色比較飽和的地方（菜、鋼碗邊、字、綠邊盤）。"""
    small = im.convert("RGB").resize((im.width // 8, im.height // 8))
    hsv = small.convert("HSV")
    w, h = small.size
    xs, ys = [], []
    px, pv = small.load(), hsv.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < 170 or pv[x, y][1] > 70:
                xs.append(x)
                ys.append(y)
    xs.sort()
    ys.sort()
    k = lambda arr, q: arr[min(len(arr) - 1, int(len(arr) * q))]
    return [v * 8 for v in (k(xs, .01), k(ys, .01), k(xs, .99), k(ys, .99))]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for code, stem in PHOTOS.items():
        im = Image.open(find(stem)).convert("RGB")
        x0, y0, x1, y1 = bowl_box(im)
        # 直式 4:5，寬度用整張照片，上下以碗為中心（影子在右下，中心略往上抓）
        w = im.width
        h = w * 5 // 4
        cy = y0 + int((y1 - y0) * 0.47)
        top = max(0, min(im.height - h, cy - h // 2))
        sq = im.crop((0, top, w, top + h)).resize((SIZE, SIZE * 5 // 4), Image.LANCZOS)
        sq.save(OUT / f"{code}.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        print(code, stem, top)


if __name__ == "__main__":
    main()
