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


# 每張照片碗（或盤）的位置，單位是原圖寬高的百分比：左、右、碗口頂、碗底。
# 阿寧 12/22「照片角度切齊」：照片拍的遠近不同，自動抓碗會被背景深淺和影子騙，所以人工標。
# 碗碰到照片邊的（標 0 或 100）真正寬度不知道，就用整張寬。碗口頂有用中間那條的鋼圈位置對過。
BOX = {
    "U2": (0, 100, 24, 78), "U3": (0, 100, 28, 90), "U4": (1, 96, 25, 75), "U5": (0, 100, 22, 76),
    "OP1": (6, 100, 22, 82), "OP2": (2, 100, 34, 90), "OP3": (7, 100, 23, 80), "OP4": (5, 95, 25, 78),
    "OP5": (0, 100, 16, 82), "OP6": (7, 96, 24, 77), "OP8": (5, 93, 23, 78), "OP9": (5, 92, 23, 77),
    "OP10": (5, 92, 24, 77), "OP11": (26, 90, 32, 77), "OP12": (5, 93, 24, 78), "OP13": (9, 90, 27, 77),
    "OP14": (9, 100, 27, 87), "OP22": (0, 100, 20, 82), "OP25": (12, 90, 27, 75), "OP27": (4, 97, 30, 81),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for code, stem in PHOTOS.items():
        im = Image.open(find(stem)).convert("RGB")
        l, r, t, b = BOX[code]
        # 直式 4:5：碗的寬度撐滿整張卡、碗口頂都在同一個高度（卡片高的 8%），一排看過去碗一樣大、碗口切齊
        w = round(im.width * (r - l) / 100)
        h = w * 5 // 4
        left = round(im.width * l / 100)
        top = round(max(0, min(im.height - h, im.height * t / 100 - h * 0.08)))
        sq = im.crop((left, top, left + w, top + h)).resize((SIZE, SIZE * 5 // 4), Image.LANCZOS)
        sq.save(OUT / f"{code}.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        print(code, stem, top)


if __name__ == "__main__":
    main()
