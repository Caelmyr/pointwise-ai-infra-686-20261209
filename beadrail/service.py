"""Make loading a source and delivering its physical beads one bounded operation."""
from .contracts import AssayError
from .order import Tickets, audit, compare, source_cards, window
from .rail import Sampling, assortment, census, specimen
from .ribbon import Ribbons, bead_window, card_at, delivery
from .wire.commands import command


class Bench:
    def __init__(self):
        self.ribbons = Ribbons()
        self.sampling = Sampling()
        self.tickets = Tickets(self.ribbons)

    def dispatch(self, op, fields):
        if op == 'open':
            return self.ribbons.open(**fields)
        if op == 'feed':
            ribbon = self.ribbons.get(fields['name'])
            staged = ribbon.prepare(fields['fragment'])
            self.sampling.deliver(ribbon.destination, staged[2])
            return ribbon.commit(staged)
        if op in ('finish', 'card', 'raw', 'ribbon', 'beads', 'delivery', 'locate'):
            return self.read_ribbon(op, fields)
        if op == 'quote':
            return self.tickets.quote(**fields)
        if op == 'paper':
            return self.tickets.paper(**fields)
        if op == 'window':
            return window(self.tickets, **fields)
        if op == 'sources':
            return source_cards(self.tickets, **fields)
        if op == 'audit':
            return audit(self.tickets, self.sampling)
        if op == 'compare':
            return compare(self.tickets, self.sampling, fields['job'])
        if op == 'specimen':
            return specimen(self.sampling, **fields)
        if op == 'census':
            return census(self.sampling, fields['mark'])
        if op == 'assortment':
            return assortment(self.sampling, **fields)
        if op == 'pull':
            job = fields['job']
            return self.sampling.pull(job, self.tickets.issued.get(job))
        if op == 'receipt':
            return self.sampling.receipt(**fields)
        if op == 'rail':
            return self.sampling.rail(**fields)
        if op == 'box':
            return self.sampling.box(**fields)
        if op == 'find':
            return self.sampling.find(**fields)
        return {'status': self.sampling.snapshot(), 'ribbons': self.ribbons.report(),
                'papers': self.tickets.inventory(), 'boxes': len(self.sampling.boxes)}

    def read_ribbon(self, op, fields):
        ribbon = self.ribbons.get(fields['name'])
        if op == 'finish':
            return ribbon.finish()
        if op == 'card':
            return ribbon.card(fields['number'])
        if op == 'beads':
            return bead_window(ribbon, fields['first'], fields['count'])
        if op == 'delivery':
            return delivery(ribbon, fields['number'])
        if op == 'locate':
            return card_at(ribbon, fields['position'])
        if op == 'raw':
            return ribbon.raw_window(fields['start'], fields['end'])
        return ribbon.view()


class Session:
    def __init__(self, replies):
        self.benches = {}
        self.replies = replies

    def accept(self, frame):
        if frame.error is not None:
            self.replies.send(dict(error=frame.error, line=frame.number, offset=frame.offset))
            return
        try:
            station, op, fields = command(frame.record)
            if op == 'traffic':
                answer = {'traffic': self.replies.traffic()}
            else:
                if station not in self.benches:
                    self.benches[station] = Bench()
                answer = self.benches[station].dispatch(op, fields)
        except AssayError as exc:
            answer = {'error': str(exc), 'line': frame.number}
        self.replies.send(answer)
