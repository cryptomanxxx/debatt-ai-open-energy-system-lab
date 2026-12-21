"""Check that every experiment follows the layout described in CLAUDE.md."""

import re
from datetime import date
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parent.parent / "experiments"
SECTIONS = ["Question", "Hypothesis", "Method", "Results", "Limitations", "Next step"]
LABELS = ['measured', 'modelled', 'synthetic']


def layout_problems(folder):
    problems = []
    match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-[a-z0-9]+(-[a-z0-9]+)*", folder.name)
    try:
        date.fromisoformat(match.group(1) if match else "")
    except ValueError:
        problems.append("folder name is not YYYY-MM-DD-short-name")

    readme = folder / "README.md"
    if not readme.is_file():
        return problems + ["README.md is missing"]

    parts = re.split(r"^## +(.+?) *$", readme.read_text(encoding="utf-8"), flags=re.MULTILINE)
    sections = dict(zip(parts[1::2], parts[2::2]))
    for name in SECTIONS:
        if not sections.get(name, "").strip():
            problems.append(f"section '{name}' is missing or empty")
    if not any(f"`{label}`" in sections.get("Results", "") for label in LABELS):
        problems.append("Results has no evidence label")
    return problems


def write_report(folder, results):
    folder.mkdir()
    text = "".join(f"## {name}\n\n{results if name == 'Results' else 'Text.'}\n\n" for name in SECTIONS)
    (folder / "README.md").write_text(text, encoding="utf-8")


def test_all_experiments_follow_the_layout():
    folders = [p for p in EXPERIMENTS.iterdir() if p.is_dir() and p.name != "__pycache__"]
    problems = {p.name: found for p in folders if (found := layout_problems(p))}
    assert not problems


def test_checker_accepts_a_complete_report(tmp_path):
    folder = tmp_path / "2026-01-31-example"
    write_report(folder, f"`{LABELS[0]}`: text.")
    assert layout_problems(folder) == []


def test_checker_rejects_an_unlabelled_result(tmp_path):
    folder = tmp_path / "2026-01-31-example"
    write_report(folder, "Text.")
    assert layout_problems(folder) == ["Results has no evidence label"]


def test_checker_rejects_a_bad_name_and_missing_report(tmp_path):
    folder = tmp_path / "2026-02-31-example"
    folder.mkdir()
    assert layout_problems(folder) == ["folder name is not YYYY-MM-DD-short-name", "README.md is missing"]
