import struct
import zlib


def wire(format, count, readings):
    result = bytearray(struct.pack('<4sII', (format + '!').encode(), count, 0))
    previous = accumulator = bits = 0
    for value, delta in readings:
        current = value & 65535
        if format == 'CL1':
            result.extend(struct.pack('<H', current))
        else:
            payload = current ^ previous if delta else current
            accumulator |= ((payload * 2) + int(delta)) << bits
            bits += 17
            while bits >= 8:
                result.append(accumulator & 255)
                accumulator >>= 8
                bits -= 8
        previous = current
    if bits:
        result.append(accumulator)
    result.extend(struct.pack('<I', zlib.crc32(result)))
    return result


def reseal(body):
    return body + struct.pack('<I', zlib.crc32(body))


class Source:
    def __init__(self, data, sizes):
        self.data = data
        self.sizes = sizes
        self.started = False
        self.finished = False

    def __iter__(self):
        if self.started or self.data is None:
            raise AssertionError('source is available once')
        self.started = True
        cursor = step = 0
        while cursor < len(self.data):
            end = min(cursor + self.sizes[step % len(self.sizes)], len(self.data))
            yield bytes(memoryview(self.data)[cursor:end])
            cursor = end
            step += 1
        self.finished = True

    def detach(self):
        assert self.finished
        self.data = None


def value_at(index, count):
    if index >= count - 3:
        return (5, 9, 9)[index - count + 3]
    word = (index * 1103515245 + 12345) & 0xffffffff
    return ((word ^ (word >> 16)) & 65535) - 32768
