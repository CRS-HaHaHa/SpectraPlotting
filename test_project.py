import os

import pytest

import project
from project import (
    ask_output,
    ask_required,
    find_nmr_folders,
    find_spectrum_files,
    relative_path,
)
from modules.nmr_processing import is_referenced
from modules.uv_ir_processing import read_file


def test_find_nmr_folders(tmp_path):
    base = tmp_path / "input_NMR"
    experiment = base / "sample" / "1"
    experiment.mkdir(parents=True)
    (experiment / "fid").write_text("")
    (experiment / "acqus").write_text("")

    incomplete = base / "incomplete"  # has 'fid' but no 'acqus'
    incomplete.mkdir()
    (incomplete / "fid").write_text("")

    assert find_nmr_folders(str(base)) == [str(experiment)]
    assert find_nmr_folders(str(tmp_path / "missing")) == []


def test_find_spectrum_files(tmp_path):
    base = tmp_path / "input_UV"
    base.mkdir()
    for name in ["b.txt", "a.TXT", "c.csv"]:
        (base / name).write_text("")
    (base / "sub").mkdir()
    (base / "sub" / "d.txt").write_text("")  # sub-folders are not searched

    assert find_spectrum_files(str(base)) == [str(base / "a.TXT"), str(base / "b.txt")]


def test_relative_path():
    path = os.path.join("home", "user", "project", "input_UV", "dye.txt")
    assert relative_path(path, "input", "UV") == os.path.join("input_UV", "dye.txt")

    path = os.path.join("project", "output_IR", "plot.png")
    assert relative_path(path, "output", "IR") == os.path.join("output_IR", "plot.png")

    with pytest.raises(ValueError):
        relative_path(os.path.join("project", "other", "dye.txt"), "input", "UV")


def test_ask_required(monkeypatch):
    answers = iter(["", "   ", "  hello  "])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert ask_required("Name: ") == "hello"


def test_ask_output(tmp_path, monkeypatch):
    monkeypatch.setattr(project, "PROJECT_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("builtins.input", lambda _: "plot")

    first = ask_output("UV")
    assert first == str(tmp_path / "output_UV" / "plot.png")

    open(first, "w").close()  # the name is now taken
    assert ask_output("UV") == str(tmp_path / "output_UV" / "plot_1.png")

    monkeypatch.setattr("builtins.input", lambda _: "../escape")
    assert ask_output("UV") == str(tmp_path / "output_UV" / "escape.png")


def test_read_file(tmp_path):
    uv = tmp_path / "uv.txt"
    uv.write_text("Title\nHeader\n350,0.1\n351,0.2\n")
    assert read_file(str(uv), "UV") == ([350.0, 351.0], [0.1, 0.2])

    ir = tmp_path / "ir.txt"
    ir.write_text("a\nb\nc\nd\n400.5\t99.0\n401.5\t98.5\n")
    assert read_file(str(ir), "IR") == ([400.5, 401.5], [99.0, 98.5])


def test_read_file_long_header(tmp_path):
    long_header = tmp_path / "long.txt"
    long_header.write_text("Summary\nStart:,800 nm\nVersion:,1.12\n\n350,0.1\n351,0.2\n")
    assert read_file(str(long_header), "UV") == ([350.0, 351.0], [0.1, 0.2])


def test_read_file_invalid(tmp_path):
    no_data = tmp_path / "no_data.txt"
    no_data.write_text("Title\nHeader\nnot,numbers\n")
    with pytest.raises(SystemExit):
        read_file(str(no_data), "UV")

    broken = tmp_path / "broken.txt"
    broken.write_text("350,0.1\n351,abc\n")
    with pytest.raises(SystemExit):
        read_file(str(broken), "UV")


def test_is_referenced():
    assert is_referenced({"acqus": {}, "procs": {}}) is True
    assert is_referenced({"acqus": {}}) is False
