from dataclasses import dataclass
from struct import Struct

from .errors import Rejected
from .limits import MAX_SAMPLES

LAYOUT = Struct('<4sII')
MAGIC = {'CL1': b'CL1!', 'CL2': b'CL2!'}
FORMATS = {value: key for key, value in MAGIC.items()}


@dataclass(frozen=True)
class Header:
    format: str
    count: int

    @property
    def width(self):
        return 16 if self.format == 'CL1' else 17

    @property
    def body_size(self):
        return (self.width * self.count + 7) // 8

    @property
    def size(self):
        return LAYOUT.size + self.body_size + 4

    def encode(self):
        return LAYOUT.pack(MAGIC[self.format], self.count, 0)

    @classmethod
    def parse(cls, data):
        magic, count, reserved = LAYOUT.unpack(data)
        if magic not in FORMATS:
            raise Rejected('magic', 0)
        if count > MAX_SAMPLES:
            raise Rejected('length', 4)
        if reserved:
            raise Rejected('reserved', 8)
        return cls(FORMATS[magic], count)
