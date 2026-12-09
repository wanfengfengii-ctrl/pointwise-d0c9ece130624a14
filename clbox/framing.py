from .errors import Rejected
from .fragments import Fragments
from .header import Header, LAYOUT
from .integrity import Seal, TRAILER

BLOCK_SAMPLES = 1536


class Framed:
    def __init__(self, fragments):
        self.source = Fragments(fragments)
        self.head = self.source.take(LAYOUT.size)
        self.header = Header.parse(self.head)
        self.crc = Seal()
        self.crc.feed(self.head)

    def blocks(self):
        width = self.header.width
        for start in range(0, self.header.count, BLOCK_SAMPLES):
            count = min(BLOCK_SAMPLES, self.header.count - start)
            used = count * width
            data = self.source.take((used + 7) // 8)
            tail_bits = used % 8
            if tail_bits and data[-1] >> tail_bits:
                raise Rejected('padding', self.source.offset - 1)
            self.crc.feed(data)
            yield count, data

    def finish(self):
        offset = self.source.offset
        trailer = self.source.take(TRAILER.size)
        self.crc.verify(trailer, offset)
        self.source.end()
        return trailer
