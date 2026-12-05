"""Sphinx integration for cli-test.

Provides a ``cli-test`` directive and a ``cli-test`` builder.

The directive is the single source of truth for a documented command: it
renders a clean console block in the output documentation (no cli-test
markers are visible) and registers the example so it can be executed.

Enable it in ``conf.py``::

    extensions = ["cli_test.sphinxext"]

Usage::

    .. cli-test:: python -c "print(2 + 2)"

       4

Directive options:

``stderr``
    Expected output on ``stderr``. Tested but not rendered.
``cfg``
    Per-example cli-test settings, one ``key=value`` per line. Lines are
    continued by indenting them under the option::

        .. cli-test:: some-command
           :cfg: timeout=10s
                 seq=1

           expected output
``hide-output``
    Flag. Render only the command line, not the expected output.

Run the examples during the documentation build::

    sphinx-build -b cli-test docs docs/_build/clitest

Failures are reported as build errors, so ``sphinx-build -W -b cli-test``
fails the build on any mismatch. Examples run with the Sphinx project
directory (``confdir``) as working directory; a relative ``run-dir`` in
``cfg`` is resolved against the Sphinx project directory.

Comparison is byte-for-byte like the cli-test CLI, except that trailing
newlines are ignored on both sides (directive content cannot express a
trailing newline). Provide your own ``cmp=...`` in ``cfg`` for full control.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

from docutils import nodes
from docutils.parsers.rst import directives

from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

from .cli import run_example
from .config import default_config, merge_config
from .parser import Example, _parse_cfg_block

logger = logging.getLogger(__name__)


def _env_data(env: Any) -> Dict[str, List[Dict[str, Any]]]:
    if not hasattr(env, "cli_test_examples"):
        env.cli_test_examples = {}
    return env.cli_test_examples


class CliTestDirective(SphinxDirective):
    """Document a command once: rendered in the docs, tested by the builder."""

    has_content = True
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = True
    option_spec = {
        "stderr": directives.unchanged_required,
        "cfg": directives.unchanged_required,
        "hide-output": directives.flag,
    }

    def run(self) -> List[nodes.Node]:
        cmd = self.arguments[0].strip()
        stdout = "\n".join(self.content)
        stderr = self.options.get("stderr", "")
        cfg_lines = self.options.get("cfg", "").splitlines()
        config = _parse_cfg_block(cfg_lines) if cfg_lines else {}
        source, line = self.state_machine.get_source_and_line(self.lineno)

        _env_data(self.env).setdefault(self.env.docname, []).append(
            {
                "cmd": cmd,
                "stdout": stdout,
                "stderr": stderr,
                "config": config,
                "source": source,
                "line": line,
            }
        )

        text = "$ " + cmd
        if "hide-output" not in self.options and stdout:
            text += "\n" + stdout
        block = nodes.literal_block(text, text)
        block["language"] = "console"
        block["classes"].append("cli-test")
        return [block]


class CliTestBuilder(Builder):
    """Run every cli-test example registered by the directive."""

    name = "cli-test"

    def init(self) -> None:
        self.passed = 0
        self.failed = 0

    def get_outdated_docs(self) -> List[str]:
        return list(self.env.all_docs.keys())

    def get_target_uri(self, docname: str, typ: str | None = None) -> str:
        return docname

    def prepare_writing(self, docnames: Any) -> None:
        pass

    def write_doc(self, docname: str, doctree: nodes.document) -> None:
        for index, record in enumerate(_env_data(self.env).get(docname, []), start=1):
            example = Example(
                cmd=record["cmd"],
                stdout=record["stdout"],
                stderr=record["stderr"],
                config=record["config"],
                path=Path(record["source"]),
                index=index,
            )
            cfg = default_config()
            if cfg.run_dir is None:
                cfg.run_dir = self.env.srcdir
            if "cmp" not in example.config:
                cfg.cmp = str(Path(__file__).with_name("_sphinx_compare.py"))
            cfg = merge_config(cfg, example.config)
            if cfg.run_dir and not os.path.isabs(cfg.run_dir):
                cfg.run_dir = str(Path(self.env.srcdir) / cfg.run_dir)
            result = run_example(example, cfg)
            if result["ok"]:
                self.passed += 1
                continue
            self.failed += 1
            stream, expected, actual, location = result["failed"]
            if stream == "timeout":
                logger.error(
                    "%s:%s: cli-test example %d timed out",
                    docname,
                    record["line"],
                    index,
                )
            else:
                logger.error(
                    "%s:%s: cli-test example %d mismatch on %s at line %d, column %d; "
                    "expected %r, got %r",
                    docname,
                    record["line"],
                    index,
                    stream,
                    location["line"],
                    location["column"],
                    expected,
                    actual,
                )

    def finish(self) -> None:
        logger.info(
            "cli-test: %d example(s), %d passed, %d failed",
            self.passed + self.failed,
            self.passed,
            self.failed,
        )


def _purge_doc(app: Sphinx, env: Any, docname: str) -> None:
    _env_data(env).pop(docname, None)


def setup(app: Sphinx) -> Dict[str, Any]:
    app.add_directive("cli-test", CliTestDirective, override=True)
    app.add_builder(CliTestBuilder)
    app.connect("env-purge-doc", _purge_doc)
    return {
        "version": "0.1",
        "parallel_read_safe": False,
        "parallel_write_safe": False,
    }
