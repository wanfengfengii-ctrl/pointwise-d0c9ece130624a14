class PageMeter:
    def __init__(self):
        self.total = 0

    def record(self):
        self.total += 1

    def mark(self):
        return self.total

    def since(self, mark):
        return self.total - mark
