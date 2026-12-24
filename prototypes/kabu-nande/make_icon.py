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
PHONE = "A candid photo of a woman at a bar counter, taken on a phone by the friend sitting next to her. Close, face large in the frame, looking at the lens. "
WOMAN = (
    "She is a fictional Japanese woman aged 32 who does not resemble any real person or celebrity: pretty, gentle, elegant. "
    "Dark brown long wavy hair with thin see-through bangs, light natural makeup, glossy rose-pink lips. Real, unretouched skin with natural texture and slight unevenness, no beauty filter. "
    "Black turtleneck, thin gold necklace, tiny gold stud earrings. "
)
CHIN = "Cheek resting on one hand. "
FACES = {
    "31": "Soft oval face. Leaning toward the camera, head tilted, soft closed-lip smile. ",
    "32": "Soft oval face, very long hair. Leaning in close, head slightly tilted, quiet teasing closed-lip smile. ",
    "33": CHIN + "Soft oval face. Head tilted, quiet teasing closed-lip smile. ",
    "34": CHIN + "Soft oval face, very long hair. Natural small smile. ",
}
PLACE = (
    "A small dim wooden bar in Japan, whisky bottles on dark wood shelves, open kitchen, paper napkins and a glass of iced tea on the counter. "
    "The room is dark; one ordinary ceiling light falls softly on her face. "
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
