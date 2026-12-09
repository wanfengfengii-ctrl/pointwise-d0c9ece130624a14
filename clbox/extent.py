from dataclasses import dataclass

from .limits import PAGE


@dataclass(frozen=True)
class Extent:
    start: int
    length: int

    def read(self, medium, offset, size):
        if offset < 0 or size < 0 or offset + size > self.length:
            raise IndexError('range outside extent')
        result = bytearray(size)
        cursor = self.start + offset
        filled = 0
        while filled < size:
            index, inner = divmod(cursor, PAGE)
            page = medium.read_page(index)
            take = min(size - filled, PAGE - inner)
            result[filled:filled + take] = memoryview(page)[inner:inner + take]
            cursor += take
            filled += take
        return bytes(result)
