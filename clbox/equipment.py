from .codec import token
from .header import Header, MAGIC
from .integrity import Seal
from .limits import MAX_SAMPLES
from .pack import Packer


def encode(format, count, readings):
    if format not in MAGIC or not 0 <= count <= MAX_SAMPLES:
        raise ValueError('invalid reel specification')
    header = Header(format, count)
    crc = Seal()
    head = header.encode()
    crc.feed(head)
    yield head
    packer = Packer()
    previous = 0
    seen = 0
    for signed, delta in readings:
        if seen >= count or not -32768 <= signed <= 32767:
            raise ValueError('invalid readings')
        value = signed & 65535
        field = value if format == 'CL1' else token(value, previous, delta)
        packer.put(field, header.width)
        previous = value
        seen += 1
        if len(packer.output) >= 8192:
            data = packer.drain()
            crc.feed(data)
            yield bytes(data)
    if seen != count:
        raise ValueError('reading count mismatch')
    data = packer.finish()
    if data:
        crc.feed(data)
        yield bytes(data)
    yield crc.bytes()
