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
    "A fictional, entirely invented Japanese woman who does not resemble any celebrity, a grown adult aged 27, who runs a tiny snack bar. "
    "Very cute and pretty, bright and approachable with a hint of grown-up charm. Soft rounded cheeks, big clear eyes, smooth fresh skin with a healthy blush, "
    "no moles, no beauty marks, no wrinkles, no smile lines, no eye bags. "
    "Black fine-knit turtleneck, thin gold necklace with a small pendant, tiny plain gold stud earrings, no other jewelry. "
)
LONG = "Black semi-long softly wavy hair with thin see-through bangs, glossy rose-red lips. "
FACES = {
    "1": LONG + "Round friendly eyes. A quiet closed-lip smile, head slightly tilted. ",
    "2": LONG + "Gently drooping eyes. A happy smile showing her upper teeth. ",
    "3": "Dark brown collarbone-length hair with side-swept bangs, gently drooping eyes, glossy red lips. A teasing closed-lip smile, chin resting on one hand. ",
    "4": "Dark brown collarbone-length hair with side-swept bangs, big almond eyes, glossy coral-red lips. A soft smile with lips slightly parted. ",
    "5": "Black hair in a loose low bun with thin bangs and a few loose strands around the face, round eyes, glossy red lips. A closed-lip smile. ",
    "6": "Ash-brown soft bob with thin bangs, cat-like eyes, glossy cherry-red lips. A mischievous closed-lip smile. ",
}
PLACE = (
    "Evening inside a small lived-in bar: wooden counter, shelves of whisky bottles with plain unreadable labels, a glass of iced tea, "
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
