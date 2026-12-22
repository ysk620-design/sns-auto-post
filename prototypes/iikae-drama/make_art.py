"""試作（言いかえ育児の会話リール）の場面の絵を Gemini で描く。1シートに縦長6コマをまとめて描かせて切り分ける。

使い方: python prototypes/iikae-drama/make_art.py   （GEMINI_API_KEY が必要。絵がある話は描かない）
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

COLS, ROWS = 3, 2


def prompt(story: dict) -> str:
    lines = "\n".join(f"Panel {i}: {p}." for i, p in enumerate(story["panels"], 1))
    return (
        f"A picture sheet laid out as a strict grid of {COLS} columns and {ROWS} rows: exactly six equal tall portrait "
        "panels (each 9:16, much taller than wide), separated by plain white gutters of equal width. Panels are read "
        "left to right, top row first. No panel spans more than one cell. "
        f"Art style for every panel: {imagegen.ICON_STYLES['clay']}, full detailed scene filling the whole panel. "
        f"Every panel shows {story['place']}. Recurring characters, drawn exactly the same in every panel they appear in: "
        f"{story['cast']}. Facial expressions are big and easy to read on a small phone. Composition rule for "
        "every panel: the camera is pulled back and slightly low, so the top 35 percent of the panel is only empty wall, "
        "curtain or ceiling, and NO head or face enters that top area; all faces are between 38 and 62 percent of the "
        "panel height, fully visible; the bottom 30 percent is simple floor or bedding because captions go there. No speech bubbles. Do not depict any real, identifiable person or brand.\n" + lines)


def main() -> int:
    bad = 0
    for name, story in json.loads((HERE / "panels.json").read_text(encoding="utf-8")).items():
        out = [HERE / "art" / f"{name}-{i}.jpg" for i in range(1, 7)]
        if all(p.exists() for p in out):
            continue
        pieces = []
        for attempt in range(2):
            sheet = HERE / "art" / f"{name}-sheet.jpg"
            if not imagegen.generate(prompt(story), sheet, aspect="4:5", size="4K", kind="comic"):
                break
            pieces = imagegen.slice_grid(sheet, COLS, ROWS)
            print(f"{name}: {attempt + 1}回目、{len(pieces)}コマに切り分け")
            if len(pieces) == 6:
                break
        if len(pieces) != 6:
            bad += 1
            continue
        sheet.unlink()
        for piece, path in zip(pieces, out):
            print(path.name, piece.size)
            piece.save(path, quality=90)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
