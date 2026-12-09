"""Reference mark windows and the original card on which a ticket relies."""
from ..contracts import MAX_READ, integer


def window(tickets, job, first, count):
    integer(first, 0, MAX_READ, 'outside_ticket')
    integer(count, 0, MAX_READ - first, 'count_limit')
    ticket = tickets.issued.get(job)
    result = {'window': job, 'first': first, 'count': count}
    if ticket is None:
        return {**result, 'state': 'unknown_paper'}
    if first + count > len(ticket.reference):
        return {**result, 'state': 'outside_ticket'}
    subset = ticket.reference[first:first+count]
    return {**result, 'state': 'read', 'marks': [bead.view() for bead in subset],
            'cards': list(dict.fromkeys(bead.card for bead in subset))}


def source_cards(tickets, job):
    ticket = tickets.issued.get(job)
    if ticket is None:
        return {'sources': job, 'state': 'unknown_paper'}
    reference = tickets.ribbons.get(ticket.ribbon)
    cards = dict.fromkeys(bead.card for bead in ticket.reference)
    return {'sources': job, 'state': 'read', 'cards': [reference.card(number) for number in cards]}
