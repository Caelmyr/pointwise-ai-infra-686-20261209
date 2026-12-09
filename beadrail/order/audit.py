"""Compare an immutable reference sheet with the eventual physical box."""


def compare(tickets, sampling, job):
    paper = tickets.issued.get(job)
    if paper is None:
        return {'compare': job, 'state': 'unknown_paper'}
    actual = sampling.closed.get(job)
    if actual is None:
        return {'compare': job, 'state': 'waiting', 'size': paper.count}
    differences = []
    same_count = 0
    for index, (reference, (lane, actual_bead)) in enumerate(zip(paper.reference, actual.stored)):
        if reference.mark == actual_bead.mark:
            same_count += 1
        else:
            differences.append({'index': index, 'expected': reference.view(), 'lane': lane,
                                'actual': actual_bead.view()})
    return {'compare': job, 'state': 'checked', 'box': actual.number,
            'matches': same_count, 'size': paper.count, 'differences': differences}


def audit(tickets, sampling):
    result = {'pending': [], 'accurate': [], 'different': []}
    for job in tickets.issued:
        comparison = compare(tickets, sampling, job)
        if comparison['state'] == 'waiting':
            result['pending'].append({'job': job, 'size': comparison['size']})
        elif comparison['differences']:
            result['different'].append({'job': job, 'box': comparison['box'],
                                        'differences': len(comparison['differences'])})
        else:
            result['accurate'].append({'job': job, 'box': comparison['box'], 'size': comparison['size']})
    return {'audit': result}
