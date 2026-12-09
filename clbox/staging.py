from .extent import Extent


class Staging:
    def __init__(self, medium):
        self.medium = medium
        self.start = medium.used
        self.cursor = self.start

    def append(self, data):
        if data:
            self.medium.write(self.cursor, data)
            self.cursor += len(data)

    def finish(self):
        return Extent(self.start, self.cursor - self.start)
