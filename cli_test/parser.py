from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


MARKERS = (
    "cli-test-cmd",
    "cli-test-cfg",
    "cli-test-out",
    "cli-test-err",
    "cli-test-ret",
    "cli-test-end",
)

# file suffixes supporting comment-anchored transcript blocks (see README)
TRANSCRIPT_SUFFIXES = (".md", ".adoc", ".asciidoc")
_TRANSCRIPT_ANCHOR = "cli-test"
_TRANSCRIPT_CMP = str(Path(__file__).with_name("_sphinx_compare.py"))
_MD_FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
_ADOC_LISTING = "----"


@dataclass
class Example:
    cmd: str = ""
    stdout: str = ""
    stderr: str = ""
    code: str = ""
    config: Dict[str, object] = field(default_factory=dict)
    path: Optional[Path] = None
    index: int = 0
    block_prefix: str = ""
    content_indent: str = ""
    cmd_start_line: int = 0
    stdout_start_line: int = 0
    stderr_start_line: int = 0
    code_start_line: int = 0
    cmd_lines: List[str] = field(default_factory=list)
    stdout_lines: List[str] = field(default_factory=list)
    stderr_lines: List[str] = field(default_factory=list)
    code_lines: List[str] = field(default_factory=list)


def _match_marker(line: str) -> Optional[Tuple[str, str]]:
    for marker in MARKERS:
        pos = line.find(marker)
        if pos < 0:
            continue
        suffix = line[pos + len(marker) :]
        if suffix.strip() == "":
            return line[:pos], marker
    return None


def _strip_block_prefix(line: str, block_prefix: str) -> str:
    if block_prefix and line.startswith(block_prefix):
        return line[len(block_prefix) :]
    return line


def _leading_ws(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def _compute_content_indent(lines: List[str], block_prefix: str) -> str:
    for line in lines:
        if not line.strip():
            continue
        without_block = _strip_block_prefix(line, block_prefix)
        return without_block[: len(without_block) - len(without_block.lstrip())]
    return ""


def _normalize_block(lines: List[str], block_prefix: str, content_indent: str) -> str:
    out: List[str] = []
    for line in lines:
        if not line.strip():
            out.append("")
            continue
        without_block = _strip_block_prefix(line, block_prefix)
        if content_indent and without_block.startswith(content_indent):
            without_block = without_block[len(content_indent) :]
        out.append(without_block)
    return "\n".join(out)


def _parse_cfg_block(lines: List[str]) -> Dict[str, object]:
    cfg: Dict[str, object] = {}
    for raw in lines:
        text = raw.strip()
        if not text:
            continue
        if "=" not in text:
            raise ValueError(f"Invalid config line: {raw!r}")
        key, value = text.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValueError(f"Invalid config key in: {raw!r}")
        cfg[key] = value
    return cfg


def _anchor_content(line: str, suffix: str) -> Optional[str]:
    """Return the inner text of a comment line usable as a transcript anchor."""
    stripped = line.strip()
    if suffix == ".md":
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            return stripped[4:-3].strip()
        return None
    if stripped.startswith("//"):
        return stripped[2:].strip()
    return None


def _anchor_options(text: str, path: Path, line_number: int) -> Dict[str, object]:
    tokens = text.split()
    options: Dict[str, object] = {}
    for token in tokens[1:]:
        key, separator, value = token.partition("=")
        if not separator or not key:
            raise ValueError(f"{path}:{line_number}: invalid cli-test anchor option: {token!r}")
        options[key] = value
    return options


def _find_transcript_block(
    lines: List[str], start: int, suffix: str, path: Path, anchor_line: int
) -> Optional[List[Tuple[int, str]]]:
    """Find the code/listing block following an anchor, with 1-based line numbers."""
    i = start
    if suffix == ".md":
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines):
            return None
        match = _MD_FENCE_RE.match(lines[i])
        if match is None:
            return None
        fence_char = match.group(1)[0]
        close_re = re.compile(r"^" + re.escape(fence_char) + r"{3,}\s*$")
        content = []
        j = i + 1
        while j < len(lines) and close_re.match(lines[j]) is None:
            content.append((j + 1, lines[j]))
            j += 1
        if j >= len(lines):
            raise ValueError(f"{path}:{anchor_line}: unterminated code block")
        return content

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or (stripped.startswith("[") and stripped.endswith("]")):
            i += 1
            continue
        break
    if i >= len(lines) or lines[i].strip() != _ADOC_LISTING:
        return None
    content = []
    j = i + 1
    while j < len(lines) and lines[j].strip() != _ADOC_LISTING:
        content.append((j + 1, lines[j]))
        j += 1
    if j >= len(lines):
        raise ValueError(f"{path}:{anchor_line}: unterminated listing block")
    return content


def _parse_transcript_option_int(
    options: Dict[str, object], key: str, path: Path
) -> Optional[int]:
    if key not in options:
        return None
    try:
        return int(str(options[key]))
    except ValueError:
        raise ValueError(
            f"{path}: invalid {key} option: {options[key]!r} (expected an integer)"
        )


def _parse_transcript_content(
    content: List[Tuple[int, str]], path: Path, options: Dict[str, object], anchor_line: int
) -> List[Example]:
    if "ret" in options:
        try:
            int(str(options["ret"]))
        except ValueError:
            raise ValueError(f"{path}: invalid ret option: {options['ret']!r} (expected an integer)")
    # out=N / err=N: expected stdout (resp. stderr) starts N lines below the
    # anchor (the fence line counts) and runs to the end of the block, so
    # output starting with `$ ` is not mistaken for a new command.
    out_offset = _parse_transcript_option_int(options, "out", path)
    err_offset = _parse_transcript_option_int(options, "err", path)
    out_start = anchor_line + out_offset if out_offset is not None else None
    err_start = anchor_line + err_offset if err_offset is not None else None
    if out_start is not None and err_start is not None and err_start <= out_start:
        raise ValueError(f"{path}: err={err_offset} must come after out={out_offset}")
    if out_start is not None and (not content or out_start > content[-1][0]):
        raise ValueError(f"{path}: out={out_offset} points outside the transcript block")
    if err_start is not None and (not content or err_start > content[-1][0]):
        raise ValueError(f"{path}: err={err_offset} points outside the transcript block")
    config = {
        key: value
        for key, value in options.items()
        if key not in ("ret", "out", "err")
    }
    # transcript blocks cannot express a trailing newline, so compare with
    # trailing newlines ignored unless the user supplies a custom cmp
    config.setdefault("cmp", _TRANSCRIPT_CMP)

    examples: List[Example] = []
    current: Optional[Example] = None
    indent = ""

    def finalize() -> None:
        assert current is not None
        if current.stdout_lines:
            current.stdout_start_line = current.stdout_lines[0][0]
            current.stdout = "\n".join(text for _, text in current.stdout_lines)
        if current.stderr_lines:
            current.stderr_start_line = current.stderr_lines[0][0]
            current.stderr = "\n".join(text for _, text in current.stderr_lines)
        current.code = str(options.get("ret", ""))
        current.config = dict(config)
        examples.append(current)

    def capture(stream: str, line_number: int, line: str) -> None:
        if current is None:
            raise ValueError(
                f"{path}:{line_number}: expected output does not follow any command"
            )
        if not line.strip():
            return
        if indent and line.startswith(indent):
            line = line[len(indent):]
        target = current.stdout_lines if stream == "stdout" else current.stderr_lines
        target.append((line_number, line))

    for line_number, line in content:
        if out_start is not None and line_number >= out_start:
            if err_start is not None and line_number >= err_start:
                capture("stderr", line_number, line)
            else:
                capture("stdout", line_number, line)
            continue
        if err_start is not None and line_number >= err_start:
            capture("stderr", line_number, line)
            continue
        stripped = line.lstrip()
        if stripped.startswith("$ "):
            if current is not None:
                finalize()
                current = None
            cmd = stripped[2:].strip()
            if not cmd:
                raise ValueError(f"{path}:{line_number}: empty command in transcript block")
            current = Example(path=path, cmd=cmd, cmd_start_line=line_number)
            indent = line[: len(line) - len(stripped)]
        elif current is not None:
            if not line.strip():
                continue
            if indent and line.startswith(indent):
                line = line[len(indent):]
            current.stdout_lines.append((line_number, line))
    if current is not None:
        finalize()
    return examples


def _parse_transcript_anchors(path: Path, lines: List[str], start_index: int) -> List[Example]:
    suffix = path.suffix.lower()
    examples: List[Example] = []
    for index, line in enumerate(lines):
        content = _anchor_content(line, suffix)
        if content is None:
            continue
        tokens = content.split()
        if not tokens or tokens[0] != _TRANSCRIPT_ANCHOR:
            continue
        options = _anchor_options(content, path, index + 1)
        block = _find_transcript_block(lines, index + 1, suffix, path, index + 1)
        if block is None:
            raise ValueError(f"{path}:{index + 1}: cli-test anchor is not followed by a code or listing block")
        for example in _parse_transcript_content(block, path, options, index + 1):
            example.index = start_index + len(examples) + 1
            examples.append(example)
    return examples


def parse_file(path: Path | str) -> List[Example]:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    examples: List[Example] = []
    current: Optional[Example] = None
    current_section: Optional[str] = None
    sections: Dict[str, List[str]] = {}
    block_prefix = ""
    content_indent = ""

    for line_number, line in enumerate(lines, start=1):
        match = _match_marker(line)
        if match is not None:
            prefix, marker = match
            if marker == "cli-test-cmd":
                current = Example(path=file_path, index=len(examples) + 1)
                current_section = "cmd"
                sections = {"cmd": []}
                block_prefix = prefix
                content_indent = ""
                current.block_prefix = prefix
                current.content_indent = ""
                current.cmd_start_line = line_number + 1
                current.stdout_start_line = 0
                current.stderr_start_line = 0
                current.cmd_lines = []
                current.stdout_lines = []
                current.stderr_lines = []
                continue

            if current is None:
                continue

            if marker == "cli-test-cfg":
                current_section = "cfg"
                sections.setdefault("cfg", [])
                continue

            if marker == "cli-test-out":
                current_section = "stdout"
                current.stdout_start_line = line_number + 1
                sections.setdefault("stdout", [])
                continue

            if marker == "cli-test-err":
                current_section = "stderr"
                current.stderr_start_line = line_number + 1
                sections.setdefault("stderr", [])
                continue

            if marker == "cli-test-ret":
                current_section = "code"
                current.code_start_line = line_number + 1
                sections.setdefault("code", [])
                continue

            if marker == "cli-test-end":
                if current is not None:
                    content_indent = _compute_content_indent(sections.get("cmd", []), block_prefix)
                    current.block_prefix = block_prefix
                    current.content_indent = content_indent
                    current.cmd_lines = sections.get("cmd", [])
                    current.stdout_lines = sections.get("stdout", [])
                    current.stderr_lines = sections.get("stderr", [])
                    current.code_lines = sections.get("code", [])
                    current.cmd = _normalize_block(sections.get("cmd", []), block_prefix, content_indent)
                    current.config = _parse_cfg_block(
                        _normalize_block(sections.get("cfg", []), block_prefix, content_indent).splitlines()
                    )
                    current.stdout = _normalize_block(sections.get("stdout", []), block_prefix, content_indent)
                    current.stderr = _normalize_block(sections.get("stderr", []), block_prefix, content_indent)
                    current.code = _normalize_block(sections.get("code", []), block_prefix, content_indent)
                    examples.append(current)
                current = None
                current_section = None
                sections = {}
                block_prefix = ""
                content_indent = ""
                continue

        if current is not None and current_section is not None:
            sections.setdefault(current_section, []).append(line)

    if current is not None:
        content_indent = _compute_content_indent(sections.get("cmd", []), block_prefix)
        current.block_prefix = block_prefix
        current.content_indent = content_indent
        current.cmd_lines = sections.get("cmd", [])
        current.stdout_lines = sections.get("stdout", [])
        current.stderr_lines = sections.get("stderr", [])
        current.code_lines = sections.get("code", [])
        current.cmd = _normalize_block(sections.get("cmd", []), block_prefix, content_indent)
        current.config = _parse_cfg_block(
            _normalize_block(sections.get("cfg", []), block_prefix, content_indent).splitlines()
        )
        current.stdout = _normalize_block(sections.get("stdout", []), block_prefix, content_indent)
        current.stderr = _normalize_block(sections.get("stderr", []), block_prefix, content_indent)
        current.code = _normalize_block(sections.get("code", []), block_prefix, content_indent)
        examples.append(current)

    if file_path.suffix.lower() in TRANSCRIPT_SUFFIXES:
        examples.extend(_parse_transcript_anchors(file_path, lines, start_index=len(examples)))

    return examples
