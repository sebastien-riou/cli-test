# cli-test
[![Documentation Status](https://readthedocs.org/projects/cli-test/badge/?version=latest)](https://cli-test.readthedocs.io/?badge=latest)

Test CLI programs as you document them (doctest for CLI)

The full documentation is hosted on [Read the Docs](https://cli-test.readthedocs.io/):
it covers the concept, the exact specification of the markers, the Sphinx
integration, and the Markdown and AsciiDoc transcript formats, with live
examples checked on every build.

## Quick start

A minimal demo file is available at [examples/demo.txt](examples/demo.txt).
Examples embedded in documentation are shown in the Markdown variant
([examples/demo.md](examples/demo.md), with markers both visible in fenced
blocks and hidden in HTML comments) and in the AsciiDoc variant
([examples/demo.adoc](examples/demo.adoc), with markers hidden in `//`
line comments).

Run it directly with:

```bash
pipenv run python -m cli_test examples/demo.txt
```

This parses the file, executes the command, compares the output against the expected result, and prints a pass/fail summary.

## Markdown and AsciiDoc transcripts

In `.md` and `.adoc`/`.asciidoc` files, a comment line anchors the next code
or listing block as a checked transcript: lines starting with `$ ` are
commands, and the lines after each command are its expected output. No
`cli-test-` markers are needed, and the block renders as a normal console
transcript:

````markdown
<!-- cli-test -->
```console
$ mytool --version
mytool 1.2.3
```
````

````asciidoc
// cli-test
[source,console]
----
$ mytool --version
mytool 1.2.3
----
````

Options are attached to the anchor comment as `key=value` pairs; `ret` sets
the expected return code (default 0), any other key is a `cli-test-cfg`
override (`timeout=10s`, `seq=1`, ...):

````markdown
<!-- cli-test ret=2 timeout=10s -->
````

Comparison ignores trailing newlines, since blocks cannot express them;
blank lines inside the expected output are preserved. Provide a custom
`cmp=...` option for full control. See
[examples/demo.md](examples/demo.md) and [examples/demo.adoc](examples/demo.adoc).

Expected output that itself starts with `$ ` would be mistaken for a new
command. The anchor options `out=N` and `err=N` handle this: from the line
N lines below the anchor (counting every line between the anchor and the
block) to the end of the block, every line is expected stdout (resp.
stderr) of the last command, including lines starting with `$ `:

````markdown
<!-- cli-test out=3 -->
```console
$ mytool gen
$ this line is output, not a command
```
````

## Sphinx integration

The `cli-test` Sphinx extension (`cli_test.sphinxext`) lets you document a
command once: a directive renders a clean console block in the documentation
(no `cli-test-` markers are visible) and registers the example so it is
executed when the docs are built.

Enable it in `docs/conf.py`:

````python
extensions = ["cli_test.sphinxext"]
````

Then write examples like this:

````rst
.. cli-test:: python -c "print(2 + 2)"

   4
````

Options:

- `stderr`: expected output on `stderr` (tested and rendered below the output, under a `[stderr]` line)
- `ret`: expected return code (default 0); when given, rendered as an `[exit code: N (0xN)]` annotation in decimal and hexadecimal
- `cfg`: per-example overrides, one `key=value` per line, continuation lines indented
- `tags`: one or more tags; the example runs only when none of its tags is disabled (see `--disable-tag`)
- `hide-output`: render only the command line

The examples are checked on every build, including a plain `make html`:
failures are reported as build errors and the build exits non-zero.
Set `cli_test_check_on_build = False` in `conf.py` to check them only with
the dedicated `cli-test` builder:

````
sphinx-build -b cli-test docs docs/_build/clitest
````

(Note: this differs from `sphinx.ext.doctest`, whose doctests only run with
`-b doctest`.) Examples run with the Sphinx project directory as working
directory (a relative `run-dir` in `cfg` is resolved against it). Comparison
is byte-for-byte like the CLI, except that trailing newlines are ignored on
both sides, since directive content cannot express them.

See [docs/index.rst](docs/index.rst) for a working example page which is
itself tested by the suite.

## Installation

Install the `cli-test` command globally with [pipx](https://pipx.pypa.io/):

````
pipx install git+https://github.com/sebastien-riou/cli-test.git
````

Or from a local checkout of this repository:

````
pipx install .
````

This installs an isolated virtual environment and exposes the `cli-test`
command on your `PATH`. Python 3.9+ is required; no other dependencies.
The `cli_test` module can also be used as a library or run with
`python -m cli_test`.

## Versioning

The package version is derived from git tags (via
[hatch-vcs](https://github.com/ofek/hatch-vcs)). To release a version, commit
your changes, tag the commit, and push the tag:

````
git tag v0.1.0
git push origin v0.1.0
````

Pushing a `v*` tag triggers the GitHub Actions workflow
[.github/workflows/workflow.yml](.github/workflows/workflow.yml), which runs
the test suite, builds the sdist and wheel, and publishes them to PyPI
(project `doc-cli-test`) via Trusted Publishing — no API token is stored in
the repository.

Builds from a tagged, clean checkout use the tag as the version; builds from
untagged commits get a `dev` version instead.

## How to launch tests
````
PYTHONPATH=. pipenv run pytest
````
