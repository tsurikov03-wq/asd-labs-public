from max_heap import MaxHeap


def _median_index(items, lo, hi):
    mid = (lo + hi) // 2
    if items[mid] < items[lo]:
        lo, mid = mid, lo
    if items[hi] < items[mid]:
        mid, hi = hi, mid
    return lo if items[mid] < items[lo] else mid


def _quickselect(items, k, first_pivot):
    target = k - 1
    lo = 0
    hi = len(items) - 1
    while lo < hi:
        pivot_index = lo if first_pivot else _median_index(items, lo, hi)
        pivot = items[pivot_index]
        left, right = lo, hi
        while True:
            while items[left] < pivot:
                left += 1
            while pivot < items[right]:
                right -= 1
            if left >= right:
                break
            items[left], items[right] = items[right], items[left]
            left += 1
            right -= 1
        if target <= right:
            hi = right
        else:
            lo = right + 1


def choose_neighbors(items, k, method, first_pivot=False):
    """Candidates are (distance, input line number, label ID) tuples."""
    k = min(k, len(items))
    if k == 0:
        return []
    if method == "sort":
        items.sort()
        return items[:k]
    if method == "heap":
        heap = MaxHeap()
        for item in items[:k]:
            heap.push(item)
        for i in range(k, len(items)):
            if items[i] < heap.top():
                heap.replace_top(items[i])
        result = [None] * k
        for i in range(k - 1, -1, -1):
            result[i] = heap.pop()
        return result

    if k < len(items):
        _quickselect(items, k, first_pivot)
    result = items[:k]
    result.sort()
    return result
