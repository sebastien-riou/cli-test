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
    Expected output on ``stderr``. Tested and rendered below the expected
    output, prefixed by a ``[stderr]`` line.
``ret``
    Expected return code. Defaults to 0 when not given. When given, it is
    rendered as an ``[exit code: N (0xN)]`` annotation in decimal and
    hexadecimal.
``cfg``
    Per-example cli-test settings, one ``key=value`` per line. Lines are
    continued by indenting them under the option::

        .. cli-test:: some-command
           :cfg: timeout=10s
                 seq=1

           expected output
``tags``
    One or more tags (comma or space separated). The example is executed
    only when none of its tags is disabled via the
    ``cli_test_disabled_tags`` conf.py value. The special tag ``all``
    matches every tagged example.
``hide-output``
    Flag. Render only the command line, not the expected output or the
    annotations.

Run the examples during the documentation build::

    sphinx-build -b cli-test docs docs/_build/clitest

By default the examples are also checked on every build, including plain
``sphinx-build -M html``: failures are reported as build errors and the build
exits non-zero. Set ``cli_test_check_on_build = False`` in ``conf.py`` to
check them only with the dedicated ``cli-test`` builder. With
``sphinx-build -W -b cli-test`` a mismatch fails the build as a warning.
Examples run with the Sphinx project directory as working directory; a
relative ``run-dir`` in ``cfg`` is resolved against the Sphinx project
directory.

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
from .config import _coerce_tag_list, default_config, merge_config, tags_disabled
from .parser import Example, _parse_cfg_block

logger = logging.getLogger(__name__)


def _env_data(env: Any) -> Dict[str, List[Dict[str, Any]]]:
    if not hasattr(env, "cli_test_examples"):
        env.cli_test_examples = {}
    return env.cli_test_examples


def _execute(env: Any, record: Dict[str, Any], index: int) -> Dict[str, Any]:
    example = Example(
        cmd=record["cmd"],
        stdout=record["stdout"],
        stderr=record["stderr"],
        code=record.get("code", ""),
        config=record["config"],
        path=Path(record["source"]),
        index=index,
    )
    cfg = default_config()
    if cfg.run_dir is None:
        cfg.run_dir = env.srcdir
    if "cmp" not in example.config:
        cfg.cmp = str(Path(__file__).with_name("_sphinx_compare.py"))
    cfg = merge_config(cfg, example.config)
    if cfg.run_dir and not os.path.isabs(cfg.run_dir):
        cfg.run_dir = str(Path(env.srcdir) / cfg.run_dir)
    try:
        return run_example(example, cfg)
    except FileNotFoundError as err:
        # a missing command (or setup command) is an example failure,
        # not a build crash
        return {
            "ok": False,
            "stdout": b"",
            "stderr": b"",
            "failed": ("command-not-found", b"", b"", {"line": 1, "column": 1}),
            "error": str(err),
            "example": example,
        }


def _example_skipped(record: Dict[str, Any], disabled: set) -> bool:
    if not disabled:
        return False
    return tags_disabled(_coerce_tag_list(record["config"].get("tags", "")), disabled)


def _report_failure(
    docname: str, record: Dict[str, Any], index: int, result: Dict[str, Any]
) -> None:
    if "error" in result:
        logger.error(
            "%s:%s: cli-test example %d: command not found: %s",
            docname,
            record["line"],
            index,
            result["error"],
        )
        return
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


class CliTestDirective(SphinxDirective):
    """Document a command once: rendered in the docs, tested by the builder."""

    has_content = True
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = True
    option_spec = {
        "stderr": directives.unchanged_required,
        "cfg": directives.unchanged_required,
        "ret": directives.unchanged_required,
        "tags": directives.unchanged_required,
        "hide-output": directives.flag,
    }

    def run(self) -> List[nodes.Node]:
        cmd = self.arguments[0].strip()
        stdout = "\n".join(self.content)
        stderr = self.options.get("stderr", "")
        code_text = self.options.get("ret", "")
        if code_text:
            try:
                int(code_text)
            except ValueError:
                raise ValueError(f"invalid ret option: {code_text!r} (expected an integer)")
        cfg_lines = self.options.get("cfg", "").splitlines()
        config = _parse_cfg_block(cfg_lines) if cfg_lines else {}
        tag_text = self.options.get("tags", "")
        if tag_text:
            config["tags"] = tag_text
        source, line = self.state_machine.get_source_and_line(self.lineno)

        _env_data(self.env).setdefault(self.env.docname, []).append(
            {
                "cmd": cmd,
                "stdout": stdout,
                "stderr": stderr,
                "code": code_text,
                "config": config,
                "source": source,
                "line": line,
            }
        )

        text = "$ " + cmd
        if "hide-output" not in self.options:
            if stdout:
                text += "\n" + stdout
            if stderr:
                text += "\n[stderr]\n" + stderr
            if code_text:
                code = int(code_text)
                text += "\n[exit code: %d (0x%x)]" % (code, code)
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
        self.skipped = 0

    def get_outdated_docs(self) -> List[str]:
        return list(self.env.all_docs.keys())

    def get_target_uri(self, docname: str, typ: str | None = None) -> str:
        return docname

    def prepare_writing(self, docnames: Any) -> None:
        pass

    def write_doc(self, docname: str, doctree: nodes.document) -> None:
        disabled = set(getattr(self.env.config, "cli_test_disabled_tags", None) or [])
        for index, record in enumerate(_env_data(self.env).get(docname, []), start=1):
            if _example_skipped(record, disabled):
                self.skipped += 1
                continue
            result = _execute(self.env, record, index)
            if result["ok"]:
                self.passed += 1
            else:
                self.failed += 1
                _report_failure(docname, record, index, result)

    def finish(self) -> None:
        logger.info(
            "cli-test: %d example(s), %d passed, %d failed, %d skipped",
            self.passed + self.failed + self.skipped,
            self.passed,
            self.failed,
            self.skipped,
        )
        if self.failed:
            self.app.statuscode = 1


def _purge_doc(app: Sphinx, env: Any, docname: str) -> None:
    _env_data(env).pop(docname, None)


def _check_on_build(app: Sphinx, exception: Exception | None) -> None:
    """Run every registered example unless the dedicated builder did already.

    Makes plain builds such as ``sphinx-build -M html`` check the documented
    examples. Failures are reported as build errors and make the build exit
    non-zero.
    """
    if exception is not None:
        return
    if app.builder.name == "cli-test":
        return
    if not app.config.cli_test_check_on_build:
        return
    disabled = set(getattr(app.config, "cli_test_disabled_tags", None) or [])
    passed = failed = skipped = 0
    for docname, records in _env_data(app.env).items():
        for index, record in enumerate(records, start=1):
            if _example_skipped(record, disabled):
                skipped += 1
                continue
            result = _execute(app.env, record, index)
            if result["ok"]:
                passed += 1
            else:
                failed += 1
                _report_failure(docname, record, index, result)
    logger.info(
        "cli-test: %d example(s), %d passed, %d failed, %d skipped",
        passed + failed + skipped,
        passed,
        failed,
        skipped,
    )
    if failed:
        app.statuscode = 1


def setup(app: Sphinx) -> Dict[str, Any]:
    app.add_directive("cli-test", CliTestDirective, override=True)
    app.add_builder(CliTestBuilder)
    app.add_config_value("cli_test_check_on_build", True, "env", bool)
    app.add_config_value("cli_test_disabled_tags", [], "env", (list, tuple))
    app.connect("env-purge-doc", _purge_doc)
    app.connect("build-finished", _check_on_build)
    return {
        "version": "0.2",
        "parallel_read_safe": False,
        "parallel_write_safe": False,
    }
