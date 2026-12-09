"""Store original receipt cards and deliver only complete physical beads."""
from ..contracts import AssayError, MAX_MARKS, integer
from .card import packets, parse
from .ledger import Delivery


MAX_TAPE_BYTES = 64 * 1024
MAX_FRAGMENT = 16384


class Ribbon:
    def __init__(self, name, destination):
        self.name = name
        self.destination = destination
        self.pending = ''
        self.raw = bytearray()
        self.cards = []
        self.deliveries = []
        self.beads = []
        self.sealed = False

    def prepare(self, text):
        if self.sealed:
            raise AssayError('sealed')
        if not isinstance(text, str) or not text.isascii() or len(text) > MAX_FRAGMENT:
            raise AssayError('bad_fragment')
        incoming = text.encode('ascii')
        if len(self.raw) + len(incoming) > MAX_TAPE_BYTES:
            raise AssayError('tape_limit')
        new_cards = []
        new_beads = []
        for start, header, payload in packets(text):
            card = parse(self.name, len(self.cards) + len(new_cards), len(self.raw) + start, header, payload)
            new_cards.append(card)
            new_beads.extend(card.beads)
        if len(self.beads) + len(new_beads) > MAX_MARKS:
            raise AssayError('bead_limit')
        return incoming, new_cards, new_beads, ''

    def commit(self, staged):
        incoming, cards, beads, pending = staged
        if incoming:
            start = len(self.raw)
            self.deliveries.append(Delivery(start, start + len(incoming), len(self.cards), len(cards),
                                            len(self.beads), len(beads)))
        self.raw.extend(incoming)
        self.cards.extend(cards)
        self.beads.extend(beads)
        self.pending = pending
        return {'feed': self.name, 'cards': len(self.cards), 'marks': len(self.beads),
                'pending': self.pending, 'delivered': len(beads)}

    def finish(self):
        if not self.pending:
            self.sealed = True
        return {'finish': self.name, 'state': 'sealed' if self.sealed else 'pending', 'cards': len(self.cards)}

    def card(self, number):
        integer(number, 0, 4095, 'bad_card')
        if number >= len(self.cards):
            return {'ribbon': self.name, 'card': number, 'state': 'waiting'}
        return {'state': 'read', **self.cards[number].view()}

    def raw_window(self, start, end):
        integer(start, 0, len(self.raw), 'outside_tape')
        integer(end, start, len(self.raw), 'outside_tape')
        return {'raw': self.name, 'start': start, 'end': end, 'text': self.raw[start:end].decode('ascii')}

    def view(self):
        return {'ribbon': self.name, 'destination': self.destination, 'physical_bytes': len(self.raw),
                'cards': len(self.cards), 'marks': len(self.beads), 'pending': self.pending, 'sealed': self.sealed}


class Ribbons:
    def __init__(self):
        self.opened = {}

    def open(self, name, destination):
        if destination not in ('left', 'right', 'reference'):
            raise AssayError('bad_destination')
        previous = self.opened.get(name)
        if previous is None:
            self.opened[name] = Ribbon(name, destination)
        elif previous.destination != destination:
            raise AssayError('destination_locked')
        return self.opened[name].view()

    def get(self, name):
        if name not in self.opened:
            raise AssayError('unknown_ribbon')
        return self.opened[name]

    def report(self):
        return [ribbon.view() for ribbon in self.opened.values()]
