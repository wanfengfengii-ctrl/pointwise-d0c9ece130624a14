from struct import iter_unpack


def peak_to_peak(data):
    if not data:
        return None
    series = iter_unpack('<h', data)
    low, = next(series)
    high = low
    for value, in series:
        if value < low:
            low = value
        if value > high:
            high = value
    return high - low
