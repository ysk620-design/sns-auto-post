"""投稿データ（queue/<アカウント>/<フォルダ>/post.json）の読み込みと選び方。"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import art, bamen, config, motion, pick, story

PACKAGE_DIR = Path(__file__).resolve().parent


@dataclass
class Post:
    folder: Path
    data: dict

    @classmethod
    def load(cls, folder: Path) -> "Post":
        folder = Path(folder)
        return cls(folder, json.loads((folder / "post.json").read_text(encoding="utf-8")))

    @property
    def id(self) -> str:
        return self.folder.name

    @property
    def account(self) -> str:
        return self.data.get("account") or self.folder.parent.name

    @property
    def date(self) -> date | None:
        try:
            return date.fromisoformat(str(self.data.get("date", "")))
        except ValueError:
            return None

    def slide_files(self) -> list[Path]:
        return sorted(self.folder.glob("slide*.jpg"))

    def render_info(self) -> dict:
        path = self.folder / "render.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def needs_render(self, account_cfg: dict) -> bool:
        """画像がまだ無いか、投稿データ・デザインが変わって作り直しが必要か。"""
        if story.is_story(self.data):
            from .story import build

            return build.needs_render(self.folder, self.data, account_cfg)
        if self.render_info().get("hash") != render_hash(self.data, account_cfg):
            return True
        if quiz_reel_wanted(self.data, account_cfg) and not (self.folder / "reel.mp4").exists():
            return True
        if motion.is_motion(self.data) and not (self.folder / "reel.mp4").exists():
            return True
        if is_movie(self.data):
            return len(self.slide_files()) != 1
        from . import zukan

        if zukan.needs_reel(self.folder, self.data, self.render_info()):
            return True
        return len(self.slide_files()) != len(self.data.get("slides", []))


def is_movie(data: dict) -> bool:
    """完成した動画（投稿フォルダの reel.mp4）をそのまま出すリールか。"""
    return data.get("type") == "reel_only" and data.get("reel_style") == "movie"


def quiz_reel_wanted(data: dict, account_cfg: dict) -> bool:
    """テスト回のクイズリールを、画像と一緒に作っておくか。"""
    return (data.get("reel_style") == "quiz" and bool((account_cfg.get("reel") or {}).get("enabled"))
            and data.get("reel", True) is not False)


def _fingerprint(names: tuple[str, ...]) -> str:
    h = hashlib.sha256()
    for name in names:
        h.update((PACKAGE_DIR / name).read_bytes())
    return h.hexdigest()[:12]


def template_fingerprint() -> str:
    """デザイン（templates.py と style.css など）が変わったら作り直すための指紋。"""
    return _fingerprint(("templates.py", "style.css", "cover_art.py", "pop.py", "pop.css", "zukan.py"))


def quiz_fingerprint() -> str:
    """クイズリールの作り方が変わったら、テスト回だけ作り直すための指紋。"""
    return _fingerprint(("quizreel.py", "readtime.py"))


def render_hash(data: dict, account_cfg: dict) -> str:
    payload = {
        "slides": data.get("slides"),
        "no": data.get("no"),
        "pr": bool(data.get("pr", False)),
        "theme": account_cfg.get("theme"),
        "series": account_cfg.get("series"),
        "display_handle": account_cfg.get("display_handle"),
        "matome_follow": account_cfg.get("matome_follow"),
        "template": template_fingerprint(),
    }
    if account_cfg.get("pop_tone"):
        payload["pop_tone"] = account_cfg["pop_tone"]
    if account_cfg.get("grid_cover"):
        payload["grid_cover"] = {"on": True, "data": data.get("grid_cover"), "code": _fingerprint(("gridcover.py",))}
        if account_cfg.get("grid_cover_theme"):
            payload["grid_cover"]["theme"] = account_cfg["grid_cover_theme"]
    if any(isinstance(s, dict) and s.get("layout") in art.POP_LAYOUTS for s in data.get("slides") or []):
        # 絵（アイコン・背景）があとからできたら作り直す
        payload["art"] = art.state(data, account_cfg)
    if pick.is_pick(data):
        payload["pick"] = pick.state(data, account_cfg)
    if bamen.is_bamen(data):
        payload["bamen"] = bamen.state(data)
    if motion.is_motion(data):
        payload["motion"] = motion.state(data, account_cfg)
    if data.get("reel_style") == "quiz":
        payload["quiz_reel"] = {"style": "quiz", "questions": data.get("reel_questions"), "title": data.get("reel_title"),
                                "on": quiz_reel_wanted(data, account_cfg), "code": quiz_fingerprint()}
    if is_movie(data):
        payload["movie"] = {"cover_at": data.get("cover_at", 0)}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def compose_caption(data: dict) -> str:
    """Instagramに載せるキャプション（PR表記・本文・ハッシュタグ）。"""
    body = str(data.get("caption", "")).strip()
    if data.get("pr"):
        body = "【PR】\n" + body
    tags = " ".join(data.get("hashtags", []))
    return f"{body}\n\n{tags}" if tags else body


def compose_reel_caption(data: dict, account_cfg: dict) -> str:
    """リールに載せるキャプション。アカウントの reel.caption_suffix（音声のクレジットなど）を最後に足す。"""
    suffix = str((account_cfg.get("reel") or {}).get("caption_suffix", "")).strip()
    caption = compose_caption(data)
    return f"{caption}\n\n{suffix}" if suffix else caption


def with_bgm_credit(caption: str, folder: Path) -> str:
    """リールで使った曲の表記（CC BY など、表記が必要な曲だけ）をキャプションの最後に足す。"""
    from . import music

    line = music.credit(folder)
    return f"{caption}\n\n{line}" if line else caption


def same_caption(posted: str | None, caption: str) -> bool:
    """Instagram にある投稿のキャプションが、この投稿のものか（最後の曲の表記はあってもなくてもよい）。"""
    posted, caption = (posted or "").strip(), caption.strip()
    return posted == caption or posted.startswith(caption + "\n\n♪ BGM: ")


def list_queue(account: str, root: Path = config.ROOT) -> list[Post]:
    folder = config.queue_dir(root) / account
    if not folder.is_dir():
        return []
    items = [Post.load(p) for p in folder.iterdir() if (p / "post.json").is_file()]
    # 日付の順。同じ日に2本あるときはフォルダ名の順
    return sorted(items, key=lambda p: (str(p.data.get("date", "")), p.id))


def all_queue_posts(root: Path = config.ROOT) -> list[Post]:
    return [Post.load(p.parent) for p in sorted(config.queue_dir(root).glob("*/*/post.json"))]


def next_post(account: str, today: date, root: Path = config.ROOT) -> Post | None:
    """今日投稿してよい投稿のうち、一番古いもの。"""
    for post in list_queue(account, root):
        if post.data.get("type") == "reel_only":
            continue  # リールだけの投稿は、決まった時刻に別で出す（publish.find_due_reel_only）
        if post.date and post.date <= today:
            return post
    return None


def posted_on(account: str, day: date, root: Path = config.ROOT) -> bool:
    folder = config.posted_dir(root) / account
    if not folder.is_dir():
        return False
    for path in folder.glob("*/published.json"):
        try:
            info = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if info.get("posted_date") == day.isoformat():
            return True
    return False
