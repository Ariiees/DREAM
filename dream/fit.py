"""§4.3. Finite-precision candidates carry their arithmetic into the decoder."""
extensions = {}


def candidates(layout, samples, contexts, layouts, pairs, sid, audit):
    from dream.select import builtin_families
    yield from builtin_families(layout, samples, contexts, layouts, pairs, sid, audit)
    for name, propose in extensions.items():
        yield name, lambda propose=propose: propose(layout, samples, contexts)
