import struct
import zlib

from .errors import Rejected

TRAILER = struct.Struct('<I')


class Seal:
    def __init__(self):
        self.value = 0

    def feed(self, data):
        self.value = zlib.crc32(data, self.value)

    def bytes(self):
        return TRAILER.pack(self.value)

    def verify(self, trailer, offset):
        if trailer != self.bytes():
            raise Rejected('checksum', offset)
