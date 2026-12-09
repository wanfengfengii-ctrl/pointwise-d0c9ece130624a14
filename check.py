import struct
import sys
import tracemalloc

from clbox import Box, Rejected
from clbox.equipment import encode
from clbox.limits import BUFFER_BUDGET, CAPACITY, MAX_SAMPLES, READ_PAGES
from fixtures import Source, reseal, value_at, wire


def mount(box, data, sizes=(1, 17, 65536, 3)):
    source = Source(data, sizes)
    receipt = box.receive(source)
    source.detach()
    assert source.data is None
    return receipt


def samples(result):
    return [value for value, in struct.iter_unpack('<h', result.raw)]


def reject(box, data, code, sizes=(1,)):
    try:
        box.receive(Source(data, sizes))
    except Rejected as error:
        assert error.code == code, (error.code, code)
        assert box.current is None and box.used == 0
        try:
            box.wire(1, 0, 1)
        except KeyError:
            return error
        raise AssertionError('rejected reel is readable')
    raise AssertionError('malformed reel was accepted')


def normal():
    box = Box()
    cl1 = [(-32768, False), (32767, False), (-1, False), (0, False)]
    incoming = wire('CL1', len(cl1), cl1)
    assert b''.join(encode('CL1', len(cl1), cl1)) == incoming
    legacy = mount(box, incoming, (1,))
    assert legacy.format == 'CL1' and legacy.wire_size == len(incoming)
    result = box.samples(legacy.number, 0, 4)
    assert samples(result) == [-32768, 32767, -1, 0]
    assert result.peak_to_peak == 65535 and result.pages == 1
    assert box.wire(legacy.number, 0, len(incoming)).data == incoming
    assert samples(box.samples(legacy.number, 1, 2)) == [32767, -1]
    box.eject()
    for format in ('CL1', 'CL2'):
        data = wire(format, 0, [])
        receipt = mount(box, data, (1,))
        result = box.samples(receipt.number, 0, 0)
        assert result.raw == b'' and result.peak_to_peak is None and result.pages == 0
        assert box.wire(receipt.number, len(data), 0).data == b''
        assert box.wire(receipt.number, 0, len(data)).data == data
        box.eject()
    good = wire('CL2', 3, [(5, True), (9, True), (9, True)])
    bad_magic = bytearray(good)
    bad_magic[0] = 0
    bad_count = bytearray(good)
    struct.pack_into('<I', bad_count, 4, MAX_SAMPLES + 1)
    reserved = bytearray(good)
    reserved[11] = 1
    padded = bytearray(good[:-4])
    padded[-1] |= 128
    bad_crc = bytearray(good)
    bad_crc[-1] ^= 128
    for data, code in (
        (bad_magic, 'magic'), (bad_count, 'length'), (reserved, 'reserved'),
        (reseal(padded), 'padding'), (bad_crc, 'checksum'), (good[:7], 'truncated'),
        (good[:16], 'truncated'), (good[:-1], 'truncated'),
        (good + b'x', 'trailing'), (bytes(65537), 'fragment'),
    ):
        reject(box, data, code, (65537,) if code == 'fragment' else (1,))
    def paused():
        yield bytes(good[:-4])
        assert box.current is None
        yield bytes(good[-4:])
    receipt = box.receive(paused())
    assert samples(box.samples(receipt.number, 0, 3)) == [5, 9, 9]
    assert box.wire(receipt.number, 0, len(good)).data == good
    for fn, args in ((box.samples, (-1, 1)), (box.samples, (2, 2)), (box.wire, (len(good), 1))):
        try:
            fn(receipt.number, *args)
        except ValueError:
            continue
        raise AssertionError('invalid query accepted')
    print('NORMAL_OK CL1, empty, fragments, validation and same-session recovery')
    return 0


def incident():
    box = Box()
    observed = []
    expected = []
    correct_samples = True
    correct_wire = True
    for mode in (True, False):
        readings = [(5, True), (9, True), (9, mode)]
        incoming = wire('CL2', len(readings), readings)
        assert b''.join(encode('CL2', len(readings), readings)) == incoming
        receipt = mount(box, incoming, (1,))
        result = box.samples(receipt.number, 1, 2)
        loaded = box.wire(receipt.number, 0, len(incoming))
        observed.append(loaded.data.hex())
        expected.append(incoming.hex())
        correct_samples &= samples(result) == [9, 9] and result.peak_to_peak == 0 and result.pages <= READ_PAGES
        correct_wire &= loaded.data == incoming and loaded.pages <= READ_PAGES
        print(f'INCIDENT mode={int(mode)} samples={samples(result)} p2p={result.peak_to_peak} wire_exact={loaded.data == incoming}')
        box.eject()
    assert expected[0] != expected[1]
    if not correct_samples or not correct_wire:
        print(f'REEL_EVIDENCE_MISMATCH samples_ok={correct_samples} wire_ok={correct_wire} stored={observed} received={expected}')
        return 1
    print('INCIDENT_OK both views after source detach')
    return 0


def measured(call, *args):
    tracemalloc.start()
    try:
        base = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        result = call(*args)
        return result, tracemalloc.get_traced_memory()[1] - base
    finally:
        tracemalloc.stop()


def full():
    n = MAX_SAMPLES
    data = wire('CL2', n, ((value_at(i, n), 0 < i < n - 1) for i in range(n)))
    box = Box()
    source = Source(data, (65536, 1, 8191, 17))
    receipt, intake_peak = measured(box.receive, source)
    source.detach()
    query_peak = max_pages = bad_samples = bad_wire = 0
    reads = 0
    old_read = box._medium.read_page
    def counted(page):
        nonlocal reads
        reads += 1
        return old_read(page)
    box._medium.read_page = counted
    budget_ok = 0 <= box.used <= box.capacity <= CAPACITY and intake_peak <= BUFFER_BUDGET
    for first, count in ((0, 2048), (1535, 2048), (2047, 2048), (2049, 2048), (3850, 2048),
                         (n - 2049, 2048), (n - 2, 2), (n, 0)):
        before = reads
        result, peak = measured(box.samples, receipt.number, first, count)
        used = reads - before
        wanted = [value_at(i, n) for i in range(first, first + count)]
        expected_swing = max(wanted) - min(wanted) if wanted else None
        bad_samples += samples(result) != wanted or result.peak_to_peak != expected_swing
        budget_ok &= result.pages == used and used <= READ_PAGES and peak <= BUFFER_BUDGET
        query_peak, max_pages = max(query_peak, peak), max(max_pages, used)
    for first, count in ((0, 4096), (4095, 4096), (40959, 4096),
                         (len(data) - 4103, 4096), (len(data) - 4096, 4096), (len(data), 0)):
        before = reads
        result, peak = measured(box.wire, receipt.number, first, count)
        used = reads - before
        bad_wire += result.data != data[first:first + count]
        budget_ok &= result.pages == used and used <= READ_PAGES and peak <= BUFFER_BUDGET
        query_peak, max_pages = max(query_peak, peak), max(max_pages, used)
    print(f'FULL n={n} sample_mismatches={bad_samples} wire_mismatches={bad_wire} '
          f'used={box.used} intake_peak={intake_peak} query_peak={query_peak} max_read_pages={max_pages}')
    return int(bool(bad_samples or bad_wire or not budget_ok))


def demo():
    box = Box()
    data = wire('CL2', 3, [(-2, True), (3, True), (3, True)])
    bad = bytearray(data)
    bad[-1] ^= 1
    rejected = reject(box, bad, 'checksum', (1,))
    print(f'REJECT code={rejected.code} current={box.current}')
    receipt = mount(box, data, (1, 2, 9))
    result = box.samples(receipt.number, 0, receipt.count)
    loaded = box.wire(receipt.number, 0, receipt.wire_size)
    exact = loaded.data == data
    print(f'SAMPLES reel={receipt.number} values={samples(result)} peak_to_peak={result.peak_to_peak} pages={result.pages}')
    print(f'ORIGINAL reel={receipt.number} exact={exact} bytes={len(loaded.data)} pages={loaded.pages}')
    return int(not (samples(result) == [-2, 3, 3] and result.peak_to_peak == 5 and exact
                    and result.pages <= READ_PAGES and loaded.pages <= READ_PAGES))


def main(mode):
    if mode == 'verify':
        return normal() | incident() | full()
    return {'normal': normal, 'incident': incident, 'full': full, 'demo': demo}[mode]()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
