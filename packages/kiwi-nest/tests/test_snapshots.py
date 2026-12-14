import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kiwi_nest import snapshots  # noqa: E402


def snap(number, kind="single", pre=None, desc="", cleanup="number", **kw):
    return {"number": number, "type": kind, "pre-number": pre, "date": "2026-12-04 06:32:28", "user": "root",
            "cleanup": cleanup, "description": desc, "userdata": None, **kw}


class Parse(unittest.TestCase):
    def test_pairs_and_order(self):
        rows = snapshots.parse({"root": [
            snap(0, desc="current", cleanup=""), snap(1, "pre", desc="apt"), snap(2, "post", 1, "apt"),
            snap(3, desc="kiwi-kernel-update: before kernel 7.3.8"), snap(5, "post", 4, "apt"),
            snap(6, desc="Mine", cleanup="")]})
        self.assertEqual([r["number"] for r in rows], [6, 5, 3, 1])     # 4 was deleted: 5 stands alone
        self.assertEqual(rows[3]["members"], [1, 2])
        self.assertEqual((rows[2]["kind"], rows[2]["detail"]), ("kernel", "7.3.8"))
        self.assertEqual([r["protected"] for r in rows], [True, False, False, False])

    def test_origins(self):
        for text, want in (("kiwi-nest: before restoring files from 7", ("files", "7")),
                           ("kiwi-nest: before restoring 7", ("restore", "7")),
                           ("before undoing update 1..2", ("undo", "1..2")), ("hello", ("manual", "hello"))):
            self.assertEqual(snapshots._origin(text), want)

    def test_booted(self):
        self.assertEqual(snapshots.booted_snapshot("root=UUID=x rootflags=subvol=@snapshots/12/snapshot ro"), 12)
        self.assertEqual(snapshots.booted_snapshot("rootflags=defaults,subvol=/@snapshots/3/snapshot"), 3)
        self.assertEqual(snapshots.booted_snapshot("rootflags=subvol=@"), 0)


if __name__ == "__main__":
    unittest.main()
