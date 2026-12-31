"""ほかのアカウント（ビジネス／クリエイター）の公開データを集めて、暗号化して渡す。

Instagram の「ビジネス発見」の仕組みで、フォロワー数と、投稿ごとのいいね数・コメント数・
日時・種類・キャプションと、リールの再生数（view_count）を取る。保存数やリーチなど、本人しか見られない数字は取れない。
個人アカウントのデータも取れない。

公開リポジトリなので、調べたアカウント名や数字は、ログにもリポジトリにも読める形で残さない。
- 調べるアカウントと公開鍵は、ワークフローを実行するときの入力で渡す（ログには出ない）
- 結果は渡された公開鍵で暗号化して、research-data ブランチに置く（毎回上書き）
- 読めるのは、秘密鍵を持っている人（調査を頼んだ Claude）だけ

使い方（Claude 側）:
  1. python -m autopost.research keygen /tmp/research-key
     → 鍵を作り、公開鍵（base64）を表示する。秘密鍵はコミットしない
  2. GitHub Actions の「他アカウント調査」（research.yml）を実行する
     入力：targets（ユーザーネームをカンマ区切り）、pubkey（1の公開鍵）、request_id（任意の英数字）
  3. research-data ブランチの meta.json・key.enc・data.enc を取り出して
     python -m autopost.research decrypt /tmp/research-key <取り出したフォルダ>
     → 集めたデータ（JSON）を表示する

プロフィールの見た目（アイコン・名前・自己紹介・投稿一覧の表紙）：
  mode を "looks" にすると、enabled の自分のアカウント全部と targets のアカウントについて、公式APIが返す
  アイコンと最近12件の表紙の画像を中身ごと集めて、同じように暗号化する。見比べるためだけに使い、
  他アカウントの画像は投稿・リポジトリ・プルリクエストに載せない。

結果をもとに書く投稿方針などには、ほかのアカウントの名前やキャプションを書き写さない。

自分のアカウントの分析（週1回の報告用）：
  ワークフローの入力 mode を "insights" にすると、targets は使わず、enabled のアカウントそれぞれの
  リーチ・保存数・シェア数などのインサイトを集めて、同じように暗号化する（days で集める日数を指定）。
  インサイトの数字も、ファイル・ログ・プルリクエストには書かない。

ハッシュタグの人気投稿（**今は使えない**。2026-12-22 に試したら、Meta の審査「Instagram Public Content Access」が必要というエラーになった）：
  mode を "hashtags" にすると、targets にハッシュタグ（# なし、カンマ区切り、1回5個まで）を渡して、
  公式APIのハッシュタグ検索で、それぞれの人気投稿（top_media）を最大25件ずつ取り、同じように暗号化する。
  インスタの決まりで、1つのアカウントが調べられるハッシュタグは7日間で30個まで。量は控えめにする
  （以前、他アカウントのデータを多く集めてブロックされた）。取れるのはキャプション・いいね数・コメント数・
  種類・日時・URLだけで、投稿者の名前は取れない。分かったことは名前を出さずに傾向だけを書く。

競合のリールの見せ方（冒頭の画面・字幕・テンポ）：
  mode を "videos" にすると、targets のアカウント（1回5個まで）の最近の投稿 limit 件のうち、動画が返るリールから
  再生数の多い3本ずつを選び、公式APIが返す動画（media_url）からコマを抜き出した一覧画像を作って、同じように暗号化する
  （結果の JSON の sheet が base64 の JPEG）。動画そのものは残さない。画像も分析に使うだけで、
  投稿・リポジトリ・プルリクエストに載せない。著作権のある音源などを使ったリールは動画が返らない
  （2026-12-22 に確認）。何本中何本が返ったかは reels_seen・reels_with_video に残す。
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path

from . import config
from .instagram import Client, InstagramError

PROFILE_FIELDS = "username,name,biography,followers_count,follows_count,media_count"
MEDIA_FIELDS = "timestamp,media_type,media_product_type,like_count,comments_count,caption,permalink"
# 他アカウントのリールの再生数。view_count が使えない場合は、これ抜きで取り直す
MEDIA_FIELDS_VIEWS = MEDIA_FIELDS + ",view_count"
MAX_TARGETS = 30
MAX_HASHTAGS = 5
MAX_VIDEO_TARGETS = 5
VIDEOS_PER_ACCOUNT = 3
MAX_VIDEO_BYTES = 200 * 1024 * 1024
HASHTAG_MEDIA_FIELDS = "id,caption,media_type,like_count,comments_count,permalink,timestamp"
OAEP = ["-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256"]
CIPHER = ["-aes-256-cbc", "-pbkdf2", "-iter", "100000"]


def _openssl(*args: str) -> None:
    subprocess.run(["openssl", *args], check=True, capture_output=True)


# ---------- 鍵と暗号化 ----------

def keygen(key_dir: Path) -> str:
    key_dir.mkdir(parents=True, exist_ok=True)
    priv, pub = key_dir / "priv.pem", key_dir / "pub.pem"
    _openssl("genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:3072", "-out", str(priv))
    os.chmod(priv, 0o600)
    _openssl("pkey", "-in", str(priv), "-pubout", "-out", str(pub))
    return base64.b64encode(pub.read_bytes()).decode()


def encrypt(data: bytes, pub_pem: bytes, out_dir: Path) -> None:
    """data を AES で暗号化し、その鍵を公開鍵（RSA-OAEP）で暗号化する。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "pub.pem").write_bytes(pub_pem)
        (tmp / "key.txt").write_text(secrets.token_hex(32))
        (tmp / "data.bin").write_bytes(data)
        _openssl("pkeyutl", "-encrypt", "-pubin", "-inkey", str(tmp / "pub.pem"), *OAEP,
                 "-in", str(tmp / "key.txt"), "-out", str(out_dir / "key.enc"))
        _openssl("enc", *CIPHER, "-salt", "-in", str(tmp / "data.bin"),
                 "-out", str(out_dir / "data.enc"), "-pass", f"file:{tmp / 'key.txt'}")


def decrypt(priv_pem: Path, in_dir: Path) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _openssl("pkeyutl", "-decrypt", "-inkey", str(priv_pem), *OAEP,
                 "-in", str(in_dir / "key.enc"), "-out", str(tmp / "key.txt"))
        _openssl("enc", "-d", *CIPHER, "-in", str(in_dir / "data.enc"),
                 "-out", str(tmp / "data.bin"), "-pass", f"file:{tmp / 'key.txt'}")
        return (tmp / "data.bin").read_bytes()


# ---------- データ集め ----------

def parse_targets(text: str) -> list[str]:
    names = []
    for raw in re.split(r"[\s,、]+", text or ""):
        name = raw.strip().lstrip("@").lower()
        if re.fullmatch(r"[a-z0-9._]{1,30}", name) and name not in names:
            names.append(name)
    return names[:MAX_TARGETS]


def fetch_account(client: Client, ig_user_id: str, username: str, limit: int) -> dict:
    try:
        return _fetch_account(client, ig_user_id, username, limit, MEDIA_FIELDS_VIEWS)
    except InstagramError as e:
        if "view_count" not in str(e):  # 相手が見つからない・回数の上限などでは取り直さない
            raise
        return _fetch_account(client, ig_user_id, username, limit, MEDIA_FIELDS)


def _fetch_account(client: Client, ig_user_id: str, username: str, limit: int, media_fields: str) -> dict:
    profile: dict | None = None
    media: list[dict] = []
    after = None
    while len(media) < limit:
        n = min(50, limit - len(media))
        edge = f"media.after({after}).limit({n})" if after else f"media.limit({n})"
        fields = f"business_discovery.username({username}){{{PROFILE_FIELDS},{edge}{{{media_fields}}}}}"
        bd = client._call("GET", ig_user_id, {"fields": fields}).get("business_discovery") or {}
        if profile is None:
            profile = {k: bd.get(k) for k in PROFILE_FIELDS.split(",")}
        page = bd.get("media") or {}
        items = page.get("data") or []
        media.extend(items)
        after = ((page.get("paging") or {}).get("cursors") or {}).get("after")
        if not items or not after:
            break
    profile = profile or {"username": username}
    profile["media"] = media[:limit]
    return profile


def collect(client: Client, ig_user_id: str, usernames: list[str], limit: int) -> dict:
    accounts = []
    for name in usernames:
        try:
            accounts.append({"ok": True, **fetch_account(client, ig_user_id, name, limit)})
        except InstagramError as e:
            accounts.append({"ok": False, "username": name, "error": str(e)[:300]})
    return {"fetched_at": config.now_jst().isoformat(timespec="seconds"), "accounts": accounts}


def pick_reels(media: list[dict], n: int = VIDEOS_PER_ACCOUNT) -> list[dict]:
    """再生数の多い順にリールを n 本選ぶ（再生数が取れないときは、いいね数で比べる）。"""
    reels = [m for m in media if m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO"]
    return sorted(reels, key=lambda m: (m.get("view_count") or 0, m.get("like_count") or 0), reverse=True)[:n]


def contact_sheet(video_url: str) -> bytes:
    """動画を一時的に落とし、冒頭3秒（0.5秒おき6コマ）と、そのあと（3秒おき12コマ）を並べた1枚の JPEG にする。"""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "v.mp4", Path(tmp) / "s.jpg"
        with urllib.request.urlopen(video_url, timeout=60) as r:
            src.write_bytes(r.read(MAX_VIDEO_BYTES))
        pick = "select='if(lt(t,3),isnan(prev_selected_t)+gte(t-prev_selected_t,0.5),gte(t-prev_selected_t,3))'"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf",
                        f"{pick},scale=270:480:force_original_aspect_ratio=decrease,"
                        "pad=270:480:(ow-iw)/2:(oh-ih)/2,tile=6x3:padding=6",
                        "-fps_mode", "vfr", "-frames:v", "1", "-q:v", "4", str(out)],
                       check=True, capture_output=True, timeout=120)
        return out.read_bytes()


def collect_videos(client: Client, ig_user_id: str, usernames: list[str], limit: int) -> dict:
    accounts = []
    for name in usernames[:MAX_VIDEO_TARGETS]:
        try:
            profile = _fetch_account(client, ig_user_id, name, limit, MEDIA_FIELDS_VIEWS + ",media_url")
        except InstagramError as e:
            accounts.append({"ok": False, "username": name, "error": str(e)[:300]})
            continue
        reels = []
        media = profile.pop("media")
        available = [m for m in media if m.get("media_url")]
        for m in pick_reels(available):
            try:
                m["sheet"] = base64.b64encode(contact_sheet(m.pop("media_url"))).decode()
            except (OSError, subprocess.SubprocessError) as e:
                m["sheet_error"] = type(e).__name__  # URL が混じらないよう、種類だけを残す
            reels.append(m)
        accounts.append({"ok": any("sheet" in m for m in reels), **profile, "media": reels,
                         "reels_seen": len(pick_reels(media, limit)),
                         "reels_with_video": len(pick_reels(available, limit))})
    return {"fetched_at": config.now_jst().isoformat(timespec="seconds"), "accounts": accounts}


def parse_hashtags(text: str) -> list[str]:
    tags = []
    for raw in re.split(r"[\s,、]+", text or ""):
        tag = raw.strip().lstrip("#")
        if tag and len(tag) <= 50 and tag not in tags:
            tags.append(tag)
    return tags[:MAX_HASHTAGS]


def collect_hashtags(client: Client, ig_user_id: str, tags: list[str], limit: int = 25) -> dict:
    """ハッシュタグごとに人気投稿を取る。"""
    out = []
    for tag in tags:
        try:
            found = client._call("GET", "ig_hashtag_search", {"user_id": ig_user_id, "q": tag}).get("data") or []
            if not found:
                out.append({"ok": False, "tag": tag, "error": "見つからない"})
                continue
            resp = client._call("GET", f"{found[0]['id']}/top_media",
                                {"user_id": ig_user_id, "fields": HASHTAG_MEDIA_FIELDS, "limit": limit})
            out.append({"ok": True, "tag": tag, "media": resp.get("data") or []})
        except InstagramError as e:
            out.append({"ok": False, "tag": tag, "error": str(e)[:300]})
    return {"fetched_at": config.now_jst().isoformat(timespec="seconds"), "hashtags": out}


# ---------- 自分のアカウントのインサイト ----------

MEDIA_METRICS = ["reach", "saved", "shares", "views", "total_interactions", "likes", "comments"]
# 投稿ごとのフォロー・プロフィール訪問。リールは API が対応していない（2026-12 に確認、#100 エラー）ので、リール以外だけで取る
FOLLOW_METRICS = ["follows", "profile_visits"]
# reels_skip_rate：最初の3秒で飛ばされた割合。冒頭の強さを見る
REEL_METRICS = ["ig_reels_avg_watch_time", "reels_skip_rate"]
ACCOUNT_METRICS = ["reach", "views", "profile_views", "accounts_engaged", "total_interactions",
                   "follows_and_unfollows", "profile_links_taps"]


def _values(resp: dict) -> dict:
    out = {}
    for item in resp.get("data") or []:
        if "total_value" in item:
            tv = item["total_value"]
            if tv.get("breakdowns"):
                out[item["name"]] = {
                    "total": tv.get("value"),
                    "breakdown": {",".join(r.get("dimension_values") or []): r.get("value")
                                  for b in tv["breakdowns"] for r in b.get("results") or []},
                }
            else:
                out[item["name"]] = tv.get("value")
        elif item.get("values"):
            out[item["name"]] = item["values"][-1].get("value")
    return out


def _metrics(client: Client, path: str, metrics: list[str], extra: dict | None = None) -> tuple[dict, dict]:
    """まとめて取り、だめなら1つずつ取る。（値, 取れなかった理由）を返す。"""
    params = {"metric": ",".join(metrics), **(extra or {})}
    try:
        return _values(client._call("GET", path, params)), {}
    except InstagramError:
        pass
    vals, errs = {}, {}
    for m in metrics:
        try:
            vals.update(_values(client._call("GET", path, {**params, "metric": m})))
        except InstagramError as e:
            errs[m] = str(e)[:160]
    return vals, errs


def collect_insights(client: Client, ig_user_id: str, days: int, now: datetime, end_offset_days: int = 0) -> dict:
    """end_offset_days：期間の終わりを何日前にするか（follower_count が確定していない直近の日を外すため）"""
    until = int(now.timestamp()) - end_offset_days * 86400
    since = until - days * 86400
    profile = client._call("GET", ig_user_id, {"fields": "username,followers_count,follows_count,media_count"})
    period = {"period": "day", "metric_type": "total_value", "since": since, "until": until}
    account, account_errors = _metrics(client, f"{ig_user_id}/insights", ACCOUNT_METRICS, period)
    try:
        resp = client._call("GET", f"{ig_user_id}/insights",
                            {**period, "metric": "reach", "breakdown": "follow_type"})
        account["reach_by_follow_type"] = _values(resp).get("reach")
    except InstagramError as e:
        account_errors["reach_by_follow_type"] = str(e)[:160]
    try:  # 日ごとの新しいフォロー数（直近30日まで）。日は米国太平洋時間の区切りで、end_time（UTC）はその日の終わり
        resp = client._call("GET", f"{ig_user_id}/insights", {"metric": "follower_count", "period": "day",
                                                               "since": max(since, until - 29 * 86400),
                                                               "until": until})
        account["follower_count_daily"] = [(v.get("end_time", ""), v.get("value"))
                                           for d in resp.get("data") or [] for v in d.get("values") or []]
    except InstagramError as e:
        account_errors["follower_count_daily"] = str(e)[:160]

    media = []
    resp = client._call("GET", f"{ig_user_id}/media", {
        "fields": "id,caption,timestamp,media_type,media_product_type,like_count,comments_count,permalink",
        "limit": 50})
    for m in resp.get("data") or []:
        ts = datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
        if ts.timestamp() < since - 7 * 86400:  # 報告期間の少し前までの投稿も、伸び続けていることがあるので見る
            continue
        reel = m.get("media_product_type") == "REELS"
        metrics = MEDIA_METRICS + (REEL_METRICS if reel else FOLLOW_METRICS)
        m["insights"], errs = _metrics(client, f"{m['id']}/insights", metrics)
        if errs:
            m["insight_errors"] = errs
        media.append(m)
    return {**profile, "account": account, "account_errors": account_errors, "media": media}


def run_insights(days: int, end_offset_days: int = 0) -> dict:
    now = datetime.now().astimezone()
    out = {"fetched_at": config.now_jst().isoformat(timespec="seconds"), "days": days,
           "end_offset_days": end_offset_days, "accounts": []}
    for handle, cfg in config.load_accounts().items():
        token = config.get_token(cfg)
        if not cfg.get("enabled", True) or not token or not cfg.get("ig_user_id"):
            continue
        try:
            out["accounts"].append({"ok": True, **collect_insights(Client(token, cfg["ig_user_id"]),
                                                                   cfg["ig_user_id"], days, now,
                                                                   end_offset_days)})
        except InstagramError as e:
            out["accounts"].append({"ok": False, "username": handle, "error": str(e)[:300]})
    return out


# ---------- プロフィールの見た目（アイコン・名前・自己紹介・投稿一覧の表紙） ----------

LOOK_MEDIA = 12


def _image_b64(url: str | None) -> str | None:
    if not url:
        return None
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return base64.b64encode(r.read(10 * 1024 * 1024)).decode()
    except OSError:
        return None


def _with_images(profile: dict) -> dict:
    """URL を画像の中身に置きかえる（一覧と同じ見え方を手元で再現するため。URL は残さない）。"""
    media = profile.get("media") or {}
    items = media.get("data") if isinstance(media, dict) else media
    out = {k: v for k, v in profile.items() if k not in ("media", "profile_picture_url")}
    out["icon"] = _image_b64(profile.get("profile_picture_url"))
    out["media"] = []
    for m in (items or [])[:LOOK_MEDIA]:
        video = m.get("media_type") == "VIDEO"
        url = m.pop("thumbnail_url", None) or (None if video else m.get("media_url"))
        m.pop("media_url", None)
        out["media"].append({**m, "image": _image_b64(url)})
    return out


def collect_looks(client: Client, ig_user_id: str, usernames: list[str]) -> dict:
    """自分の enabled のアカウント全部と、targets のアカウントの見た目を集める。"""
    accounts = []
    fields = PROFILE_FIELDS + ",profile_picture_url"
    media_fields = "timestamp,media_type,media_product_type,media_url,thumbnail_url,permalink"
    for handle, cfg in config.load_accounts().items():
        token = config.get_token(cfg)
        if not cfg.get("enabled", True) or not token or not cfg.get("ig_user_id"):
            continue
        try:
            p = Client(token, cfg["ig_user_id"])._call("GET", cfg["ig_user_id"], {
                "fields": f"{fields},website,media.limit({LOOK_MEDIA}){{{media_fields}}}"})
            accounts.append({"ok": True, "own": True, **_with_images(p)})
        except InstagramError as e:
            accounts.append({"ok": False, "own": True, "username": handle, "error": str(e)[:300]})
    for name in usernames:
        err = ""
        for mf in (media_fields, media_fields.replace(",thumbnail_url", "")):
            try:
                q = f"business_discovery.username({name}){{{fields},website,media.limit({LOOK_MEDIA}){{{mf}}}}}"
                p = client._call("GET", ig_user_id, {"fields": q})["business_discovery"]
                accounts.append({"ok": True, "own": False, **_with_images(p)})
                break
            except InstagramError as e:
                err = str(e)[:300]
                if "thumbnail_url" not in err:
                    accounts.append({"ok": False, "own": False, "username": name, "error": err})
                    break
        else:
            accounts.append({"ok": False, "own": False, "username": name, "error": err})
    return {"fetched_at": config.now_jst().isoformat(timespec="seconds"), "accounts": accounts}


def _event_inputs() -> dict:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if path and Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8")).get("inputs") or {}
    return {}


def run_collect(out_dir: Path) -> int:
    inputs = _event_inputs()
    pub_pem = base64.b64decode(inputs.get("pubkey", "") or b"")
    if inputs.get("mode") == "insights":
        if b"PUBLIC KEY" not in pub_pem:
            print("::error::pubkey（公開鍵）を入力してください")
            return 1
        days = max(1, min(int(inputs.get("days") or 7), 28))
        offset = max(0, min(int(inputs.get("end_offset_days") or 0), 7))
        result = run_insights(days, offset)
        encrypt(gzip.compress(json.dumps(result, ensure_ascii=False).encode()), pub_pem, out_dir)
        ok = sum(1 for a in result["accounts"] if a["ok"])
        _write_meta(out_dir, inputs, pub_pem, len(result["accounts"]), ok)
        print(f"::notice title=インサイト::{len(result['accounts'])}アカウント中 {ok}件のデータを暗号化しました")
        return 0
    if inputs.get("mode") == "hashtags":
        tags = parse_hashtags(inputs.get("targets", ""))
        if not tags or b"PUBLIC KEY" not in pub_pem:
            print("::error::targets（ハッシュタグ）と pubkey（公開鍵）を入力してください")
            return 1
        cfg = next((c for c in config.load_accounts().values() if c.get("enabled") and config.get_token(c)), None)
        if not cfg:
            print("::error::トークンが登録されているアカウントがありません")
            return 1
        result = collect_hashtags(Client(config.get_token(cfg), cfg["ig_user_id"]), cfg["ig_user_id"], tags)
        encrypt(gzip.compress(json.dumps(result, ensure_ascii=False).encode()), pub_pem, out_dir)
        ok = sum(1 for h in result["hashtags"] if h["ok"])
        _write_meta(out_dir, inputs, pub_pem, len(tags), ok)
        # ログには件数だけを出す（タグ名や数字は出さない）
        print(f"::notice title=ハッシュタグ調査::{len(tags)}件中 {ok}件のデータを暗号化しました")
        return 0
    usernames = parse_targets(inputs.get("targets", ""))
    if not usernames or b"PUBLIC KEY" not in pub_pem:
        print("::error::targets（ユーザーネーム）と pubkey（公開鍵）を入力してください")
        return 1
    limit = max(1, min(int(inputs.get("limit") or 50), 200))
    cfg = next((c for c in config.load_accounts().values() if config.get_token(c)), None)
    if not cfg:
        print("::error::トークンが登録されているアカウントがありません")
        return 1
    client = Client(config.get_token(cfg), cfg["ig_user_id"])
    if inputs.get("mode") == "videos":
        usernames = usernames[:MAX_VIDEO_TARGETS]
        result = collect_videos(client, cfg["ig_user_id"], usernames, limit)
    elif inputs.get("mode") == "looks":
        result = collect_looks(client, cfg["ig_user_id"], usernames)
        usernames = [a["username"] for a in result["accounts"]]
    else:
        result = collect(client, cfg["ig_user_id"], usernames, limit)
    encrypt(gzip.compress(json.dumps(result, ensure_ascii=False).encode()), pub_pem, out_dir)
    ok = sum(1 for a in result["accounts"] if a["ok"])
    _write_meta(out_dir, inputs, pub_pem, len(usernames), ok)
    # ログには件数だけを出す（アカウント名や数字は出さない）
    print(f"::notice title=他アカウント調査::{len(usernames)}件中 {ok}件のデータを暗号化しました")
    return 0


def _write_meta(out_dir: Path, inputs: dict, pub_pem: bytes, total: int, ok: int) -> None:
    meta = {
        "request_id": re.sub(r"[^A-Za-z0-9_-]", "", str(inputs.get("request_id") or ""))[:40],
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": inputs.get("mode") or "research",
        "total": total,
        "ok": ok,
        "pubkey_sha256": hashlib.sha256(pub_pem).hexdigest(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "keygen":
        print(keygen(Path(argv[1])))
        return 0
    if len(argv) >= 2 and argv[0] == "collect":
        return run_collect(Path(argv[1]))
    if len(argv) >= 3 and argv[0] == "decrypt":
        data = decrypt(Path(argv[1]) / "priv.pem", Path(argv[2]))
        sys.stdout.write(gzip.decompress(data).decode())
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
