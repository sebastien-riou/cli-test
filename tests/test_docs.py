import io
from pathlib import Path

from sphinx.application import Sphinx

REPO = Path(__file__).resolve().parent.parent
DOCS = REPO / "docs"


def _build(buildername: str, srcdir: Path, outdir: Path):
    warnings = io.StringIO()
    app = Sphinx(
        srcdir=str(srcdir),
        confdir=str(srcdir),
        outdir=str(outdir / "out"),
        doctreedir=str(outdir / "doctrees"),
        buildername=buildername,
        warning=warnings,
    )
    app.build()
    return app, warnings


def test_docs_examples_pass(tmp_path):
    app, warnings = _build("cli-test", DOCS, tmp_path)

    assert app.builder.failed == 0, warnings.getvalue()
    assert app.builder.passed > 0, warnings.getvalue()


def test_docs_examples_html_build(tmp_path):
    app, warnings = _build("html", DOCS, tmp_path)

    assert "ERROR" not in warnings.getvalue()
    assert app.statuscode == 0
    assert (tmp_path / "out" / "index.html").is_file()


def test_html_build_fails_on_mismatch(tmp_path):
    app, warnings = _build("html", _mismatch_project(tmp_path), tmp_path)

    assert app.statuscode == 1
    assert "cli-test example 1 mismatch on stdout" in warnings.getvalue()


def test_missing_command_is_a_normal_failure(tmp_path):
    srcdir = _mismatch_project(tmp_path)
    (srcdir / "index.rst").write_text(
        "demo\n"
        "====\n"
        "\n"
        ".. cli-test:: this-command-does-not-exist\n"
        "\n"
        "   nothing\n",
        encoding="utf-8",
    )

    app, warnings = _build("html", srcdir, tmp_path)

    assert app.statuscode == 1
    assert "command not found" in warnings.getvalue()

    app, warnings = _build("cli-test", srcdir, tmp_path)

    assert app.builder.failed == 1
    assert "command not found" in warnings.getvalue()


def test_tags_skip_examples_and_rendering_remains(tmp_path):
    srcdir = _skeleton_project(tmp_path)
    (srcdir / "conf.py").write_text(
        "import sys\n"
        "sys.path.insert(0, %r)\n"
        "extensions = ['cli_test.sphinxext']\n"
        "project = 'demo'\n"
        "cli_test_disabled_tags = ['hardware']\n" % str(REPO),
        encoding="utf-8",
    )
    (srcdir / "index.rst").write_text(
        "demo\n"
        "====\n"
        "\n"
        '.. cli-test:: python -c "print(1)"\n'
        "   :tags: hardware\n"
        "\n"
        "   1\n",
        encoding="utf-8",
    )

    app, warnings = _build("html", srcdir, tmp_path)

    assert app.statuscode == 0, warnings.getvalue()
    assert app.env.config.cli_test_disabled_tags == ["hardware"]
    html = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    assert "print(1)" in html


def test_stderr_and_ret_are_rendered(tmp_path):
    srcdir = _skeleton_project(tmp_path)
    (srcdir / "index.rst").write_text(
        "demo\n"
        "====\n"
        "\n"
        '.. cli-test:: python -c "import sys; sys.stdout.write(\'out\'); '
        'sys.stderr.write(\'err\'); sys.exit(2)"\n'
        "   :stderr: err\n"
        "   :ret: 2\n"
        "\n"
        "   out\n",
        encoding="utf-8",
    )

    _build("html", srcdir, tmp_path)

    html = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    assert "[stderr]" in html
    assert "[exit code: 2 (0x2)]" in html


def _skeleton_project(tmp_path: Path) -> Path:
    srcdir = tmp_path / "project"
    srcdir.mkdir()
    (srcdir / "conf.py").write_text(
        "import sys\n"
        "sys.path.insert(0, %r)\n"
        "extensions = ['cli_test.sphinxext']\n"
        "project = 'demo'\n" % str(REPO),
        encoding="utf-8",
    )
    return srcdir


def _mismatch_project(tmp_path: Path) -> Path:
    srcdir = _skeleton_project(tmp_path)
    (srcdir / "conf.py").write_text(
        "import sys\n"
        "sys.path.insert(0, %r)\n"
        "extensions = ['cli_test.sphinxext']\n"
        "project = 'mismatch-demo'\n" % str(REPO),
        encoding="utf-8",
    )
    (srcdir / "index.rst").write_text(
        "demo\n"
        "====\n"
        "\n"
        '.. cli-test:: python -c "print(\'hello\')"\n'
        "\n"
        "   wrong output\n",
        encoding="utf-8",
    )
    return srcdir


def test_builder_detects_mismatch(tmp_path):
    app, warnings = _build("cli-test", _mismatch_project(tmp_path), tmp_path)

    assert app.builder.failed == 1
    assert app.builder.passed == 0
    assert "cli-test example 1 mismatch on stdout" in warnings.getvalue()
    assert app.statuscode == 1
