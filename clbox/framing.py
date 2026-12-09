from .errors import Rejected
from .fragments import Fragments
from .header import Header, LAYOUT
from .integrity import Seal, TRAILER
from .limits import BLOCK_SAMPLES


class Framed:
    """Walk one reel, leaving its wire octets exactly as received.

    Blocks are byte aligned: 1536 samples are 24576 bits (CL1) or 26112 bits
    (CL2), and every partial tail only occurs in the final block.
    """

    def __init__(self, fragments):
        self.source = Fragments(fragments)
        self.head = self.source.take(LAYOUT.size)
        self.header = Header.parse(self.head)
        self.crc = Seal()
        self.crc.feed(self.head)

    def blocks(self):
        count = self.header.count
        width = self.header.width
        previous = 0
        for start in range(0, count, BLOCK_SAMPLES):
            samples = min(BLOCK_SAMPLES, count - start)
            bits = samples * width
            offset = self.source.offset
            data = self.source.take((bits + 7) // 8)
            tail = bits % 8
            if tail and data[-1] >> tail:
                raise Rejected('padding', offset + len(data) - 1)
            self.crc.feed(data)
            yield start, samples, data, offset, previous
            if self.header.format == 'CL2':
                previous = last_value(data, samples, previous)

    def finish(self):
        offset = self.source.offset
        trailer = self.source.take(TRAILER.size)
        self.crc.verify(trailer, offset)
        self.source.end()
        return trailer


def last_value(data, samples, previous):
    """Decode a byte-aligned CL2 block and return its final value."""
    from .codec import values
    value = previous
    for value in values(data, samples, 0, previous):
        pass
    return value
