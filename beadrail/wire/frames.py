"""Read outer JSON records as bytes without waiting for the full session."""
from dataclasses import dataclass
import json


MAX_RECORD = 524288


@dataclass(frozen=True, slots=True)
class Frame:
    number: int
    offset: int
    record: dict | None
    error: str | None = None


class Records:
    def __init__(self):
        self.pending = bytearray()
        self.discarded = 0
        self.offset = 0
        self.number = 1

    def extend(self, raw):
        if self.discarded:
            self.discarded += len(raw)
        elif len(self.pending) + len(raw) > MAX_RECORD:
            self.discarded = len(self.pending) + len(raw)
            self.pending.clear()
        else:
            self.pending.extend(raw)

    def finish(self, separator):
        offset, number = self.offset, self.number
        if self.discarded:
            self.offset += self.discarded + separator
            self.number += 1
            self.discarded = 0
            return Frame(number, offset, None, 'record_limit')
        block = bytes(self.pending)
        self.pending.clear()
        self.offset += len(block) + separator
        self.number += 1
        if offset == 0:
            block = block.removeprefix(b'\xef\xbb\xbf')
        if not block.strip():
            return None
        try:
            record = json.loads(block.decode('utf-8'))
        except UnicodeDecodeError:
            return Frame(number, offset, None, 'bad_utf8')
        except (ValueError, RecursionError):
            return Frame(number, offset, None, 'bad_record')
        if not isinstance(record, dict):
            return Frame(number, offset, None, 'object_required')
        return Frame(number, offset, record)

    def block(self, raw):
        pieces = raw.split(b'\n')
        for piece in pieces[:-1]:
            self.extend(piece)
            frame = self.finish(1)
            if frame is not None:
                yield frame
        self.extend(pieces[-1])

    def end_of_input(self):
        if self.pending or self.discarded:
            frame = self.finish(0)
            if frame is not None:
                yield frame


def stream(source, width):
    records = Records()
    while raw := source.read1(width):
        yield from records.block(raw)
    yield from records.end_of_input()
