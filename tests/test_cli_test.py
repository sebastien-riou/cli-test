from pathlib import Path

import pytest

from cli_test import cli as cli_module
from cli_test.cli import main
from cli_test.config import Config, default_config, merge_config
from cli_test.parser import parse_file
from cli_test.runner import run_example


def test_parse_simple_example(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text(
        """cli-test-cmd
echo ' he'
cli-test-out
 he
cli-test-end
""",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].cmd == "echo ' he'"
    assert examples[0].stdout == " he"
    assert examples[0].stderr == ""


def test_parse_comment_indented_example(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text(
        """#    cli-test-cmd
#        echo ' he'
#    cli-test-out
#         he
#    cli-test-end
""",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].cmd == "echo ' he'"
    assert examples[0].stdout == " he"


def test_run_example_passes(tmp_path):
    cmd = "python -c \"import sys; sys.stdout.write(' he')\""
    result = run_example(cmd, cwd=str(tmp_path), timeout=5)

    assert result["ok"] is True
    assert result["stdout"] == " he"
    assert result["stderr"] == ""


def test_run_example_reports_location_on_mismatch(tmp_path):
    cmd = "python -c \"import sys; sys.stdout.write('bye')\""
    result = run_example(cmd, cwd=str(tmp_path), timeout=5)
    # expected output is the default ' he' in the runner call path when comparing a value
    # this asserts the mismatch metadata is present for the first differing byte.
    assert "location" in result
    assert result["location"]["line"] >= 1
    assert result["location"]["column"] >= 1


def test_apply_override_accepts_hyphenated_key(tmp_path):
    cfg = Config().apply_override({"run-dir": str(tmp_path)})

    assert cfg.run_dir == str(tmp_path)


def test_apply_override_accepts_underscore_key(tmp_path):
    cfg = Config().apply_override({"run_dir": str(tmp_path)})

    assert cfg.run_dir == str(tmp_path)


def test_parse_code_marker(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text(
        """cli-test-cmd
python -c "import sys; sys.exit(3)"
cli-test-ret
3
cli-test-end
""",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].code == "3"


def test_parse_comment_indented_cfg(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text(
        """// cli-test-cmd
// echo ' he'
// cli-test-cfg
// timeout=10s
// cli-test-out
// he
// cli-test-end
""",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].cmd == "echo ' he'"
    assert examples[0].stdout == "he"
    assert examples[0].config == {"timeout": "10s"}


def _cli_run_example(tmp_path, text):
    path = tmp_path / "sample.txt"
    path.write_text(text, encoding="utf-8")
    examples = parse_file(path)
    return cli_module.run_example(examples[0], default_config())


def test_return_code_defaults_to_zero(tmp_path):
    result = _cli_run_example(
        tmp_path,
        'cli-test-cmd\npython -c "import sys; sys.exit(1)"\ncli-test-end\n',
    )

    assert result["ok"] is False
    stream, expected, actual, _ = result["failed"]
    assert stream == "returncode"
    assert expected == b"0"
    assert actual == b"1"


def test_return_code_marker_accepts_matching_code(tmp_path):
    result = _cli_run_example(
        tmp_path,
        'cli-test-cmd\npython -c "import sys; sys.exit(3)"\ncli-test-ret\n3\ncli-test-end\n',
    )

    assert result["ok"] is True


def test_examples_demo_md():
    path = Path(__file__).resolve().parent.parent / "examples" / "demo.md"

    assert cli_module.main([str(path)]) == 0


def test_examples_demo_adoc():
    path = Path(__file__).resolve().parent.parent / "examples" / "demo.adoc"

    assert cli_module.main([str(path)]) == 0


def test_md_transcript_block(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "# doc\n"
        "\n"
        "<!-- cli-test ret=2 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.exit(2)\"\n"
        "```\n"
        "\n"
        "<!-- cli-test -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stdout.write('out')\"\n"
        "out\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 2
    assert examples[0].cmd == 'python -c "import sys; sys.exit(2)"'
    assert examples[0].code == "2"
    assert examples[0].stdout == ""
    assert examples[1].cmd == 'python -c "import sys; sys.stdout.write(\'out\')"'
    assert examples[1].stdout == "out"

    for example in examples:
        cfg = merge_config(default_config(), example.config)
        assert cli_module.run_example(example, cfg)["ok"] is True


def test_adoc_transcript_block(tmp_path):
    path = tmp_path / "doc.adoc"
    path.write_text(
        "= doc\n"
        "\n"
        "// cli-test\n"
        "[source,console]\n"
        "----\n"
        "$ echo hi\n"
        "hi\n"
        "----\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].cmd == "echo hi"
    assert examples[0].stdout == "hi"

    cfg = merge_config(default_config(), examples[0].config)
    assert cli_module.run_example(examples[0], cfg)["ok"] is True


def test_md_transcript_out_option(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test out=3 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stdout.write('$ hello\\nplain')\"\n"
        "$ hello\n"
        "plain\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].cmd == "python -c \"import sys; sys.stdout.write('$ hello\\nplain')\""
    assert examples[0].stdout == "$ hello\nplain"
    assert examples[0].stderr == ""

    cfg = merge_config(default_config(), examples[0].config)
    assert cli_module.run_example(examples[0], cfg)["ok"] is True


def test_md_transcript_err_option(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test err=3 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stderr.write('$ diag\\n')\"\n"
        "$ diag\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].stdout == ""
    assert examples[0].stderr == "$ diag"

    cfg = merge_config(default_config(), examples[0].config)
    assert cli_module.run_example(examples[0], cfg)["ok"] is True


def test_md_transcript_out_then_err_options(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test out=3 err=4 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stdout.write('$ to stdout\\n'); sys.stderr.write('to stderr\\n')\"\n"
        "$ to stdout\n"
        "to stderr\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].stdout == "$ to stdout"
    assert examples[0].stderr == "to stderr"


def test_md_transcript_blank_lines_in_output(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stdout.write('a\\n\\nb\\n')\"\n"
        "a\n"
        "\n"
        "b\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].stdout == "a\n\nb"

    cfg = merge_config(default_config(), examples[0].config)
    assert cli_module.run_example(examples[0], cfg)["ok"] is True


def test_md_transcript_blank_line_between_commands(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test -->\n"
        "```console\n"
        "$ echo a\n"
        "a\n"
        "\n"
        "$ echo b\n"
        "b\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 2
    assert examples[0].stdout == "a\n"
    assert examples[1].stdout == "b"

    for example in examples:
        cfg = merge_config(default_config(), example.config)
        assert cli_module.run_example(example, cfg)["ok"] is True


def test_md_transcript_blank_line_in_out_region(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        "<!-- cli-test out=3 -->\n"
        "```console\n"
        "$ python -c \"import sys; sys.stdout.write('a\\n\\nb\\n')\"\n"
        "a\n"
        "\n"
        "b\n"
        "```\n",
        encoding="utf-8",
    )

    examples = parse_file(path)

    assert len(examples) == 1
    assert examples[0].stdout == "a\n\nb"


def test_md_transcript_out_option_outside_block_raises(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text("<!-- cli-test out=9 -->\n```console\n$ echo hi\n```\n", encoding="utf-8")

    with pytest.raises(ValueError, match="out=9 points outside the transcript block"):
        parse_file(path)


def test_md_transcript_out_option_before_command_raises(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text("<!-- cli-test out=1 -->\n```console\n$ echo hi\nhi\n```\n", encoding="utf-8")

    with pytest.raises(ValueError, match="does not follow any command"):
        parse_file(path)


def test_transcript_anchor_without_block_raises(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text("<!-- cli-test -->\n\nsome prose\n", encoding="utf-8")

    with pytest.raises(ValueError, match="not followed by a code or listing block"):
        parse_file(path)


def _get_file_based_test_cases():
    """Discover all test cases from inputs/outputs directories."""
    inputs_dir = Path(__file__).parent / "inputs"
    outputs_dir = Path(__file__).parent / "outputs"
    
    if not inputs_dir.exists():
        return []
    
    test_cases = []
    for input_file in sorted(inputs_dir.glob("*.txt")):
        output_file = outputs_dir / input_file.name
        if output_file.exists():
            test_cases.append(pytest.param(
                input_file.stem,
                input_file,
                output_file,
                id=input_file.stem
            ))
    
    return test_cases


@pytest.mark.parametrize("test_name,input_file,output_file", _get_file_based_test_cases())
def test_file_based_test_cases(tmp_path, capsys, test_name, input_file, output_file):
    """Generic test function that runs CLI tests from input/output file pairs."""
    # Copy input file to temp directory with normalized name for output matching
    test_input = tmp_path / input_file.name
    test_input.write_text(input_file.read_text(encoding="utf-8"), encoding="utf-8")
    
    # Run the CLI
    exit_code = main([str(test_input)])
    captured = capsys.readouterr().out
    
    # Load expected output
    expected_output = output_file.read_text(encoding="utf-8")
    
    # Check that all expected lines are in the output
    # (We match line-by-line to be flexible with file paths)
    for expected_line in expected_output.strip().split("\n"):
        assert expected_line in captured, f"Expected line not found in output:\n  Expected: {expected_line}\n  Got: {captured}"


def test_cfg_timeout_zero_disables_timeout(tmp_path, capsys):
    path = tmp_path / "sample.txt"
    path.write_text(
        "cli-test-cmd\n"
        "python -c \"import time; import sys; time.sleep(1.5); sys.stdout.write('done')\"\n"
        "cli-test-cfg\n"
        "    timeout=0\n"
        "cli-test-out\n"
        "done\n"
        "cli-test-end\n",
        encoding="utf-8",
    )

    code = main([str(path)])

    out = capsys.readouterr().out
    assert code == 0
    assert "1 passed" in out


def test_cli_timeout_zero_disables_timeout(tmp_path, capsys):
    path = tmp_path / "sample.txt"
    path.write_text(
        "cli-test-cmd\n"
        "python -c \"import time; import sys; time.sleep(1.5); sys.stdout.write('done')\"\n"
        "cli-test-out\n"
        "done\n"
        "cli-test-end\n",
        encoding="utf-8",
    )

    code = main(["--timeout", "0", str(path)])

    out = capsys.readouterr().out
    assert code == 0
    assert "1 passed" in out


def test_runner_timeout_zero_disables_timeout(tmp_path):
    cmd = "python -c \"import time; import sys; time.sleep(0.5); sys.stdout.write(' he')\""
    result = run_example(cmd, cwd=str(tmp_path), timeout=0)

    assert result["ok"] is True
    assert result["stdout"] == " he"
