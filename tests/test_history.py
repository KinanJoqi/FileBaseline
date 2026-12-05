import unittest

from history.reconcile import reconcile
from history.store import check_store, digest_of, labels, lookup, open_store, remember


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.db = open_store(":memory:")
        self.addCleanup(self.db.close)

    def test_digest_is_independent_of_order_and_unambiguous(self):
        self.assertEqual(digest_of({"a":"2","b":"3"}), digest_of({"b":"3","a":"2"}))
        self.assertNotEqual(digest_of({"a\nb":"c"}), digest_of({"a":"b\nc"}))

    def test_deduplication_conflict_and_retrieval(self):
        remember(self.db,"one",{"x":"1"})
        self.assertFalse(remember(self.db,"alias",{"x":"1"})["new_snapshot"])
        with self.assertRaises(ValueError):
            remember(self.db,"one",{"x":"2"})
        self.assertEqual(len(labels(self.db)), 2)
        self.assertEqual(lookup(self.db,"one"), {"x":"1"})

    def test_verifier_detects_inconsistent_contents(self):
        remember(self.db,"one",{"x":"1"})
        self.db.execute("UPDATE entries SET fingerprint='changed'")
        self.assertEqual(len(check_store(self.db)["inconsistent_snapshots"]), 1)

    def test_all_path_categories_and_types(self):
        base = dict(a="1",b="1",c="1",d="1",e="1")
        goal = dict(a="1",b="2",c="1",d="2",e="2")
        actual = dict(a="1",b="1",c="2",d="2")
        result = reconcile(base, goal, actual)
        self.assertEqual(set(result["counts"].values()), {1})
        self.assertTrue(result["needs_review"])

    def test_parent_path_conflict(self):
        result = reconcile({}, {"cache":"link:etc"}, {"cache/data":"abc"})
        self.assertEqual(result["structural_conflicts"], [{"ancestor":"cache","descendant":"cache/data"}])
