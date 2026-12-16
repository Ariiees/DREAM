"""Check the fixed byte limits, early delivery, dependencies and failure propagation."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest import TestCase, main
from unittest.mock import patch

from dream.read_plan import Entry, Extent, Pipeline, blocks, SELECTIVE_GAP, BLOCK_BYTES


def extent(i, sid, offset, size=1):
    return Extent(i, sid, offset, size, 'zstd', 0, 0, ((size,),))


def entry(r, deps=()):
    return Entry(dict(i=r.id, n=r.size), r, deps)


class SelectiveReads(TestCase):
    def test_gap_and_limit(self):
        a = extent(0, 0, 0)
        b = extent(1, 0, 1 + SELECTIVE_GAP, BLOCK_BYTES - SELECTIVE_GAP - 1)
        c = extent(2, 0, BLOCK_BYTES)
        d = extent(3, 0, BLOCK_BYTES + SELECTIVE_GAP + 2)
        self.assertEqual(list(blocks([b, d, c, a], False)), [[a, b], [c], [d]])
        self.assertEqual(list(blocks([b, d, c, a], True)), [[a], [b, c], [d]])

    @patch('dream.read_plan.os.posix_fadvise')
    def test_slices_skip_padding(self, advice):
        records = [extent(0, 0, 0), extent(1, 0, 3)]
        entries = {r.id: entry(r) for r in records}

        def decode(rec, group, data, deps):
            return {rec.id: bytes(data.result())}

        pipeline = Pipeline({0: 7}, 2, decode)
        try:
            with patch('dream.read_plan.os.pread', return_value=b'a--b') as read:
                actual = list(pipeline.deliver([0, 1], entries, False))
                self.assertEqual([v for _, v in actual], [b'a', b'b'])
                read.assert_called_once_with(7, 4, 0)
        finally:
            pipeline.close()

    @patch('dream.read_plan.os.posix_fadvise')
    def test_head_does_not_wait_for_other_file(self, advice):
        release = Event()
        records = [extent(i, i, 0) for i in range(3)]
        entries = {r.id: entry(r) for r in records}
        entries[2] = entry(records[2], ((1, 1, 0, 1),))

        def read(fd, size, off):
            if fd == 1 and not release.wait(10):
                raise TimeoutError('head delivery waited for unrelated bytes')
            return bytes([fd])

        def decode(rec, group, data, deps):
            self.assertTrue(all(d.done() for d in [data, *deps.values()]))
            prefix = b''.join(f.result()[i] for i, f in deps.items())
            return {rec.id: prefix + bytes(data.result())}

        pipeline = Pipeline({i:i for i in range(3)}, 1, decode)
        with patch('dream.read_plan.os.pread', side_effect=read), ThreadPoolExecutor(1) as runner:
            try:
                stream = pipeline.deliver([0, 2], entries, False)
                self.assertEqual(runner.submit(next, stream).result(timeout=5)[1], b'\x00')
                release.set()
                self.assertEqual([v for _, v in stream], [b'\x01\x02'])
            finally:
                release.set()
                pipeline.close()

    @patch('dream.read_plan.os.posix_fadvise')
    def test_short_read_is_fatal(self, advice):
        pipeline = Pipeline({0:0}, 1, lambda rec, group, data, deps: data.result())
        try:
            with patch('dream.read_plan.os.pread', return_value=b''):
                with self.assertRaises(EOFError):
                    list(pipeline.deliver([0], {0: entry(extent(0,0,0))}, False))
        finally:
            pipeline.close()


if __name__ == '__main__':
    main()
