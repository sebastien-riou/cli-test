"""Compare function used by the Sphinx builder.

Directive content cannot express a trailing newline, so trailing newlines
are ignored on both sides when testing documented examples.
"""


def compare(expected: bytes, actual: bytes) -> bool:
    return expected.rstrip(b"\n") == actual.rstrip(b"\n")
