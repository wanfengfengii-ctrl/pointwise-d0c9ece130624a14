import struct

ENTRY = struct.Struct('<IH')


class Index:
    """Checkpoint table kept on the fixed medium beside the reel bytes."""

    def __init__(self, medium, extent):
        self.medium = medium
        self.extent = extent
        self.entries = extent.length // ENTRY.size

    def checkpoint(self, position):
        data = self.extent.read(self.medium, position * ENTRY.size, ENTRY.size)
        return ENTRY.unpack(data)
