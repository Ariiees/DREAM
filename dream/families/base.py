"""§4.1. A family enumerates finite programs and encodes and decodes a byte span."""
from typing import Protocol


class RendererFamily(Protocol):
    def encode(self, program, body, context): ...
    def decode(self, program, state, correction, size, context): ...


def register(name, family, propose):
    """Register a renderer and its proposal function for the current process."""
    from dream import program
    from dream.fit import extensions
    if name in program.MODULES:
        raise ValueError(f"Family already registered: {name}")
    program.MODULES[name] = family
    extensions[name] = propose
