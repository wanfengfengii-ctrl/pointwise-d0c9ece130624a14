from dataclasses import dataclass
from struct import pack_into

from . import legacy
from .codec import values
from .header import LAYOUT
from .limits import BLOCK_SAMPLES, SAMPLE_WINDOW, WIRE_WINDOW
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
                raw = self._cl2_samples(record, start, count)
        return Samples(raw, peak_to_peak(raw), self.medium.meter.since(mark))

    def _cl2_samples(self, record, start, count):
        """Replay the XOR chain from the nearest block checkpoint.

        A block checkpoint holds the value just before its first sample, so
        decoding from it and dropping the in-block prefix restores the chain.
        """
        slot = start // BLOCK_SAMPLES
        offset, previous = record.index.checkpoint(slot)
        span = start - slot * BLOCK_SAMPLES + count
        body = record.payload.read(self.medium, LAYOUT.size + offset,
                                   (span * 17 + 7) // 8)
        result = bytearray(count * 2)
        dropped = start - slot * BLOCK_SAMPLES
        for index, value in enumerate(values(body, span, 0, previous)):
            if index >= dropped:
                pack_into('<H', result, (index - dropped) * 2, value)
        return bytes(result)

    def wire(self, record, offset, count):
        window(offset, count, record.receipt.wire_size, WIRE_WINDOW)
        mark = self.medium.meter.mark()
        data = record.payload.read(self.medium, offset, count)
        return Wire(data, self.medium.meter.since(mark))
