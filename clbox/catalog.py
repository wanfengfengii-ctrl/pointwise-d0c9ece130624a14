from dataclasses import dataclass

from .extent import Extent
from .header import Header


@dataclass(frozen=True)
class Receipt:
    number: int
    format: str
    count: int
    wire_size: int


@dataclass(frozen=True)
class Mounted:
    receipt: Receipt
    header: Header
    payload: Extent
    index: object


class Catalog:
    def __init__(self):
        self.incoming = False
        self.record = None
        self.next_number = 1

    def begin(self):
        if self.incoming or self.record is not None:
            raise RuntimeError('cassette is busy')
        self.incoming = True

    def end(self):
        self.incoming = False

    def publish(self, header, payload, index):
        receipt = Receipt(self.next_number, header.format, header.count, payload.length)
        self.record = Mounted(receipt, header, payload, index)
        self.next_number += 1
        return receipt

    def lookup(self, number):
        if self.record is None or self.record.receipt.number != number:
            raise KeyError(number)
        return self.record

    def eject(self):
        if self.incoming:
            raise RuntimeError('cassette is busy')
        self.record = None
