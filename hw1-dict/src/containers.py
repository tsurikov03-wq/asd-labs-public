from collections.abc import Iterator
from pathlib import Path
import sys
from typing import Protocol

# Make the sibling common package available when main.py is run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.chained_hash import ChainedHashTable
from trees import AVLTree, BinarySearchTree


class Dictionary(Protocol):
    def insert(self, key: bytes, value: int) -> bool: ...
    def find(self, key: bytes) -> int | None: ...
    def erase(self, key: bytes) -> bool: ...
    def size(self) -> int: ...
    def items(self) -> Iterator[tuple[bytes, int]]: ...


def polynomial32(key: bytes) -> int:
    result = 0
    for byte in key:
        result = (result * 31 + byte) & 0xFFFFFFFF
    return result


def make_dictionary(implementation: str) -> Dictionary:
    if implementation == "hash":
        return ChainedHashTable(polynomial32)
    if implementation == "bst":
        return BinarySearchTree()
    if implementation == "tree":
        return AVLTree()
    raise ValueError(f"Unknown implementation: {implementation}")
