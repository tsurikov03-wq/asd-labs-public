from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from containers import make_dictionary, ChainedHashTable


def verify_avl(node, lower=None, upper=None):
    if node is None:
        return 0
    assert lower is None or lower < node.key
    assert upper is None or node.key < upper
    left = verify_avl(node.left, lower, node.key)
    right = verify_avl(node.right, node.key, upper)
    assert abs(left - right) <= 1
    assert node.height == 1 + max(left, right)
    return node.height


class DictionaryTests(unittest.TestCase):
    def test_random_operations_match_builtin_dictionary(self):
        for implementation in ("hash", "bst", "tree"):
            with self.subTest(implementation=implementation):
                rng = random.Random(61483)
                ref = {}
                subject = make_dictionary(implementation)
                for _ in range(5000):
                    key = f"key{rng.randrange(301):03}".encode()
                    op = rng.randrange(3)
                    if op == 0:
                        value = rng.randrange(-1000, 1000)
                        self.assertEqual(subject.insert(key,value), key not in ref)
                        ref[key] = value
                    if op == 1:
                        self.assertEqual(subject.find(key), ref.get(key))
                    if op == 2:
                        self.assertEqual(subject.erase(key), key in ref)
                        ref.pop(key, None)
                    self.assertEqual(subject.size(),len(ref))
                    if implementation == "tree":
                        verify_avl(subject.root)
                self.assertEqual(list(subject.items()),sorted(ref.items()))

    def test_bst_sorted_and_iterative_traversal(self):
        subject = make_dictionary("bst")
        keys = [f"{i:04}".encode() for i in range(1500)]
        for idx,key in enumerate(keys):
            self.assertTrue(subject.insert(key,idx))
        self.assertEqual(subject.find(keys[-1]),1499)
        self.assertTrue(subject.erase(keys[0]))
        self.assertEqual([k for k,_ in subject.items()],keys[1:])

    def test_forced_shared_bucket_after_removal_and_growth(self):
        subject = ChainedHashTable(lambda key: 0)
        keys = [f"{i:03}".encode() for i in range(100)]
        for idx,key in enumerate(keys):
            subject.insert(key,idx)
        for key in keys[::2]:
            self.assertTrue(subject.erase(key))
            self.assertIsNone(subject.find(key))
        self.assertEqual(subject.stats()["max_chain"],50)
        self.assertEqual([k for k,_ in subject.items()],keys[1::2])
        self.assertGreater(subject.stats()["rehashes"],0)

    def test_deleting_root_with_two_children(self):
        for implementation in ("bst","tree"):
            subject = make_dictionary(implementation)
            for i,key in enumerate((b"m",b"a",b"u",b"k",b"n",b"z")):
                subject.insert(key,i)
            root_key = subject.root.key
            self.assertTrue(subject.erase(root_key))
            self.assertIsNone(subject.find(root_key))
            self.assertEqual(subject.size(),5)
            if implementation=="tree":
                verify_avl(subject.root)


if __name__ == "__main__":
    unittest.main()
