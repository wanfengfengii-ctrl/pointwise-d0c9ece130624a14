from .errors import Rejected
from .limits import FRAGMENT


class Fragments:
    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.pending = memoryview(b'')
        self.offset = 0

    def _advance(self):
        try:
            chunk = next(self.chunks)
        except StopIteration:
            return False
        if not isinstance(chunk, bytes) or not 0 < len(chunk) <= FRAGMENT:
            raise Rejected('fragment', self.offset)
        self.pending = memoryview(chunk)
        return True

    def take(self, size):
        buffer = bytearray(size)
        filled = 0
        while filled < size:
            if not self.pending and not self._advance():
                raise Rejected('truncated', self.offset)
            take = min(size - filled, len(self.pending))
            buffer[filled:filled + take] = self.pending[:take]
            self.pending = self.pending[take:] if take < len(self.pending) else memoryview(b'')
            self.offset += take
            filled += take
        return buffer

    def end(self):
        if self.pending or self._advance():
            raise Rejected('trailing', self.offset)
