class ChainedHashTable:
    """Hash map with separate chaining and an injectable hash function."""

    def __init__(self, hash_function):
        self._hash = hash_function
        self._buckets = [None] * 16
        self._size = 0
        self._rehashes = 0

    def __len__(self):
        return self._size

    def size(self):
        return self._size

    @staticmethod
    def _index(chain, key, key_hash):
        if chain is not None:
            for i, (saved_hash, saved_key, _) in enumerate(chain):
                if saved_hash == key_hash and saved_key == key:
                    return i
        return -1

    def find(self, key):
        key_hash = self._hash(key)
        chain = self._buckets[key_hash % len(self._buckets)]
        index = self._index(chain, key, key_hash)
        return None if index < 0 else chain[index][2]

    def _insert_new(self, key, value, key_hash):
        if self._size == len(self._buckets) * 3 // 4:
            self._grow()
        bucket = key_hash % len(self._buckets)
        chain = self._buckets[bucket]
        if chain is None:
            chain = []
            self._buckets[bucket] = chain
        chain.append((key_hash, key, value))
        self._size += 1

    def insert(self, key, value):
        key_hash = self._hash(key)
        chain = self._buckets[key_hash % len(self._buckets)]
        index = self._index(chain, key, key_hash)
        if index >= 0:
            chain[index] = (key_hash, key, value)
            return False
        self._insert_new(key, value, key_hash)
        return True

    def setdefault(self, key, value):
        key_hash = self._hash(key)
        chain = self._buckets[key_hash % len(self._buckets)]
        index = self._index(chain, key, key_hash)
        if index >= 0:
            return chain[index][2]
        self._insert_new(key, value, key_hash)
        return value

    def erase(self, key):
        key_hash = self._hash(key)
        bucket = key_hash % len(self._buckets)
        chain = self._buckets[bucket]
        index = self._index(chain, key, key_hash)
        if index < 0:
            return False
        # Order inside a bucket is irrelevant to dictionary operations.
        chain[index] = chain[-1]
        chain.pop()
        if not chain:
            self._buckets[bucket] = None
        self._size -= 1
        return True

    def items(self):
        pairs = [(key, value) for chain in self._buckets if chain
                 for _, key, value in chain]
        pairs.sort()
        return iter(pairs)

    def _grow(self):
        larger = [None] * (2 * len(self._buckets))
        for chain in self._buckets:
            if chain:
                for entry in chain:
                    bucket = entry[0] % len(larger)
                    if larger[bucket] is None:
                        larger[bucket] = []
                    larger[bucket].append(entry)
        self._buckets = larger
        self._rehashes += 1

    def stats(self):
        bucket_count = len(self._buckets)
        load = self._size / bucket_count
        return {
            "words": self._size,
            "buckets": bucket_count,
            "load": load,
            "mean_chain": load,
            "max_chain": max((len(chain) for chain in self._buckets if chain), default=0),
            "rehashes": self._rehashes,
        }
