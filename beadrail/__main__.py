"""Stream a bead rail session from the terminal."""
import argparse
import sys

from .service import Session
from .wire.frames import stream
from .wire.output import Replies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--width', type=int, default=4096, help='maximum bytes per stdin read')
    args = parser.parse_args()
    if not 1 <= args.width <= 65536:
        parser.error('width must be 1 through 65536')
    session = Session(Replies(sys.stdout.buffer))
    for frame in stream(sys.stdin.buffer, args.width):
        session.accept(frame)


if __name__ == '__main__':
    main()
