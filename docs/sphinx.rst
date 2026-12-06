Sphinx integration
==================

The ``cli-test`` Sphinx extension (``cli_test.sphinxext``) lets you document
a command once: a directive renders a clean console block in the
documentation (no ``cli-test-`` markers are visible) and registers the
example so it is executed when the docs are built.

Installation
------------

The directive and the builder ship inside the ``cli-test`` package, so the
package must be installed in the same Python environment as Sphinx. The
easiest way is to install both together from PyPI (project
``doc-cli-test``):

.. code-block:: text

    pip install doc-cli-test sphinx

If you build the documentation from a checkout of this repository without
installing the package, put the repository root on ``sys.path`` in
``conf.py`` instead (this is what this project's own ``docs/conf.py``
does):

.. code-block:: python

    import os
    import sys

    sys.path.insert(0, os.path.abspath(".."))

Read the Docs users do not need either step: the repository's
``.readthedocs.yaml`` already installs the package together with Sphinx
before the build.

Enable it in ``conf.py``::

    extensions = ["cli_test.sphinxext"]

Options:

- ``stderr``: expected output on ``stderr`` (tested and rendered below the
  output, under a ``[stderr]`` line)
- ``ret``: expected return code (default 0); when given, rendered as an
  ``[exit code: N (0xN)]`` annotation in decimal and hexadecimal
- ``cfg``: per-example overrides, one ``key=value`` per line, continuation
  lines indented
- ``tags``: one or more tags (comma or space separated). The example is
  executed only when none of its tags is disabled; see :doc:`specification`.
  Tags can also be set per example with ``cfg`` (``tags=...``). Disable
  tags for a whole docs build by listing them in the ``conf.py`` value
  ``cli_test_disabled_tags`` (a list of strings)
- ``hide-output``: render only the command line

The examples are checked on every build, including a plain ``make html``:
failures are reported as build errors and the build exits non-zero.
Set ``cli_test_check_on_build = False`` in ``conf.py`` to check them only
with the dedicated ``cli-test`` builder::

    sphinx-build -b cli-test docs docs/_build/clitest

(Note: this differs from ``sphinx.ext.doctest``, whose doctests only run
with ``-b doctest``.) Examples run with the Sphinx project directory as
working directory (a relative ``run-dir`` in ``cfg`` is resolved against
it). Comparison is byte-for-byte like the CLI, except that trailing
newlines are ignored on both sides, since directive content cannot express
them.

See :doc:`index` for the concept and :doc:`specification` for the exact
behavior of the markers.

Each example below shows its reStructuredText source first, then the
rendered result. Every rendered example is live: it is executed on the
docs build.

Basic example
-------------

.. code-block:: rst

   .. cli-test:: python -c "print(2 + 2)"

      4

.. cli-test:: python -c "print(2 + 2)"

   4

Expected stderr
---------------

The ``stderr`` option is tested and rendered below the expected output,
prefixed by a ``[stderr]`` line.

.. code-block:: rst

   .. cli-test:: python -c "import sys; sys.stdout.write('out'); sys.stderr.write('err')"
      :stderr: err

      out

.. cli-test:: python -c "import sys; sys.stdout.write('out'); sys.stderr.write('err')"
   :stderr: err

   out

Return code
-----------

With the ``ret`` option the expected return code is checked and rendered as
an exit code annotation, in decimal and hexadecimal.

.. code-block:: rst

   .. cli-test:: python -c "import sys; sys.exit(2)"
      :ret: 2

.. cli-test:: python -c "import sys; sys.exit(2)"
   :ret: 2

Per-example settings
--------------------

The ``cfg`` option overrides settings for one example, one ``key=value`` per
line.

.. code-block:: rst

   .. cli-test:: python -c "print('done')"
      :cfg: timeout=10s

      done

.. cli-test:: python -c "print('done')"
   :cfg: timeout=10s

   done

Hiding the output
-----------------

With the ``hide-output`` flag only the command is rendered; the command still
runs and passes as long as it exits before the timeout.

.. code-block:: rst

   .. cli-test:: python --version
      :hide-output:

.. cli-test:: python --version
   :hide-output:

Dogfooding
----------

The documentation is itself tested with cli-test: the command below runs
``cli-test`` on the project's own demo file, which contains a deliberately
failing example, so the output includes a failure diagnostic and the exit
code is 1. The ``ret`` option checks a specific return code; without it,
the return code must be 0.

.. code-block:: rst

   .. cli-test:: python -m cli_test examples/demo.txt
      :ret: 1
      :cfg: run-dir=..
            env=PYTHONPATH=.
            seq=1

      FAIL: examples/demo.txt example 3 stdout
        mismatch at line 16, column 6
        expected: b'this fails'
        actual:   b'this is expected to fail'
      1 files, 3 examples, 2 passed, 0 timeout, 1 failed, 0 skipped

.. cli-test:: python -m cli_test examples/demo.txt
   :ret: 1
   :cfg: run-dir=..
         env=PYTHONPATH=.
         seq=1

   FAIL: examples/demo.txt example 3 stdout
     mismatch at line 16, column 6
     expected: b'this fails'
     actual:   b'this is expected to fail'
   1 files, 3 examples, 2 passed, 0 timeout, 1 failed, 0 skipped
