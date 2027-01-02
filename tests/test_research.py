import gzip
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from autopost import research
from autopost.instagram import InstagramError


class FakeClient:
    """business_discovery の返事をまねる（2ページに分かれた投稿）。"""

    def __init__(self):
        self.calls = []

    def _call(self, method, path, params=None, retries=3):
        fields = params["fields"]
        self.calls.append(fields)
        if "nobody" in fields:
            raise research.InstagramError("Invalid user id")
        if "after(" not in fields:
            media = {"data": [{"id": "1", "like_count": 5}, {"id": "2", "like_count": 7}],
                     "paging": {"cursors": {"after": "CUR"}}}
        else:
            media = {"data": [{"id": "3", "like_count": 9}], "paging": {"cursors": {}}}
        return {"business_discovery": {"username": "someone", "followers_count": 100, "media": media}}


class ResearchTest(unittest.TestCase):
    def test_parse_targets(self):
        self.assertEqual(research.parse_targets("@Foo, bar.baz　qux_1\nfoo、bad!name"),
                         ["foo", "bar.baz", "qux_1"])
        self.assertEqual(research.parse_targets("@Foo, foo,bar"), ["foo", "bar"])
        self.assertEqual(research.parse_targets("bad!name"), [])

    def test_collect_pages_and_errors(self):
        result = research.collect(FakeClient(), "123", ["someone", "nobody"], limit=3)
        ok, ng = result["accounts"]
        self.assertTrue(ok["ok"])
        self.assertEqual([m["id"] for m in ok["media"]], ["1", "2", "3"])
        self.assertFalse(ng["ok"])
        self.assertIn("Invalid user id", ng["error"])

    def test_view_count_fallback(self):
        class Fake(FakeClient):
            def _call(self, method, path, params=None, retries=3):
                if "view_count" in params["fields"]:
                    self.calls.append(params["fields"])
                    raise research.InstagramError("Tried accessing nonexisting field (view_count)")
                return super()._call(method, path, params, retries)
        client = Fake()
        ok = research.collect(client, "123", ["someone"], limit=2)["accounts"][0]
        self.assertTrue(ok["ok"])
        self.assertIn("view_count", client.calls[0])
        self.assertNotIn("view_count", client.calls[1])

    def test_no_retry_for_unknown_user(self):
        client = FakeClient()
        research.collect(client, "123", ["nobody"], limit=2)
        self.assertEqual(len(client.calls), 1)

    def test_parse_hashtags(self):
        self.assertEqual(research.parse_hashtags("#子育て, 声かけ、#子育て 育児"), ["子育て", "声かけ", "育児"])
        self.assertEqual(len(research.parse_hashtags(",".join(f"t{i}" for i in range(9)))), research.MAX_HASHTAGS)

    def test_collect_hashtags(self):
        class Fake:
            def _call(self, method, path, params):
                if path == "ig_hashtag_search":
                    return {"data": [{"id": "h1"}]} if params["q"] == "ok" else {"data": []}
                return {"data": [{"id": "m1", "like_count": 3}]}
        out = research.collect_hashtags(Fake(), "me", ["ok", "none"])["hashtags"]
        self.assertTrue(out[0]["ok"])
        self.assertEqual(out[0]["media"][0]["id"], "m1")
        self.assertFalse(out[1]["ok"])

    @unittest.skipUnless(shutil.which("openssl"), "openssl がない")
    def test_encrypt_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pub_b64 = research.keygen(tmp / "key")
            import base64
            data = gzip.compress(json.dumps({"hello": "世界"}, ensure_ascii=False).encode())
            research.encrypt(data, base64.b64decode(pub_b64), tmp / "out")
            self.assertNotIn(b"hello", (tmp / "out" / "data.enc").read_bytes())
            back = research.decrypt(tmp / "key" / "priv.pem", tmp / "out")
            self.assertEqual(json.loads(gzip.decompress(back)), {"hello": "世界"})


class StoriesTest(unittest.TestCase):
    """ストーリーズの数字を集める。1件だめでも、ほかは返す"""

    def test_collect_stories(self):
        class Fake:
            def _call(self, method, path, params):
                if path == "9/stories":
                    return {"data": [{"id": "1"}, {"id": "2"}]}
                if path == "2/insights":
                    raise InstagramError("見た人が少ない")
                return {"data": [{"name": "reach", "values": [{"value": 3}]}]}

        got = research.collect_stories(Fake(), "9")
        self.assertEqual(got[0]["insights"], {"reach": 3})
        self.assertEqual(got[1]["insights"], {})
        self.assertIn("reach", got[1]["insight_errors"])


if __name__ == "__main__":
    unittest.main()


def test_pick_reels_orders_by_views_and_skips_images():
    media = [{"media_type": "IMAGE", "media_product_type": "FEED", "view_count": 99},
             {"media_type": "VIDEO", "media_product_type": "REELS", "view_count": 5, "id": "a"},
             {"media_type": "VIDEO", "media_product_type": "REELS", "view_count": 9, "id": "b"},
             {"media_type": "VIDEO", "media_product_type": "REELS", "id": "c"}]
    assert [m["id"] for m in research.pick_reels(media, 2)] == ["b", "a"]
