def window(start, size, total, limit):
    if not isinstance(start, int) or not isinstance(size, int):
        raise ValueError('integer coordinates required')
    if start < 0 or not 0 <= size <= limit or start + size > total:
        raise ValueError('window outside cassette or query size limit')
