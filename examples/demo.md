# cli-test markdown example

This file shows how cli-test examples look inside a Markdown document.

## A visible example

The markers live inside a fenced block, so readers see them exactly as
cli-test runs them:

```text
cli-test-cmd
python -c "import sys; sys.stdout.write('hello from markdown')"
cli-test-out
hello from markdown
cli-test-end
```

## An invisible example

Inside an HTML comment the markers are not rendered, but cli-test still
finds and runs them:

<!--
cli-test-cmd
python -c "import sys; sys.stdout.write('this example is hidden in an HTML comment')"
cli-test-cfg
    seq=1
cli-test-out
this example is hidden in an HTML comment
cli-test-end
-->

## Transcript blocks

A comment line `<!-- cli-test -->` anchors the next code block: lines
starting with `$ ` are commands, the lines after each command are the
expected output. No markers are needed, and the block renders as a normal
console transcript:

<!-- cli-test -->
```console
$ python -c "import sys; sys.stdout.write('hello from a transcript block')"
hello from a transcript block
```

Options go in the anchor comment as `key=value` pairs; `ret` sets the
expected return code, any other key is a `cli-test-cfg`-style override:

<!-- cli-test ret=2 -->
```console
$ python -c "import sys; sys.exit(2)"
```

Expected output that itself starts with `$ ` is handled with the `out`
anchor option: `out=N` means the expected stdout starts N lines below the
anchor (the fence line counts) and runs to the end of the block, so it is
not mistaken for a new command:

<!-- cli-test out=3 -->
```console
$ python -c "import sys; sys.stdout.write('$ generated-line\nplain')"
$ generated-line
plain
```

## Return code

`cli-test-ret` accepts a non-zero exit. Without it, the return code must
be 0:

```text
cli-test-cmd
python -c "import sys; sys.exit(2)"
cli-test-ret
2
cli-test-end
```
