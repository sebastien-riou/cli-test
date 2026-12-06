Installation
============

Install the ``cli-test`` command globally with `pipx <https://pipx.pypa.io/>`_:

.. code-block:: text

    pipx install git+https://github.com/sebastien-riou/cli-test.git

Or from a local checkout of this repository:

.. code-block:: text

    pipx install .

Or from PyPI (project ``doc-cli-test``):

.. code-block:: text

    pipx install doc-cli-test

This installs an isolated virtual environment and exposes the ``cli-test``
command on your ``PATH``. Python 3.9+ is required; no other dependencies.
The ``cli_test`` module can also be used as a library or run with
``python -m cli_test``.
