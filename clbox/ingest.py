from .framing import Framed
from .header import LAYOUT
from .index import ENTRY, Index
from .staging import Staging


def receive(medium, fragments):
    """Store the reel verbatim and attach a checkpoint of each byte-aligned block."""
    frame = Framed(fragments)
    writer = Staging(medium)
    writer.append(frame.head)
    table = bytearray()
    for start, samples, data, offset, previous in frame.blocks():
        table += ENTRY.pack(offset - LAYOUT.size, previous)
        writer.append(data)
    frame.finish()
    writer.append(frame.crc.bytes())
    entries = Staging(medium)
    entries.append(table)
    return frame.header, writer.finish(), Index(medium, entries.finish())
