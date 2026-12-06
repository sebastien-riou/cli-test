cli-test
========

Test CLI programs as you document them (doctest for CLI).

Every example on this page is written once, with the ``cli-test`` directive.
The directive renders the console block you see below — no ``cli-test-``
markers appear in the documentation — and registers the command so it is
executed on every documentation build, including a plain ``make html``.
The dedicated builder can also be run on its own::

    sphinx-build -b cli-test docs docs/_build/clitest

Comparison is byte-for-byte, except that trailing newlines are ignored on
both sides, since directive content cannot express them.

Basic example
-------------

.. cli-test:: python -c "print(2 + 2)"

   4

Expected stderr
---------------

The ``stderr`` option is tested and rendered below the expected output,
prefixed by a ``[stderr]`` line.

.. cli-test:: python -c "import sys; sys.stdout.write('out'); sys.stderr.write('err')"
   :stderr: err

   out

Return code
-----------

With the ``ret`` option the expected return code is checked and rendered as
an exit code annotation, in decimal and hexadecimal.

.. cli-test:: python -c "import sys; sys.exit(2)"
   :ret: 2

Dogfooding
----------

The ``cfg`` option overrides settings for one example, one ``key=value`` per
line.

.. cli-test:: python -c "print('done')"
   :cfg: timeout=10s

   done

Hiding the output
-----------------

With the ``hide-output`` flag only the command is rendered; the command still
runs and passes as long as it exits before the timeout.

.. cli-test:: python --version
   :hide-output:

Dogfooding
----------

The documentation is itself tested with cli-test: the command below runs
``cli-test`` on the project's own demo file, which contains a deliberately
failing example, so the output includes a failure diagnostic and the exit
code is 1. The ``ret`` option checks a specific return code; without it,
the return code must be 0.

.. cli-test:: python -m cli_test examples/demo.txt
   :ret: 1
   :cfg: run-dir=..
         env=PYTHONPATH=.
         seq=1

   FAIL: examples/demo.txt example 3 stdout
     mismatch at line 16, column 6
     expected: b'this fails'
     actual:   b'this is expected to fail'
   1 files, 3 examples, 2 passed, 0 timeout, 1 failed
