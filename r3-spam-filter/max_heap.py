class MaxHeap:
    """Binary max-heap for any comparable value."""

    def __init__(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def top(self):
        return self._items[0]

    def push(self, value):
        items = self._items
        child = len(items)
        items.append(value)
        while child > 0:
            parent = (child - 1) // 2
            if items[parent] >= value:
                break
            items[child] = items[parent]
            child = parent
        items[child] = value

    def replace_top(self, value):
        self._items[0] = value
        self._sift_down()

    def pop(self):
        items = self._items
        value = items[0]
        last = items.pop()
        if items:
            self.replace_top(last)
        return value

    def _sift_down(self):
        items = self._items
        value = items[0]
        size = len(items)
        parent = 0
        child = 1
        while child < size:
            right = child + 1
            if right < size and items[child] < items[right]:
                child = right
            if items[child] <= value:
                break
            items[parent] = items[child]
            parent = child
            child = 2 * parent + 1
        items[parent] = value
