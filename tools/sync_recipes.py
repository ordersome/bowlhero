"""把 LINE 食譜機器人（~/Projects/wanwanxia-line）的食譜清單抄一份到 data/recipes.json。

官網只放菜名和一句介紹，點了開 LINE 拿完整食譜（阿寧 2026-12-22 選「只列菜名，全部導去 LINE」）。
所以這裡故意不抄食材和步驟：這個 repo 是公開的，完整食譜放進來等於公開了。
LINE 那邊改了食譜或介紹句，跑一次 python3 tools/sync_recipes.py 再 build。
"""
import json
from pathlib import Path

SRC = Path.home() / "Projects/wanwanxia-line/data"
OUT = Path(__file__).resolve().parent.parent / "data/recipes.json"

lib = json.loads((SRC / "recipes.json").read_text("utf-8"))
meta = json.loads((SRC / "recipe-meta.json").read_text("utf-8"))
recipes = lib["recipes"]
recipes = recipes if isinstance(recipes, list) else list(recipes.values())
top = meta.get("top", [])
rank = lambda r: (top.index(r["id"]) if r["id"] in top else len(top), r["id"])
shown = sorted((r for r in recipes if not r.get("hidden") and r.get("cat")), key=rank)
out = {
    "_說明": "由 tools/sync_recipes.py 從 LINE 食譜機器人抄過來，不要手改。只有菜名、介紹句、分類；完整食譜只在 LINE。",
    "source_built_at": lib.get("builtAt"),
    "categories": [{"id": c["id"], "name": c["name"]} for c in meta["categories"]],
    "recipes": [{"id": r["id"], "name": r["name"], "hook": r.get("hook", ""), "cat": r["cat"]} for r in shown],
}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
print(f"{len(out['recipes'])} 道 → {OUT}")
