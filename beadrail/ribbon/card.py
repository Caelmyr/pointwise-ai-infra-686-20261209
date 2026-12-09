"""A serialized physical card and the exact positions of its bead marks."""
from dataclasses import dataclass
import re

from ..contracts import AssayError, MARK, MAX_CARD, MAX_CARDS


HEADER = re.compile(r'([1-9][0-9]{0,3}):')
CARD_NUMBER = re.compile(r'(?:0|[1-9][0-9]{0,3})\Z')


@dataclass(frozen=True, slots=True)
class Bead:
    ribbon: str
    card: int
    index: int
    mark: str
    offset: int

    def view(self):
        return {'ribbon': self.ribbon, 'card': self.card, 'index': self.index,
                'mark': self.mark, 'offset': self.offset}


@dataclass(frozen=True, slots=True)
class Card:
    name: str
    number: int
    offset: int
    raw: str
    beads: tuple

    def view(self):
        return {'ribbon': self.name, 'card': self.number, 'offset': self.offset,
                'raw': self.raw, 'marks': [bead.view() for bead in self.beads]}


def parse(name, allowed_number, offset, header, payload):
    serial, delimiter, record = payload.partition('/')
    if not delimiter or not CARD_NUMBER.fullmatch(serial):
        raise AssayError('bad_card_number')
    number = int(serial)
    if number >= MAX_CARDS or number != allowed_number:
        raise AssayError('card_order')
    start = offset + len(header) + len(serial) + 1
    beads = []
    for index, strand in enumerate(record.split(',')):
        if not MARK.fullmatch(strand):
            raise AssayError('bad_stamp')
        beads.append(Bead(name, number, index, strand, start))
        start += len(strand) + 1
    return Card(name, number, offset, header + payload, tuple(beads))


def packets(raw):
    cursor = 0
    while cursor < len(raw):
        header = HEADER.match(raw, cursor)
        if header is None:
            break
        length = int(header[1])
        if length > MAX_CARD:
            raise AssayError('card_limit')
        start = header.end()
        if start + length > len(raw):
            break
        yield cursor, raw[cursor:start], raw[start:start + length]
        cursor = start + length


def split_frames(text):
    """Split a byte/character stream at complete tight-packed card frames.

    Unlike :func:`packets`, the unconsumed suffix is returned so a card whose
    bytes arrive across several ``feed`` calls can be reassembled.  Each frame
    is ``(cursor, header, payload, end)`` with ``cursor`` relative to
    ``text``.  A header declaring more than :data:`MAX_CARD` body bytes is a
    hard rejection even when the body has not arrived yet.
    """
    frames = []
    cursor = 0
    total = len(text)
    while cursor < total:
        header = HEADER.match(text, cursor)
        if header is None:
            break
        length = int(header.group(1))
        if length > MAX_CARD:
            raise AssayError('card_limit')
        body_start = header.end()
        body_end = body_start + length
        if body_end > total:
            break
        frames.append((cursor, text[cursor:body_start], text[body_start:body_end], body_end))
        cursor = body_end
    return frames, text[cursor:]
