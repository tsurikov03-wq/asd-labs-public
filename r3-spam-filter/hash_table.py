from pathlib import Path
import sys

# ДЗ1 and Р3 use the same implementation with different hash functions.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.chained_hash import ChainedHashTable


MASK64 = (1 << 64) - 1


def djb2(word):
    value = 5381
    for byte in word:
        value = (33 * value + byte) & MASK64
    return value


class HashTable(ChainedHashTable):
    """Р3 adapter assigning consecutive indices to words."""

    @property
    def size(self):
        return len(self)

    def get_or_add(self, word):
        return self.setdefault(word, len(self))
