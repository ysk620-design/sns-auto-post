"""キャラ「かぶ姉」の案を Gemini で描く。chara/<案>.jpg に保存する（GEMINI_API_KEY が必要。ある絵は描かない）。"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

BASE = (
    "Original mascot character for a friendly Japanese account that explains stock market news. An adult Japanese woman in her "
    "late twenties, smart, calm and a little mischievous, like a reliable older sister. Black hair with a small round bun shaped like "
    "a white Japanese turnip with two green leaves on top (her trademark). Black turtleneck and a mustard yellow jacket, modest "
    "office-casual clothes. Bust-up, centered, simple silhouette that is easy to recognize when tiny, plain flat bright yellow "
    "background (#ffc800), no other objects unless stated. Do not depict any real, identifiable person. "
)
ANIME = "Style: clean modern Japanese flat illustration, bold black outlines, limited palette of yellow, black, white and a touch of green. "
CLAY = f"Style: {imagegen.ICON_STYLES['clay']}. "
DESIGNS = {
    "a-face": ANIME + "She looks at the viewer with a knowing half smile and one eyebrow raised, one finger up as if saying 'but wait'.",
    "b-secret": ANIME + "Her eyes are never visible: her long straight bangs cover both eyes completely, only the tip of the nose and a small "
                "confident smile show. She holds a folded newspaper under her chin. Mysterious but friendly.",
    "c-clay": CLAY + "Cute 3D figure with a big head and simple face, round black glasses, a gentle confident smile, one hand on her chin.",
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "chara" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(lambda x: imagegen.generate(BASE + x[1], HERE / "chara" / f"{x[0]}.jpg", kind="comic"), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())
