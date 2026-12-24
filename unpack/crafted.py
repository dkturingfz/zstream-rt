"""Random DEFLATE streams that no compressor writes: codes of up to 15 bits, codes with one symbol or none, any mix of
blocks, matches at any distance, and invalid symbols."""

import random

LENGTH_EXTRAS = [0] * 8 + [n // 4 for n in range(4, 24)] + [0]
LENGTHS = [3 + sum(1 << extra for extra in LENGTH_EXTRAS[:n]) for n in range(28)] + [258]
DISTANCE_EXTRAS = [0, 0] + [n // 2 for n in range(28)]
DISTANCES = [1 + sum(1 << extra for extra in DISTANCE_EXTRAS[:n]) for n in range(30)]
ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]
FIXED = [8] * 144 + [9] * 112 + [7] * 24 + [8] * 8


class Bits:
    def __init__(self):
        self.bits = []

    def number(self, value, count):
        self.bits += [value >> n & 1 for n in range(count)]

    def code(self, code):
        value, count = code
        self.bits += [value >> n & 1 for n in reversed(range(count))]

    def align(self):
        self.bits += [0] * (-len(self.bits) % 8)

    def bytes(self):
        self.align()
        return int("0" + "".join(map(str, reversed(self.bits))), 2).to_bytes(len(self.bits) // 8, "little")


def tree(symbols, size, most):
    """The lengths of a complete code for these symbols, or of a code of one bit for a single one"""
    lengths, deep = [1] * min(len(symbols), 2), random.random() < 0.4
    while len(lengths) < len(symbols):
        open_ones = [n for n in range(len(lengths)) if lengths[n] < most]
        at = max(open_ones, key=lambda n: lengths[n] if deep and random.random() < 0.8 else random.random())
        lengths += [lengths.pop(at) + 1] * 2
    random.shuffle(lengths)
    of = dict(zip(symbols, lengths))
    return [of.get(symbol, 0) for symbol in range(size)]


def codes(lengths):
    out, code = {}, 0
    for length in range(1, 16):
        for symbol in (s for s, l in enumerate(lengths) if l == length):
            out[symbol] = code, length
            code += 1
        code <<= 1
    return out


def header(bits, literals, distances):
    """Writes the two codes, with repeats taken or not at random."""
    count = max(257, max(s for s, l in enumerate(literals) if l) + 1)
    back = max([1] + [s + 1 for s, l in enumerate(distances) if l])
    if random.random() < 0.3:
        count, back = 286, 30
    lengths, parts, at = literals[:count] + distances[:back], [], 0
    while at < len(lengths):
        run = 1
        while at + run < len(lengths) and lengths[at + run] == lengths[at]:
            run += 1
        part, took = (lengths[at], 0, 0), 1
        if random.random() < 0.8:
            if lengths[at] == 0 and run >= 11:
                took = min(run, 138)
                part = 18, took - 11, 7
            elif lengths[at] == 0 and run >= 3:
                took = min(run, 10)
                part = 17, took - 3, 3
            elif at and lengths[at] == lengths[at - 1] and run >= 3:
                took = min(run, 6)
                part = 16, took - 3, 2
        parts.append(part)
        at += took
    used = {part[0] for part in parts}
    while len(used) < 2:
        used.add(random.randrange(19))
    first = tree(sorted(used), 19, 7)
    sent = max(4, max(n for n in range(19) if first[ORDER[n]]) + 1)
    bits.number(count - 257, 5)
    bits.number(back - 1, 5)
    bits.number(sent - 4, 4)
    for n in range(sent):
        bits.number(first[ORDER[n]], 3)
    first = codes(first)
    for symbol, extra, size in parts:
        bits.code(first[symbol])
        bits.number(extra, size)


def block(bits, out, last, bad):
    """Writes a block, and adds what it stands for to `out`. Says whether it ended in something invalid."""
    bits.number(last, 1)
    kind = random.choices([0, 1, 2], [1, 2, 7])[0]
    bits.number(kind, 2)
    if kind == 0:
        data = random.randbytes(random.choice([0, 1, 7, 300, 40000]))
        bits.align()
        bits.number(len(data), 16)
        bits.number(len(data) ^ 0xFFFF, 16)
        for byte in data:
            bits.number(byte, 8)
        out += data
        return False
    if kind == 1:
        literals, distances = FIXED, [5] * 32
    else:
        bytes_used = random.sample(range(256), random.choice([1, 2, 5, 20, 60, 150, 256]))
        lengths_used = random.sample(range(257, 286), random.choice([0, 1, 3, 10, 29]))
        literals = tree([*bytes_used, 256, *lengths_used], 286, 15)
        distances = tree(random.sample(range(30), random.choice([0, 1, 1, 2, 4, 12, 30])), 30, 15)
        header(bits, literals, distances)
    literals, distances = codes(literals), codes(distances)
    singles = [symbol for symbol in literals if symbol < 256]
    lengths = [symbol for symbol in literals if 256 < symbol < 286]
    backs = [symbol for symbol in distances if symbol < 30]
    matches = random.choice([0, 0.1, 0.5, 0.95]) if lengths and backs else 0
    for _ in range(random.choice([0, 1, 3, 50, 600, 4000])):
        if random.random() >= matches:
            symbol = random.choice(singles)
            bits.code(literals[symbol])
            out.append(symbol)
            continue
        length, back = random.choice(lengths) - 257, random.choice(backs)
        more, further = random.randrange(1 << LENGTH_EXTRAS[length]), random.randrange(1 << DISTANCE_EXTRAS[back])
        distance = DISTANCES[back] + further
        far = distance > len(out)
        if far and not (bad and random.random() < 0.02):
            continue
        bits.code(literals[length + 257])
        bits.number(more, LENGTH_EXTRAS[length])
        bits.code(distances[back])
        bits.number(further, DISTANCE_EXTRAS[back])
        if far:
            return True
        for _ in range(LENGTHS[length] + more):
            out.append(out[-distance])
    if bad and kind == 1:
        # The symbols that the fixed codes have and the format doesn't
        if random.random() < 0.5:
            bits.code(literals[random.choice([286, 287])])
        else:
            bits.code(literals[257])
            bits.code(distances[random.choice([30, 31])])
        return True
    bits.code(literals[256])
    return False


def crafted():
    """A stream, what it decodes to, and whether it is valid. After something invalid come random bytes."""
    bits, out, bad = Bits(), bytearray(), random.random() < 0.3
    blocks = random.choice([1, 1, 2, 5])
    for n in range(blocks):
        if block(bits, out, n == blocks - 1, bad):
            return bits.bytes() + random.randbytes(random.choice([0, 4, 20])), bytes(out), False
    return bits.bytes(), bytes(out), True
