"""Feed real bead rail sessions to the CLI."""
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent


def data(rows):
    return b''.join(f'{json.dumps(record, ensure_ascii=False)}\n'.encode() for record in rows)


def run(rows, width=4096):
    incoming = rows if isinstance(rows, bytes) else data(rows)
    args = [sys.executable, '-B', '-m', 'beadrail', '--width', str(width)]
    completed = subprocess.run(args, cwd=ROOT, input=incoming, check=True, capture_output=True)
    return [json.loads(line) for line in completed.stdout.splitlines()]


def card(number, marks):
    content = f'{number}/' + ','.join(marks)
    return f'{len(content)}:{content}'


def open_(name, destination):
    return dict(op='open', name=name, destination=destination)


def feed(name, fragment):
    return dict(op='feed', name=name, fragment=fragment)


def source(name, destination, marks):
    return [open_(name, destination), feed(name, card(0, marks))]


def issue(job, start, count, name='ref'):
    return dict(op='quote', name=name, job=job, start=start, count=count)


def take(job, start, count, name='ref'):
    return [issue(job, start, count, name), dict(op='pull', job=job)]
