class Packer:
    def __init__(self):
        self.reservoir = 0
        self.available = 0
        self.output = bytearray()

    def put(self, field, width):
        self.reservoir |= field << self.available
        self.available += width
        while self.available >= 8:
            self.output.append(self.reservoir & 255)
            self.reservoir >>= 8
            self.available -= 8

    def drain(self):
        data = self.output
        self.output = bytearray()
        return data

    def finish(self):
        if self.available:
            self.output.append(self.reservoir)
            self.reservoir = 0
            self.available = 0
        return self.drain()
