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
    "A fictional, entirely invented Japanese woman whose face does not resemble any real person or celebrity, a grown woman aged 32, the owner of a tiny snack bar. "
    "Strikingly beautiful, glamorous and elegant, with calm grown-up charm and a warm, slightly teasing expression. Polished evening makeup, smooth healthy skin, "
    "no moles, no beauty marks, no wrinkles, no deep smile lines, no eye bags. "
    "Black fine-knit turtleneck, thin gold necklace, tiny plain gold stud earrings, no other jewelry. "
)
FACES = {
    "1": "Long glossy black hair in loose waves, side part, deep rose lipstick. A quiet closed-lip smile. ",
    "2": "Black hair in an elegant loose low bun with a few strands around the face, glossy red lipstick. A quiet closed-lip smile. ",
    "3": "Long dark brown wavy hair swept over one shoulder, glossy red lipstick. Chin resting lightly on one hand, a teasing closed-lip smile. ",
    "4": "Straight long black hair tucked behind one ear, glossy wine-red lipstick. A soft smile showing a little of her upper teeth. ",
    "5": "Shoulder-length chestnut brown hair with soft curls and long side bangs, glossy rose-red lipstick. A gentle closed-lip smile. ",
    "6": "Black hair in a half-up style with soft waves and light bangs, glossy red lipstick. A playful closed-lip smile. ",
}
PLACE = (
    "Late evening inside a small lived-in bar: wooden counter, shelves of whisky bottles with plain unreadable labels, a glass of iced tea, "
    "a paper napkin stand, ordinary clutter. Warm soft even light on her face, no harsh flash, dimmer background. "
)
FULL = "She sits at the counter leaning toward the phone, head and shoulders filling most of the frame, face turned almost straight to the camera, looking into the lens. "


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
