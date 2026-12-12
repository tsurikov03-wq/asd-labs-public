class _Node:
    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None


class _AVLNode(_Node):
    __slots__ = ("height",)

    def __init__(self, key, value):
        super().__init__(key, value)
        self.height = 1


class _SearchTree:
    def __init__(self):
        self.root = None
        self._size = 0

    def size(self):
        return self._size

    def find(self, key):
        node = self.root
        while node is not None:
            if key < node.key:
                node = node.left
            elif node.key < key:
                node = node.right
            else:
                return node.value
        return None

    def items(self):
        stack = []
        node = self.root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key, node.value
            node = node.right


class BinarySearchTree(_SearchTree):
    def insert(self, key, value):
        if self.root is None:
            self.root = _Node(key, value)
            self._size = 1
            return True

        node = self.root
        while True:
            if key < node.key:
                if node.left is None:
                    node.left = _Node(key, value)
                    break
                node = node.left
            elif node.key < key:
                if node.right is None:
                    node.right = _Node(key, value)
                    break
                node = node.right
            else:
                node.value = value
                return False
        self._size += 1
        return True

    def erase(self, key):
        parent = None
        node = self.root
        while node is not None:
            if key == node.key:
                break
            parent = node
            node = node.left if key < node.key else node.right
        if node is None:
            return False

        if node.left is not None and node.right is not None:
            successor_parent = node
            successor = node.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left
            node.key, node.value = successor.key, successor.value
            parent, node = successor_parent, successor

        child = node.left if node.left is not None else node.right
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child
        self._size -= 1
        return True


def _height(node):
    return node.height if node is not None else 0


def _update_height(node):
    node.height = 1 + max(_height(node.left), _height(node.right))


def _rotate_left(node):
    upper = node.right
    node.right = upper.left
    upper.left = node
    _update_height(node)
    _update_height(upper)
    return upper


def _rotate_right(node):
    upper = node.left
    node.left = upper.right
    upper.right = node
    _update_height(node)
    _update_height(upper)
    return upper


def _balance(node):
    _update_height(node)
    difference = _height(node.left) - _height(node.right)
    if difference > 1:
        if _height(node.left.left) < _height(node.left.right):
            node.left = _rotate_left(node.left)
        return _rotate_right(node)
    if difference < -1:
        if _height(node.right.right) < _height(node.right.left):
            node.right = _rotate_right(node.right)
        return _rotate_left(node)
    return node


def _avl_insert(node, key, value):
    if node is None:
        return _AVLNode(key, value), True
    if key < node.key:
        node.left, added = _avl_insert(node.left, key, value)
    elif node.key < key:
        node.right, added = _avl_insert(node.right, key, value)
    else:
        node.value = value
        return node, False
    return (_balance(node) if added else node), added


def _extract_min(node):
    if node.left is None:
        return node.right, node
    node.left, minimum = _extract_min(node.left)
    return _balance(node), minimum


def _avl_erase(node, key):
    if node is None:
        return None, False
    if key < node.key:
        node.left, removed = _avl_erase(node.left, key)
    elif node.key < key:
        node.right, removed = _avl_erase(node.right, key)
    else:
        if node.left is None:
            return node.right, True
        if node.right is None:
            return node.left, True
        node.right, successor = _extract_min(node.right)
        node.key, node.value = successor.key, successor.value
        removed = True
    return (_balance(node) if removed else node), removed


class AVLTree(_SearchTree):
    def insert(self, key, value):
        self.root, added = _avl_insert(self.root, key, value)
        self._size += added
        return added

    def erase(self, key):
        self.root, removed = _avl_erase(self.root, key)
        self._size -= removed
        return removed
