cli-test
========

Test CLI programs as you document them (doctest for CLI).

Project home on `GitHub <https://github.com/sebastien-riou/cli-test>`_;
releases on `PyPI <https://pypi.org/project/doc-cli-test/>`_.

cli-test checks examples embedded within text files. The documentation is
split across the following pages:

- :doc:`installation`: how to install the ``cli-test`` command.
- :doc:`sphinx`: document a command once with the ``cli-test`` directive;
  the example renders as a clean console block and is executed on every
  documentation build.
- :doc:`markdown`: checked console transcripts in Markdown files.
- :doc:`asciidoc`: checked console transcripts in AsciiDoc files.
- :doc:`specification`: the exact behavior of the markers, the config
  syntax, and the reporting.

The dedicated builder can also be run on its own::

    sphinx-build -b cli-test docs docs/_build/clitest

.. toctree::
   :maxdepth: 1

   installation
   sphinx
   markdown
   asciidoc
   specification

Concept
-------

cli-test is a CLI tool which checks examples embedded within text files
(source files, documentation files...). It is loosely inspired by
`doctest <https://docs.python.org/3/library/doctest.html>`_ and the
`Sphinx doctest extension <https://github.com/sphinx-doc/sphinx/blob/master/sphinx/ext/doctest.py>`_.

It looks for the following markers:

- ``cli-test-cmd``: that marker should be followed by a new line and the
  command line to run.
- ``cli-test-cfg``: that marker should be followed by a new line and some
  options ovverrides. It is optional.
- ``cli-test-out``:

  - that marker should be followed by a new line and the expected output on
    ``stdout``.
  - alternatively that marker can be followed by the name of a file
    containing the expected content.

- ``cli-test-err``: It is optional.

  - that marker should be followed by a new line and the expected output on
    ``stderr``.
  - alternatively that marker can be followed by the name of a file
    containing the expected content.

- ``cli-test-ret``: It is optional.

  - that marker should be followed by a new line and the expected return
    code (an integer).
  - when it is not provided, the return code must be 0, otherwise the
    example fails.

- ``cli-test-end``: that marker marks the end of the previous section.

By default, the following applies:

- Each example is independant and runs in a temporary directory.
- Examples may run concurrently.
- The environment variables are the same as for ``cli-test``.
- The program runs with the same user that invoked ``cli-test``.
- The program runs within the same python environment (but any program can
  be run).
- The program is killed after 30s of execution. Such timeout is considered
  as a fatal error and is reported as such.

``cli-test`` is a python module, it can be used as a library or as a CLI
program. In both cases, the following optional arguments allows to change
the default behavior:

- ``run-dir``: path to a directory.
- ``path``: list of path to search the program.
- ``env``: list of environment variables.
- ``timeout``: custom value for timeout (human friendly notation, '10m'
  means 10 minutes for example). A timeout of 0 disables it.
- ``setup``: execute a script before running each example.
- ``global-setup``: execute a script before running the first example.
- ``cleanup``: execute a script after running each example.
- ``global-cleanup``: execute a script after running the last example.
- ``cmp``: specifiy a python script which implement a custom comparison
  function (for example if you want to ignor timestamps in the output).
  that function should be called ``compare`` and take just two positional
  arguments ``expected`` and ``actual``. ``expected`` comes from the
  ``cli-test-out`` or ``cli-test-err`` section and ``actual`` comes from the
  execution of the program under test, from ``stdout`` or ``stderre``
  respectively.
- ``seq``: should be 0 or 1. default is 0. run each example sequentially.
- ``reuse``: should be 0 or 1. default is 0. run each example within the
  same common environment.
- ``prefix``: change prefix for markers. default is 'cli-test-'. It should
  be something like 'my-prefix-' to have the marker 'my-prefix-cmd'.
- ``hexdump``: should be 0 or 1. default is 0. output in ``cli-test-out``
  is represented as an hexdump rather than the actual value.

Each example can override the settings by using the ``cli-test-cfg``
marker. Each override must be on a separate line and follow the exact form
``key=value``. For example::

    cli-test-cfg
        timeout=10s
        seq=1
        reuse=0

