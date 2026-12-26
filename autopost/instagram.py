"""Instagram API（Meta Graph API）で投稿する。標準ライブラリだけで動く。"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_VERSION = os.environ.get("GRAPH_API_VERSION", "v25.0")
# 一時的なエラー（混雑・回数制限）。少し待ってやり直す
TRANSIENT_CODES = {1, 2, 4, 17, 32, 341, 613}


class InstagramError(RuntimeError):
    pass


class Client:
    def __init__(self, token: str, ig_user_id: str, version: str | None = None, sleep=time.sleep):
        self.token = token.strip()
        self.ig_user_id = str(ig_user_id)
        # Instagramログインのトークン（IG...）と Facebookログインのトークン（EAA...）で窓口が違う
        host = "graph.instagram.com" if self.token.startswith("IG") else "graph.facebook.com"
        self.version = version or API_VERSION
        self.base = f"https://{host}/{self.version}"
        self.sleep = sleep
        if self.ig_user_id in ("", "me") and self.token:
            # 新しいアカウントで ig_user_id がまだ分からないときは、トークンから調べる
            me = self._call("GET", "me", {"fields": "user_id,id"})
            self.ig_user_id = str(me.get("user_id") or me.get("id") or "me")

    def _call(self, method: str, path: str, params: dict | None = None, retries: int = 3) -> dict:
        query = urllib.parse.urlencode({**(params or {}), "access_token": self.token})
        url = f"{self.base}/{path.lstrip('/')}"
        for attempt in range(retries):
            try:
                if method == "GET":
                    req = urllib.request.Request(f"{url}?{query}")
                else:
                    req = urllib.request.Request(url, data=query.encode("utf-8"), method="POST")
                with urllib.request.urlopen(req, timeout=60) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                try:
                    err = json.loads(body).get("error", {})
                except ValueError:
                    err = {"message": body[:300]}
                transient = e.code >= 500 or err.get("is_transient") or err.get("code") in TRANSIENT_CODES
                # 「Fatal（code=-1）」は時間をおくと通ることが多い（2026年11月に何度か発生）ので、少し待ってやり直す
                transient = transient or err.get("code") == -1
                if transient and attempt < retries - 1:
                    self.sleep((60 if err.get("code") == -1 else 10) * (attempt + 1))
                    continue
                raise InstagramError(
                    f"Instagram APIエラー（HTTP {e.code}）: {err.get('message')}"
                    f"（code={err.get('code')}, subcode={err.get('error_subcode')}）"
                ) from None
            except urllib.error.URLError as e:
                if attempt < retries - 1:
                    self.sleep(10 * (attempt + 1))
                    continue
                raise InstagramError(f"Instagramにつながりません: {e.reason}") from None
        raise InstagramError("Instagram APIの呼び出しに失敗しました")

    # AIで作った絵・声を使っているので、全部の投稿に Instagram の「AI情報」の表示を付ける（2026-12-26 本人が選択）。
    # カルーセルの子には付けない（Meta がエラーにする）。Meta が受け付けなかったときは、付けずに投稿を続ける。
    ai_label = True

    def _create(self, params: dict) -> dict:
        if self.ai_label and params.get("is_carousel_item") != "true":
            try:
                return self._call("POST", f"{self.ig_user_id}/media", {**params, "is_ai_generated": "true"})
            except InstagramError as e:
                if "is_ai_generated" not in str(e):
                    raise
                print(f"（AIの表示が受け付けられなかったので、付けずに投稿します：{str(e)[:120]}）")
        return self._call("POST", f"{self.ig_user_id}/media", params)

    def create_container(self, **params) -> str:
        return self._create(params)["id"]

    def wait_ready(self, container_id: str, timeout: int = 300, interval: int = 5) -> None:
        waited = 0
        while True:
            status = self._call("GET", container_id, {"fields": "status_code"}).get("status_code", "")
            if status in ("FINISHED", "PUBLISHED"):
                return
            if status in ("ERROR", "EXPIRED"):
                raise InstagramError(f"Instagram側で画像の処理に失敗しました（{status}）")
            if waited >= timeout:
                raise InstagramError("Instagram側の処理が時間内に終わりませんでした")
            self.sleep(interval)
            waited += interval

    def publish(self, container_id: str) -> str:
        return self._call("POST", f"{self.ig_user_id}/media_publish", {"creation_id": container_id})["id"]

    def publish_image(self, url: str, caption: str) -> str:
        cid = self.create_container(image_url=url, caption=caption)
        self.wait_ready(cid)
        return self.publish(cid)

    def publish_story_image(self, url: str) -> str:
        cid = self.create_container(media_type="STORIES", image_url=url)
        self.wait_ready(cid)
        return self.publish(cid)

    def publish_carousel(self, urls: list[str], caption: str) -> str:
        children = [self.create_container(image_url=u, is_carousel_item="true") for u in urls]
        for child in children:
            self.wait_ready(child)
        cid = self.create_container(media_type="CAROUSEL", children=",".join(children), caption=caption)
        self.wait_ready(cid)
        return self.publish(cid)

    def publish_reel(self, video_path: Path, caption: str, share_to_feed: bool = False, cover_url: str = "",
                     collaborators: list[str] | None = None) -> str:
        """動画ファイルを直接Metaにアップロードしてリールを投稿する（画像の置き場所が不要な方式）。
        cover_url を渡すと、その画像をリールの表紙（プロフィールの一覧に出る絵）にする。
        collaborators（ユーザー名の一覧、3つまで）を渡すと共同投稿の招待を付ける（相手がアプリで承認すると両方に出る）。"""
        params = {
            "media_type": "REELS", "upload_type": "resumable", "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
        }
        if cover_url:
            params["cover_url"] = cover_url
        if collaborators:
            params["collaborators"] = json.dumps(collaborators[:3])
        res = self._create(params)
        cid = res["id"]
        uri = res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{self.version}/{cid}"
        self._upload(uri, Path(video_path))
        self.wait_ready(cid, timeout=900, interval=10)
        return self.publish(cid)

    def publish_reel_url(self, video_url: str, caption: str, share_to_feed: bool = False, cover_url: str = "",
                         collaborators: list[str] | None = None) -> str:
        """ネット上の動画URLからリールを投稿する（直接アップロードがうまくいかないときの予備）。"""
        extra = {"cover_url": cover_url} if cover_url else {}
        if collaborators:
            extra["collaborators"] = json.dumps(collaborators[:3])
        cid = self.create_container(media_type="REELS", video_url=video_url, caption=caption,
                                    share_to_feed="true" if share_to_feed else "false", **extra)
        self.wait_ready(cid, timeout=900, interval=10)
        return self.publish(cid)

    def _upload(self, uri: str, path: Path) -> None:
        data = path.read_bytes()
        headers = {"Authorization": f"OAuth {self.token}", "offset": "0", "file_size": str(len(data)),
                   "Content-Type": "application/octet-stream"}
        try:
            req = urllib.request.Request(uri, data=data, method="POST", headers=headers)
            with urllib.request.urlopen(req, timeout=600) as resp:
                body = json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            raise InstagramError(f"動画のアップロードに失敗しました（HTTP {e.code}）: "
                                 f"{e.read().decode('utf-8', errors='replace')[:300]}") from None
        except urllib.error.URLError as e:
            raise InstagramError(f"動画のアップロードに失敗しました: {e.reason}") from None
        if body.get("success") is False:
            raise InstagramError(f"動画のアップロードに失敗しました: {body}")

    def recent_media(self, limit: int = 10) -> list[dict]:
        data = self._call("GET", f"{self.ig_user_id}/media",
                          {"fields": "id,caption,permalink,timestamp,media_type", "limit": limit})
        return data.get("data", [])

    def permalink(self, media_id: str) -> str | None:
        try:
            return self._call("GET", media_id, {"fields": "permalink"}).get("permalink")
        except InstagramError:
            return None
