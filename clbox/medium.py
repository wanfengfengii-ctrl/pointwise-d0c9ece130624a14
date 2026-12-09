from .limits import CAPACITY, PAGE
from .meter import PageMeter


class Medium:
    def __init__(self):
        self._data = bytearray(CAPACITY)
        self.meter = PageMeter()
        self.used = 0

    @property
    def capacity(self):
        return len(self._data)

    def write(self, offset, data):
        end = offset + len(data)
        if offset < 0 or end > self.capacity:
            raise BufferError('cassette capacity exceeded')
        self._data[offset:end] = data
        self.used = max(self.used, end)

    def read_page(self, index):
        start = index * PAGE
        if index < 0 or start >= self.used:
            raise IndexError('page outside written space')
        self.meter.record()
        return bytes(memoryview(self._data)[start:start + PAGE])

    def discard(self):
        self.used = 0
