Markdown transcripts
====================

In ``.md`` files, a comment line anchors the next code block as a checked
transcript: lines starting with a dollar sign (``$``) are commands, and the lines after
each command are its expected output. No ``cli-test-`` markers are needed,
and the block renders as a normal console transcript:

.. code-block:: markdown

    <!-- cli-test -->
    ```console
    $ mytool --version
    mytool 1.2.3
    ```

Options are attached to the anchor comment as ``key=value`` pairs; ``ret``
sets the expected return code (default 0), any other key is a
``cli-test-cfg`` override (``timeout=10s``, ``seq=1``, ...):

.. code-block:: markdown

    <!-- cli-test ret=2 timeout=10s -->

Comparison ignores trailing newlines, since blocks cannot express them;
blank lines inside the expected output are preserved. Provide a custom
``cmp=...`` option for full control.

Expected output that itself starts with a dollar sign (``$``) would be mistaken for a new
command. The anchor options ``out=N`` and ``err=N`` handle this: from the
line N lines below the anchor (counting every line between the anchor and
the block) to the end of the block, every line is expected stdout
(resp. stderr) of the last command, including lines starting with a dollar sign:

.. code-block:: markdown

    <!-- cli-test out=3 -->
    ```console
    $ mytool gen
    $ this line is output, not a command
    ```

A complete example file is available at ``examples/demo.md``:

.. literalinclude:: ../examples/demo.md
   :language: markdown

It is checked live below: the directive runs ``cli-test`` on the file, and
the six examples inside it must pass for the build to succeed.

.. cli-test:: python -m cli_test examples/demo.md
   :cfg: run-dir=..
         env=PYTHONPATH=.
         seq=1

   1 files, 6 examples, 6 passed, 0 timeout, 0 failed, 0 skipped
