"""「スナックかぶ子」のママの全体像とアイコン案（スマホで撮ったような写真風）を Gemini で作る。icon/<案>.jpg に保存する（ある絵は作らない）。

ママは架空の人物。実在の人に似せない。はっきり大人に見える見た目にし、肌の露出や性的な見せ方はしない
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

# 指示を細かく書きすぎると不自然になる（瞳の反射・画面の時計などが写り込む）ので、短く書く
PHONE = "A candid photo of the woman who runs a tiny bar, standing behind her counter, taken on a phone by a customer sitting across the counter from her. Close, face large in the frame, looking at the lens. "
WOMAN = (
    "She is a fictional Japanese woman aged 32 who does not resemble any real person or celebrity: pretty, gentle, elegant. "
    "Dark brown long wavy hair with thin see-through bangs, light natural makeup, glossy rose-pink lips. Real, unretouched skin with natural texture, healthy and clear, no blemishes, no moles, no beauty filter. "
    "Black turtleneck, thin gold necklace, tiny gold stud earrings. "
)
CHIN = "Cheek resting on one hand. "
CHIN = "She leans on the counter from the inside, cheek resting on one hand. "
FACES = {
    "41": CHIN + "Soft oval face. Lips closed, only one corner of the mouth raised in a knowing half-smile, eyes straight at the camera. ",
    "42": CHIN + "Soft round face, gentle eyes. Lips closed, a warm teasing half-smile, eyes straight at the camera. ",
    "43": CHIN + "Heart-shaped face, big calm eyes. An amused smile as if she just heard something silly. ",
    "44": CHIN + "Soft oval face, gentle eyes, hair loosely tied back with bangs. Lips closed, a knowing half-smile. ",
}
PLACE = (
    "The bottle shelves are directly behind her in the dark, the wooden counter is between her and the camera with a customer's glass at the bottom edge. "
    "One warm yellow bulb lights her from the side. "
)
FULL = "Looks like a real everyday photo, not a studio portrait. Only the photograph itself, no phone screen interface. "


def main() -> int:
    jobs = {}
    for k, face in FACES.items():
        jobs[f"full-{k}"] = (PHONE + WOMAN + face + PLACE + FULL, "3:4")
    todo = {k: v for k, v in jobs.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(6) as ex:
        done = list(ex.map(lambda x: imagegen.generate(x[1][0], HERE / "icon" / f"{x[0]}.jpg", aspect=x[1][1], size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())
