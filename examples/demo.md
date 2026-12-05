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
