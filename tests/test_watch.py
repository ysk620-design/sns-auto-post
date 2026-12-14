"""見張りジョブ（autopost/watch.py）のテスト。実行: python -m unittest discover -s tests"""
import unittest
from unittest import mock

from autopost import watch


class WatchTest(unittest.TestCase):
    def test_dispatches_publish_when_due(self):
        with mock.patch.object(watch, "check_due", return_value=(True, "gensen_otoku")), \
                mock.patch.object(watch, "publish_active", return_value=False), \
                mock.patch.object(watch, "dispatch") as dispatch:
            self.assertIn("publish を起動", watch.tick())
        dispatch.assert_called_once_with("publish.yml", {"mode": "auto"})

    def test_waits_while_publish_running(self):
        with mock.patch.object(watch, "check_due", return_value=(True, "gensen_otoku")), \
                mock.patch.object(watch, "publish_active", return_value=True), \
                mock.patch.object(watch, "dispatch") as dispatch:
            self.assertIn("待ちます", watch.tick())
        dispatch.assert_not_called()

    def test_nothing_due(self):
        with mock.patch.object(watch, "check_due", return_value=(False, "")), \
                mock.patch.object(watch, "dispatch") as dispatch:
            self.assertIn("なし", watch.tick())
        dispatch.assert_not_called()

    def test_restarts_itself_at_the_end(self):
        with mock.patch.object(watch, "tick", return_value="ok"), \
                mock.patch.object(watch, "dispatch") as dispatch:
            self.assertEqual(watch.main(["--hours", "0", "--interval", "1"]), 0)
        dispatch.assert_called_once_with("watch.yml")


if __name__ == "__main__":
    unittest.main()
