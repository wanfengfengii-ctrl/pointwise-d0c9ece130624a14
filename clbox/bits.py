def fields(data, width, count, skip=0):
    if not count:
        return
    octets = iter(data)
    reservoir = next(octets) >> skip
    available = 8 - skip
    mask = (1 << width) - 1
    for _ in range(count):
        while available < width:
            reservoir |= next(octets) << available
            available += 8
        yield reservoir & mask
        reservoir >>= width
        available -= width
