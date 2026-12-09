import io
import json
import selectors
import subprocess
import sys
import unittest

from beadrail.wire.frames import MAX_RECORD, stream
from beadrail.wire.output import Replies
from tests.support import ROOT, data, run, source, take


class TestWire(unittest.TestCase):
    def test_widths(self):
        # TRAP-55: UTF-8 roll names on different rails and different stations.
        one = source('左道', 'left', ['A1', 'B1']) + source('ref', 'reference', ['A1', 'B1'])
        one += take('原票', 0, 2)
        alternate = source('左道', 'left', ['C2']) + source('ref', 'reference', ['C2'])
        alternate += take('原票', 0, 1)
        stages = one + [{**record, 'station': '另一台'} for record in alternate]
        actual = run(stages)
        for width in (1, 2, 7, 31, 65536):
            self.assertEqual(run(stages, width), actual)
        self.assertEqual([p['mark'] for p in actual[5]['samples']], ['A1', 'B1'])
        self.assertEqual([p['mark'] for p in actual[-1]['samples']], ['C2'])

    def test_final_box_line(self):
        # TRAP-58: an actual box lookup can be the final undelimited JSON record.
        specimen = (ROOT/'sample_data'/'normal.jsonl').read_bytes()
        first = run(specimen)
        self.assertEqual(first, run(specimen.rstrip(b'\n'), 1))
        self.assertTrue(first[-1]['matches'])
        self.assertEqual(first[-1]['samples'], first[-2]['samples'])
        self.assertEqual(first[-1]['box'], 0)

    def test_exact_bad_frame_byte_offsets(self):
        head = data(source('西', 'left', ['T4']))
        physical = b'\xef\xbb\xbf' + head + b'\n\xff\n[]\n' + data([dict(op='status')])
        result = run(physical, 1)
        self.assertEqual(result[2], dict(error='bad_utf8', line=4, offset=len(head)+4))
        self.assertEqual(result[3], dict(error='object_required', line=5, offset=len(head)+6))
        self.assertEqual(result[4]['status'][0]['next']['mark'], 'T4')

    def test_bounded_outer_line(self):
        long = b' ' * (MAX_RECORD + 1)
        row = list(stream(io.BytesIO(long + b'\n{"op":"traffic"}'), 901))
        self.assertEqual(row[0].error, 'record_limit')
        self.assertEqual(row[1].offset, len(long)+1)
        self.assertEqual(row[1].record, {'op': 'traffic'})

    def test_command_errors_preserve_session(self):
        operations = [dict(op=1), dict(op='status', foo=2), dict(op='box', number=True),
                      dict(op='open', name='\u0004', destination='right'), dict(op='status')]
        actual = run(operations)
        self.assertEqual([row['error'] for row in actual[:-1]],
                         ['unknown_operation', 'wrong_fields', 'bad_box', 'bad_name'])
        self.assertEqual(actual[-1]['boxes'], 0)
        self.assertEqual(actual[-1]['ribbons'], [])

    def test_physical_reply_counter(self):
        target = io.BytesIO()
        replies = Replies(target)
        replies.send({'rail': '道一'})
        replies.send({'samples': 2})
        actual = target.getvalue()
        self.assertEqual(replies.traffic(), {'replies': 2, 'bytes': len(actual)})
        self.assertEqual(len(actual), len(b'{"rail":"\xe9\x81\x93\xe4\xb8\x80"}\n{"samples":2}\n'))

    def test_status_arrives_before_input_ends(self):
        args = [sys.executable, '-B', '-m', 'beadrail', '--width', '1']
        with subprocess.Popen(args, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
            with selectors.DefaultSelector() as watch:
                watch.register(process.stdout, selectors.EVENT_READ)
                process.stdin.write(data([dict(op='status')]))
                process.stdin.flush()
                self.assertTrue(watch.select(2))
                reply = json.loads(process.stdout.readline())
                self.assertIsNone(process.poll())
            self.assertEqual(reply['status'][1]['seen'], 0)
            process.stdin.close()
            self.assertEqual(process.wait(timeout=3), 0)
