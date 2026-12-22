class BeltItem:
    def __init__(self, name, picture, use=None, in_use=None, count=None):
        self.name = name
        self.picture = picture
        self.use = use
        self.in_use = in_use
        self.count = count

    @property
    def active(self):
        return bool(self.in_use and self.in_use())

    @property
    def amount(self):
        return str(self.count()) if self.count else ""


class Belt:
    def __init__(self):
        self.keys = "1234567890"
        self.items = [None] * len(self.keys)

    def add(self, item):
        if None not in self.items:
            raise ValueError(f"The belt has no room for {item.name}")
        self.items[self.items.index(None)] = item

    def remove(self, name):
        self.items = [None if item and item.name == name else item for item in self.items]

    def carries(self, name):
        return any(item and item.name == name for item in self.items)

    def key_of(self, name):
        return next((key for key, item in zip(self.keys, self.items) if item and item.name == name), None)

    def use(self, action):
        for key, item in zip(self.keys, self.items):
            if action == f"belt {key}" and item and item.use:
                item.use()
