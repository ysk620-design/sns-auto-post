"""トークンでInstagramにつながるかを確認する（投稿はしない）。

使い方: python -m autopost.check_api
公開リポジトリのログに出るので、表示するのはプロフィールで誰でも見られる情報だけにする
（リーチや保存数などの分析の数値は表示しない）。
"""
from __future__ import annotations

import sys

from . import config
from .instagram import Client, InstagramError


def notice(title: str, message: str, level: str = "notice") -> None:
    # GitHub Actions の注釈として出す（実行結果の画面に一覧で表示される）
    print(f"::{level} title={title}::{message.replace(chr(10), ' / ')}")


def check_account(cfg: dict) -> bool:
    handle = cfg["handle"]
    token = config.get_token(cfg)
    if not token:
        notice(handle, f"トークン（{cfg.get('token_secret')}）が登録されていません", "warning")
        return False
    if not cfg.get("ig_user_id"):
        # 立ち上げ前のアカウント：トークンから自分のIDを調べて表示する（accounts/<アカウント>.json の ig_user_id に入れる）
        try:
            me = Client(token, "me")._call("GET", "me", {"fields": "user_id,username"})
        except InstagramError as e:
            notice(handle, f"接続できません：{e}", "error")
            return False
        notice(handle, f"接続OK：@{me.get('username')}。ig_user_id に入れる値：{me.get('user_id')}")
        cfg = {**cfg, "ig_user_id": str(me.get("user_id"))}
    client = Client(token, cfg["ig_user_id"])
    try:
        profile = client._call("GET", cfg["ig_user_id"], {"fields": "username,followers_count,media_count"})
        notice(handle, f"接続OK：@{profile.get('username')}（フォロワー {profile.get('followers_count')}・"
                       f"投稿 {profile.get('media_count')}件）")
        try:
            client._call("GET", f"{cfg['ig_user_id']}/content_publishing_limit", {"fields": "quota_usage"})
            notice(handle, "投稿の権限：OK")
        except InstagramError as e:
            notice(handle, f"投稿の権限：NG（{e}）", "error")
        media = client._call("GET", f"{cfg['ig_user_id']}/media",
                             {"fields": "id,timestamp,media_type,media_product_type,caption", "limit": 30}).get("data", [])
        lines = []
        for m in media:
            kind = "リール" if m.get("media_product_type") == "REELS" else (
                "カルーセル" if m.get("media_type") == "CAROUSEL_ALBUM" else m.get("media_type"))
            first = (m.get("caption") or "").strip().splitlines()[0][:30] if m.get("caption") else ""
            lines.append(f"{m.get('timestamp', '')[:10]} {kind}「{first}」")
        notice(f"{handle} 過去の投稿（新しい順・{len(media)}件）", " / ".join(lines) or "なし")
        if media:
            try:
                client._call("GET", f"{media[0]['id']}/insights", {"metric": "reach"})
                notice(handle, "分析の権限：OK")
            except InstagramError as e:
                notice(handle, f"分析の権限：NG（{e}）", "warning")
        return True
    except InstagramError as e:
        notice(handle, f"接続できません：{e}", "error")
        return False


def main() -> int:
    # 引数でアカウントを指定したときは、止めてあってもそのアカウントだけ確かめる（立ち上げ前の接続確認）
    only = sys.argv[1].strip() if len(sys.argv) > 1 and sys.argv[1].strip() else None
    accounts = config.load_accounts()
    if only:
        targets = [cfg for name, cfg in accounts.items() if only in (name, cfg.get("handle"))]
        if not targets:
            notice(only, "そのアカウントの設定がありません", "error")
            return 1
    else:
        # 止めてあるアカウントは、立ち上げ前（ig_user_id が空）でトークンが登録されているときだけ確かめる
        targets = [cfg for cfg in accounts.values()
                   if cfg.get("enabled", True) or (not cfg.get("ig_user_id") and config.get_token(cfg))]
    ok = all([check_account(cfg) for cfg in targets])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
