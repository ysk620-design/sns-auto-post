"""理性テストのアイコン案の絵を作る（試作。main には入れない）。"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

BASE = ("Square candid photo snapped on a smartphone by a friend at the next seat in a dim bar with dark wine-red seats. Very tight "
        "close-up, the face fills the frame. A fictional pretty Japanese woman aged 28, clearly adult, dark brown hair with light wispy "
        "bangs, natural makeup, softly flushed cheeks, wine-red turtleneck knit. {pose}. Soft whitish light on her face, "
        "dark background, real skin. Eyes near the centre of the picture. No rings, no text. Does not resemble any real person.")
POSES = {
    "r1": "She covers her face with both hands, laughing shyly, and one bright smiling eye peeks through her parted fingers",
    "r2": "She hides her nose and mouth behind both hands, and her two bright eyes, curved from smiling, look at the camera",
    "r3": "She pulls the high collar of her knit up over her mouth and nose with her fingertips, smiling with her eyes at the camera",
    "r4": "She hides half of her face behind one hand; one bright eye and the corner of a shy smile can be seen",
    "r5": "She holds a small cocktail menu card over the lower half of her face and peeks over it with bright, mischievous eyes",
    "r6": "Shy after being teased, she hides behind the long knit sleeve over her hand, and looks sideways at the camera with one eye, smiling",
    "s1": "She has pulled the high collar of her knit up over her mouth and most of her nose with her fingertips, only her bright eyes and bangs show, "
          "eyes open and softly smiling at the camera, a calm grown-up woman with only a hint of blush",
    "s2": "She hides behind the high collar of her knit, pulled up over her mouth and nose, head tilted a little, looking up at the camera with "
          "big bright teasing eyes, a grown-up woman, very light blush",
    "s3": "She holds up the high collar of her knit over her mouth and nose with one hand, chin tucked in, glancing sideways at the camera with "
          "bright eyes as if keeping a secret, a grown-up woman, very light blush",
}


def run(job):
    name, pose = job
    out = HERE / "art" / f"{name}.jpg"
    if not out.exists():
        imagegen.generate(BASE.format(pose=pose), out, aspect="1:1", size="1K", kind="comic", models=["gemini-nano-banana-2.1"])


with ThreadPoolExecutor(6) as ex:
    list(ex.map(run, POSES.items()))
