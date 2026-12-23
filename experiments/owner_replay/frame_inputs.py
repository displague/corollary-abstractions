"""Information available to one deterministic frame reader. See FACT_LOSS.md."""
from collections import Counter, defaultdict

from experiments.owner_choice import learn


def signatures(tokens, vocab):
    if not tokens or len(tokens) >= learn.WIDTH:
        raise ValueError("Line outside reader width")
    return dict(words=learn.encode(tokens, vocab, "words"),
                shape=learn.encode(tokens, vocab, "shape"),
                surface=tuple(None if t.isdecimal() else t.lower() for t in tokens))


def collisions(lines, vocab, *, paired=False):
    """Keep each occurrence. The decoder cannot choose two different labels for one input."""
    groups = defaultdict(lambda: defaultdict(Counter))
    conflicts = Counter()
    identical = Counter()
    previous = {}
    if not lines or (paired and len(lines) % 2):
        raise ValueError("Missing observations")
    for i, (tokens, frame) in enumerate(lines):
        keys = signatures(tokens, vocab)
        for name, key in keys.items():
            groups[name][key][frame] += 1
            if paired and i % 2 and key == previous[name]:
                identical[name] += 1
                conflicts[name] += frame != lines[i-1][1]
        previous = keys

    result = {}
    for name, counts in groups.items():
        summary = dict(lines=len(lines), distinct=len(counts),
                       repeated=sum(c.total() > 1 for c in counts.values()),
                       conflicts=sum(len(c) > 1 for c in counts.values()),
                       ceiling=sum(max(c.values()) for c in counts.values()))
        if paired:
            summary.update(pairs=len(lines)//2, identical=identical[name], incompatible=conflicts[name])
        result[name] = summary
    return result
