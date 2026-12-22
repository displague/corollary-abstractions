"""Verify the same historical setup, independent sessions and paired changes."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Record
from report_vocabulary import Entry


@unittest.skipUnless(find_spec("torch"), "optional measurement")
class HistoryTests(unittest.TestCase):
    def setUp(self):
        import separate_history as history
        self.h = history
        self.enterContext(history.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))

    def test_compare_changes_on_either_side_of_a_common_reference(self):
        original = dict(complete=True, resumed=True, swapped=True)
        miss = dict(complete=False, resumed=True, swapped=False)
        delta = dict(before=original, now=miss)
        d = self.h.differences({"a": delta, "c": delta}, {"b": delta, "c": delta})
        self.assertEqual(set(d["rows"]), {"a", "b"})
        for field in ("complete", "swapped"):
            self.assertEqual(d["counts"]["lost_"+field], 1)
            self.assertEqual(d["counts"]["gained_"+field], 1)
        with self.assertRaises(ValueError):
            self.h.differences({"a": delta}, {"a": dict(before=miss, now=original)})

    def test_match_supplied_records_only_at_the_start(self):
        def fresh():
            prior = {k: Mock() for k in ("concepts", "relations", "objects", "claims", "owners",
                                         "report_vocabulary")}
            chat = self.h.factory(prior, None)()
            store = chat.concepts
            chat.reply = lambda _: (store.active, len(store.records), len(store.instances.words.entries))
            return chat

        changes = {}
        chat = self.h.paired(fresh, fresh, changes)()
        store = chat.concepts
        store.active = "vidlet"
        store.records["vidlet"] = Record("vidlet", "beads", 3, "Example")
        store.instances.words.entries["vreks"] = Entry("vreks", "says", "Example")
        chat.reply("first")
        self.assertFalse(changes)
        store.records.clear()
        store.instances.words.entries.clear()
        chat.reply("second")
        self.assertEqual(changes["1/2"]["late"]["reply"], ("vidlet", 1, 1))
        self.assertEqual(changes["1/2"]["separate"]["reply"], ("vidlet", 0, 0))
