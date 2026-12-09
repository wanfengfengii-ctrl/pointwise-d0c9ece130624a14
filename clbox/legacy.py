from .header import LAYOUT


def sample_bytes(medium, record, start, count):
    return record.payload.read(medium, LAYOUT.size + 2 * start, 2 * count)
