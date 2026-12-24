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
    "A real, candid smartphone snapshot with the default camera app (HDR, sharp, 24mm main camera), taken by a friend sitting right next to her, about 60 cm away. "
    "Her face is large and close, nearly frontal, looking straight into the lens. Daytime: soft neutral window light falls on her face from the front, the window is reflected as a small "
    "pale rectangle in her pupils. Neutral white balance on the skin, not orange. Bright fair skin with a natural pink flush on the cheeks, fine real texture, a small soft highlight on the nose. "
    "Every hair strand crisp, thin bangs separated into fine strands, messy flyaway hairs on top of the head. The room behind stays detailed and cluttered, only slightly soft. "
    "No text overlay, no watermark. "
)
WOMAN = (
    "A fictional, entirely invented Japanese woman whose face does not resemble any real person or celebrity, a grown woman aged 32, the owner of a tiny snack bar. "
    "Pretty, elegant and gentle, approachable and sweet with calm grown-up charm. Dark brown long silky hair with light see-through bangs. "
    "Minimal natural makeup, soft peach blush, glossy rose-pink lips, fresh even skin, no moles, no beauty marks, no wrinkles, no smile lines, no eye bags. "
    "Black fine-knit turtleneck, thin gold necklace, tiny plain gold stud earrings, no other jewelry. "
)
CHIN = "She rests her cheek lightly on one hand, elbow on the counter. "
FACES = {
    "11": CHIN + "Soft oval face, gentle eyes, loose waves. A quiet, slightly teasing closed-lip smile. ",
    "12": CHIN + "Soft oval face, gentle eyes, loose waves. A natural happy smile showing her upper teeth. ",
    "13": CHIN + "Heart-shaped face, big calm eyes, loose waves. A small amused closed-lip smile, head tilted. ",
    "14": "Soft oval face, gentle eyes, loose waves. Both forearms on the counter, leaning in, a quiet closed-lip smile. ",
}
PLACE = (
    "Inside a small Japanese bar before opening time: worn wooden counter with visible grain, shelves of whisky bottles, open kitchen with hanging pans and a steel hood, "
    "ceiling air conditioner, green exit sign, paper napkin stand, folded hand towel, a glass of iced tea and a glass of water. "
)
FULL = "Head and shoulders fill most of the frame, vertical snapshot. "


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
