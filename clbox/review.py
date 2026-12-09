from dataclasses import dataclass
from struct import pack_into

from . import legacy
from .codec import values
from .header import LAYOUT
from .limits import SAMPLE_WINDOW, WIRE_WINDOW
from .ranges import window
from .statistics import peak_to_peak


@dataclass(frozen=True)
class Samples:
    raw: bytes
    peak_to_peak: object
    pages: int


@dataclass(frozen=True)
class Wire:
    data: bytes
    pages: int


class Review:
    def __init__(self, medium):
        self.medium = medium

    def samples(self, record, start, count):
        window(start, count, record.header.count, SAMPLE_WINDOW)
        mark = self.medium.meter.mark()
        raw = b''
        if count:
            if record.header.format == 'CL1':
                raw = legacy.sample_bytes(self.medium, record, start, count)
            else:
                offset, skip = divmod(start * 17, 8)
                length = (skip + count * 17 + 7) // 8
                body = record.payload.read(self.medium, LAYOUT.size + offset, length)
                result = bytearray(count * 2)
                for index, value in enumerate(values(body, count, skip)):
                    pack_into('<H', result, index * 2, value)
                raw = bytes(result)
        return Samples(raw, peak_to_peak(raw), self.medium.meter.since(mark))

    def wire(self, record, offset, count):
        window(offset, count, record.receipt.wire_size, WIRE_WINDOW)
        mark = self.medium.meter.mark()
        data = record.payload.read(self.medium, offset, count)
        return Wire(data, self.medium.meter.since(mark))
