MASK64 = (1 << 64) - 1


def djb2(word):
    value = 5381
    for byte in word:
        value = (33 * value + byte) & MASK64
    return value


class HashTable:
    """Map byte strings to consecutive IDs using separate chaining."""

    def __init__(self, hash_function):
        self._hash = hash_function
        self._buckets = [None] * 16
        self.size = 0
        self._rehashes = 0

    @staticmethod
    def _find(chain, word, word_hash):
        if chain is not None:
            for saved_hash, saved_word, index in chain:
                if saved_hash == word_hash and saved_word == word:
                    return index
        return None

    def find(self, word):
        word_hash = self._hash(word)
        chain = self._buckets[word_hash % len(self._buckets)]
        return self._find(chain, word, word_hash)

    def get_or_add(self, word):
        word_hash = self._hash(word)
        bucket = word_hash % len(self._buckets)
        index = self._find(self._buckets[bucket], word, word_hash)
        if index is not None:
            return index

        if self.size == len(self._buckets) * 3 // 4:
            self._grow()
            bucket = word_hash % len(self._buckets)
        index = self.size
        chain = self._buckets[bucket]
        if chain is None:
            chain = []
            self._buckets[bucket] = chain
        chain.append((word_hash, word, index))
        self.size += 1
        return index

    def _grow(self):
        larger = [None] * (2 * len(self._buckets))
        for chain in self._buckets:
            if chain is None:
                continue
            for entry in chain:
                bucket = entry[0] % len(larger)
                if larger[bucket] is None:
                    larger[bucket] = []
                larger[bucket].append(entry)
        self._buckets = larger
        self._rehashes += 1

    def stats(self):
        bucket_count = len(self._buckets)
        load = self.size / bucket_count
        longest = max((len(chain) for chain in self._buckets if chain), default=0)
        return {
            "words": self.size,
            "buckets": bucket_count,
            "load": load,
            "mean_chain": load,
            "max_chain": longest,
            "rehashes": self._rehashes,
        }
