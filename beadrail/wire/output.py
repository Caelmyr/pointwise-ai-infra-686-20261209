"""Send operator replies promptly while accounting for actual output bytes."""
import json


class Replies:
    def __init__(self, destination):
        self.destination = destination
        self.count = 0
        self.size = 0

    def send(self, message):
        encoded = json.dumps(message, ensure_ascii=False, separators=(',', ':')).encode('utf-8') + b'\n'
        self.destination.write(encoded)
        self.destination.flush()
        self.count += 1
        self.size += len(encoded)

    def traffic(self):
        return {'replies': self.count, 'bytes': self.size}
