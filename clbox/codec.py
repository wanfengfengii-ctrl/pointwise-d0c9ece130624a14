from .bits import fields


def token(value, previous, delta):
    return ((value ^ previous) << 1 | 1) if delta else value << 1


def values(body, count, skip=0, previous=0):
    for field in fields(body, 17, count, skip):
        value = field >> 1
        if field & 1:
            value ^= previous
        yield value
        previous = value
