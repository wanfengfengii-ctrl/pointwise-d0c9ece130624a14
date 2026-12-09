from .codec import token, values
from .framing import Framed
from .integrity import Seal
from .pack import Packer
from .staging import Staging


def receive(medium, fragments):
    frame = Framed(fragments)
    writer = Staging(medium)
    writer.append(frame.head)
    crc = Seal()
    crc.feed(frame.head)
    packer = Packer()
    previous = 0
    for count, data in frame.blocks():
        if frame.header.format == 'CL2':
            for value in values(data, count, previous=previous):
                packer.put(token(value, previous, True), 17)
                previous = value
            data = packer.drain()
        writer.append(data)
        crc.feed(data)
    remainder = packer.finish()
    writer.append(remainder)
    crc.feed(remainder)
    frame.finish()
    writer.append(crc.bytes())
    return frame.header, writer.finish()
