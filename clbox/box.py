from . import ingest
from .catalog import Catalog
from .medium import Medium
from .review import Review


class Box:
    def __init__(self):
        self._medium = Medium()
        self._catalog = Catalog()
        self._review = Review(self._medium)

    @property
    def current(self):
        record = self._catalog.record
        return None if record is None else record.receipt

    @property
    def used(self):
        return self._medium.used

    @property
    def capacity(self):
        return self._medium.capacity

    def receive(self, fragments):
        self._catalog.begin()
        try:
            header, payload, index = ingest.receive(self._medium, fragments)
            return self._catalog.publish(header, payload, index)
        except BaseException:
            self._medium.discard()
            raise
        finally:
            self._catalog.end()

    def samples(self, number, first, count):
        return self._review.samples(self._catalog.lookup(number), first, count)

    def wire(self, number, offset, count):
        return self._review.wire(self._catalog.lookup(number), offset, count)

    def eject(self):
        self._catalog.eject()
        self._medium.discard()
