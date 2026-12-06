from pathlib import Path

import pytest

from cli_test.cli import main
from cli_test.config import ALL_TAG, Config, _coerce_tag_list, merge_config, tags_disabled
from cli_test.parser import parse_file


def _write_marker_example(tmp_path: Path, extra_cfg: str = "") -> Path:
    path = tmp_path / "sample.txt"
    path.write_text(
        "cli-test-cmd\n"
        "python -c \"import sys; sys.exit(1)\"\n"
        + extra_cfg
        + "cli-test-end\n",
        encoding="utf-8",
    )
    return path


def test_coerce_tag_list_from_string():
    assert _coerce_tag_list("a,b c") == ["a", "b", "c"]


def test_coerce_tag_list_from_list():
    assert _coerce_tag_list(["a", "b"]) == ["a", "b"]


def test_coerce_tag_list_rejects_invalid_names():
    with pytest.raises(ValueError):
        _coerce_tag_list(["bad,name"])
    with pytest.raises(ValueError):
        _coerce_tag_list(["bad name"])


def test_tags_disabled_semantics():
    assert tags_disabled([], [ALL_TAG]) is False
    assert tags_disabled(["hardware"], [ALL_TAG]) is True
    assert tags_disabled(["hardware"], ["hardware"]) is True
    assert tags_disabled([], ["hardware"]) is False
    assert tags_disabled(["hardware"], ["usb"]) is False
    assert tags_disabled(["hardware"], []) is False


def test_tags_config_override():
    base = Config()
    merged = merge_config(base, {"tags": "a,b"})
    assert merged.tags == ["a", "b"]


def test_untagged_example_runs_without_flags(tmp_path, capsys):
    path = _write_marker_example(tmp_path)

    code = main([str(path)])

    out = capsys.readouterr().out
    assert code == 1
    assert "1 examples, 0 passed, 0 timeout, 1 failed, 0 skipped" in out


def test_disabled_tag_skips_example(tmp_path, capsys):
    path = _write_marker_example(tmp_path, "cli-test-cfg\n    tags=hardware\n")

    code = main(["--disable-tag", "hardware", str(path)])

    out = capsys.readouterr().out
    assert code == 0
    assert "1 examples, 0 passed, 0 timeout, 0 failed, 1 skipped" in out


def test_disabled_tag_with_comma_list(tmp_path, capsys):
    path = _write_marker_example(tmp_path, "cli-test-cfg\n    tags=hardware,serial\n")

    code = main(["--disable-tag", "usb,serial", str(path)])

    out = capsys.readouterr().out
    assert code == 0
    assert "0 failed, 1 skipped" in out


def test_disable_tag_all_skips_every_tagged_example(tmp_path, capsys):
    path = tmp_path / "sample.txt"
    path.write_text(
        "cli-test-cmd\n"
        "python -c \"import sys; sys.exit(1)\"\n"
        "cli-test-cfg\n"
        "    tags=hardware\n"
        "cli-test-end\n"
        "\n"
        "cli-test-cmd\n"
        "python -c \"import sys; sys.exit(1)\"\n"
        "cli-test-cfg\n"
        "    tags=usb\n"
        "cli-test-end\n",
        encoding="utf-8",
    )

    code = main(["--disable-tag", "all", str(path)])

    out = capsys.readouterr().out
    assert code == 0
    assert "2 examples, 0 passed, 0 timeout, 0 failed, 2 skipped" in out


def test_disable_tag_all_keeps_untagged_example_running(tmp_path, capsys):
    path = tmp_path / "sample.txt"
    path.write_text(
        "cli-test-cmd\n"
        "python -c \"import sys; sys.exit(1)\"\n"
        "cli-test-cfg\n"
        "    tags=hardware\n"
        "cli-test-end\n"
        "\n"
        "cli-test-cmd\n"
        "python -c \"import sys; sys.exit(1)\"\n"
        "cli-test-end\n",
        encoding="utf-8",
    )

    code = main(["--disable-tag", "all", str(path)])

    out = capsys.readouterr().out
    assert code == 1
    assert "2 examples, 0 passed, 0 timeout, 1 failed, 1 skipped" in out


def test_tagged_example_runs_when_tag_enabled(tmp_path, capsys):
    path = _write_marker_example(tmp_path, "cli-test-cfg\n    tags=hardware\n")

    code = main([str(path)])

    out = capsys.readouterr().out
    assert code == 1
    assert "1 failed, 0 skipped" in out


def test_global_hooks_run_even_when_all_examples_skipped(tmp_path, capsys):
    path = _write_marker_example(tmp_path, "cli-test-cfg\n    tags=hardware\n")
    marker = tmp_path / "marker"

    code = main(
        [
            "--disable-tag",
            "hardware",
            "--run-dir",
            str(tmp_path),
            "--global-setup",
            "touch marker",
            "--global-cleanup",
            f"touch {marker.with_name('cleanup')} ",
            str(path),
        ]
    )

    out = capsys.readouterr().out
    assert code == 0
    assert "1 skipped" in out
    assert marker.is_file()
    assert marker.with_name("cleanup").is_file()


def test_md_anchor_tags(tmp_path):
    path = tmp_path / "sample.md"
    path.write_text(
        "<!-- cli-test tags=hardware ret=2 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.exit(2)\"\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].config["tags"] == "hardware"
    assert examples[0].code == "2"


def test_adoc_anchor_tags(tmp_path):
    path = tmp_path / "sample.adoc"
    path.write_text(
        "// cli-test tags=hardware\n"
        "[source,console]\n"
        "----\n"
        "$ python --version\n"
        "----\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].config["tags"] == "hardware"
