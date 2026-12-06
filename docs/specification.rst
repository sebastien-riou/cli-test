Specification
=============

The following rules make the tool behavior precise and implementation-ready.

Marker syntax
-------------

A source file is scanned for examples defined by markers:

- ``cli-test-cmd``: starts a command block. The block continues until the
  next marker or end of file.
- ``cli-test-cfg``: optional; configures the current example. It contains
  one override per line.
- ``cli-test-out``: expected output on ``stdout``.
- ``cli-test-err``: optional; expected output on ``stderr``.
- ``cli-test-ret``: optional; expected return code (an integer). When
  absent, the return code must be 0.
- ``cli-test-end``: closes the current example.

The scanner is line-based. A marker is recognized only when its exact text
is found in the current section with the configured prefix, and it is
case-sensitive.

Config syntax
-------------

``cli-test-cfg`` supports one setting per line using the format
``name=value``. Unknown keys are invalid and should stop parsing with an
error. Duplicate keys in the same block are invalid.

Supported keys include:

- ``timeout``: duration string such as ``10s``, ``2m``, ``500ms``;
  ``0`` disables the timeout
- ``run-dir``: path to the working directory for the example
- ``path``: list of directories to search for executables
- ``env``: list of ``NAME=value`` pairs
- ``setup``: script or command executed before the example
- ``cleanup``: script or command executed after the example
- ``seq``: ``0`` or ``1``
- ``reuse``: ``0`` or ``1``
- ``hexdump``: ``0`` or ``1``
- ``cmp``: Python script path containing a ``compare(expected, actual)``
  function
- ``tags``: comma or space separated tag names attached to the example

Per-example values override the global defaults for that specific example
only.

Tags
~~~~

Each example can carry zero or more tags, declared with the ``tags``
config key (or the ``tags`` anchor option in Markdown and AsciiDoc
transcripts, or the ``tags`` directive option in Sphinx). By default all
tags are enabled and every example runs. Passing ``--disable-tag NAME``
(repeatable, commas accepted) on the command line disables a tag; an
example is executed only when none of its tags is disabled.

The special tag ``all`` matches every tagged example: ``--disable-tag
all`` skips all examples that carry at least one tag. An example without
any tag is always executed.

Skipped examples are invisible except in the summary count: they are not
executed, produce no per-example output, and never affect the exit code.
The global setup and cleanup hooks of a file always run, even when every
example in it is skipped. This is meant for examples that require
specific hardware or environments which may not be available everywhere
(for example in CI).

Command execution
-----------------

The command in a ``cli-test-cmd`` block is parsed into an argument list and
executed with ``shell=False``. The command string is tokenized using the
platform's standard shell-splitting rules:

- on POSIX systems, use ``shlex.split(command, posix=True)``
- on Windows, use the equivalent Windows-aware splitting rules

The resulting argument vector is passed to ``subprocess.run`` without
invoking a shell, so shell features such as pipes, redirections, ``&&``,
and ``||`` are not interpreted by ``cli-test`` itself.

The program is run in the example's working directory, inherits the
environment unless overridden, and is killed after the configured timeout
expires. A timeout of ``0`` disables the kill, which is useful for
debugging.

The return code is checked after execution: it must be 0 unless a
``cli-test-ret`` marker says otherwise.

A timeout is treated as a fatal error and counted separately from normal
mismatches.

Global setup and cleanup
------------------------

The global hooks are executed once per file, not once per example:

- ``global-setup``: runs before the first example in the file
- ``global-cleanup``: runs after the last example in the file

The per-example hooks keep their usual meaning:

- ``setup``: runs before each example
- ``cleanup``: runs after each example

Output blocks
-------------

``cli-test-out`` and ``cli-test-err`` accept either:

- inline text, or
- a path to a file containing the expected output.

When inline text is used, indentation rules apply, see ``indentation.md``
in the repository root.

When a file path is used, it is resolved relative to the source file
containing the example. The file content is read as bytes and used as the
expected output.

When ``hexdump=1``, the expected output is interpreted as a hex dump
rather than literal text. The hex dump is converted to the equivalent
bytes before comparison.

Comparison semantics
--------------------

By default, comparison is byte-for-byte and exact.

If a custom comparison function is supplied via ``cmp``, it must be named
``compare`` and accept exactly two positional arguments: ``expected`` and
``actual``. Both values are bytes. The function must return a boolean
value indicating whether the outputs match.

Failure reporting
-----------------

After executing all examples of a file, ``cli-test`` reports:

- the absolute path of the file
- how many examples were found
- how many passed
- how many timed out
- how many failed
- for each failure, a detailed diagnostic including:

  - the example index and file location (line number and column of the
    first mismatch byte position)
  - whether the mismatch was on ``stdout`` or ``stderr``, a return code
    mismatch, or a timeout
  - the first mismatching byte position and both expected/actual byte
    values
  - the full actual output

The first differing byte is reported. If one output is shorter than the
other, the mismatch is reported at the first missing byte.

Temporary directories and reuse
-------------------------------

By default, each example runs in a separate temporary directory. The
example is independent from others. If ``reuse=1``, all examples in the
same file share the same working directory and environment state.

If ``seq=1``, examples run sequentially. If ``seq=0``, they may run
concurrently.
