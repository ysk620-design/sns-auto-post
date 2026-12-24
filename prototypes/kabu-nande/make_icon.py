"""「スナックかぶ子」のママの全体像とアイコン案（スマホで撮ったような写真風）を Gemini で作る。icon/<案>.jpg に保存する（ある絵は作らない）。

ママは架空の人物。実在の人に似せない。はっきり大人に見える見た目にし、肌の露出や性的な見せ方はしない
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

# スタジオ写真ではなく、常連さんがスマホで撮った1枚に見せる
PHONE = (
    "An ordinary, unedited smartphone photo, taken casually by a regular customer sitting at the counter, main camera about 26mm equivalent, "
    "close distance with slight wide-angle perspective, almost everything in focus, no studio lighting, no portrait-mode blur, no film look. "
    "Framing slightly off-center and a little tilted. Real skin texture with fine pores and a natural slight shine, a few flyaway hairs, slight high-ISO phone noise. "
    "No text overlay, no watermark. "
)
WOMAN = (
    "A fictional, entirely invented Japanese woman who does not resemble any celebrity, clearly a grown adult aged 29, the second-generation owner "
    "of a tiny snack bar, charming and pretty with a grown-up, relaxed, slightly teasing air. No moles, no beauty marks. "
    "Black fine-knit turtleneck, thin gold necklace, a small white Japanese turnip with green leaves as a dangling earring. "
)
FACES = {
    "a": "Slim oval face, almond-shaped slightly upturned eyes, black semi-long wavy hair with a side part tucked behind one ear, rose-red lipstick. ",
    "b": "Soft heart-shaped face, gently drooping eyes, dark brown collarbone-length hair with long side-swept bangs, muted red lipstick. ",
    "c": "Defined cheekbones, cool single-lidded eyes, glossy black chin-length bob, deep red lipstick. ",
}
PLACE = (
    "Late at night inside a small lived-in snack bar with six counter seats: wooden counter, shelves of whisky bottles with plain unreadable labels, "
    "a hand towel, an ice bucket, ordinary clutter. Dim amber lamps, dark corners. "
)
FULL = "She stands behind the counter, shown from the waist up, one elbow on the counter, looking into the phone with a small closed-lip smile. "
LIPS = (
    "Very tight close-up of only the lower half of her face: the top edge of the picture cuts across the middle of her nose, her eyes are outside the picture. "
    "Her closed, slightly teasing smile sits in the center and is about half as wide as the picture. The turnip earring is visible beside her jaw. "
    "The surroundings are dark; one warm counter lamp lights her lips and jaw clearly. "
)


def main() -> int:
    jobs = {}
    for k, face in FACES.items():
        jobs[f"full-{k}"] = (PHONE + WOMAN + face + PLACE + FULL, "3:4")
        jobs[f"lips-{k}"] = (PHONE + WOMAN + face + PLACE + LIPS, "1:1")
    todo = {k: v for k, v in jobs.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(lambda x: imagegen.generate(x[1][0], HERE / "icon" / f"{x[0]}.jpg", aspect=x[1][1], size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())
