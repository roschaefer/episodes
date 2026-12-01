import subprocess

import pytest

import watch


def test_snapshot_detects_added_changed_and_deleted_sources_but_ignores_rendered_files(tmp_path):
    before = watch.snapshot([tmp_path])
    source = tmp_path / "de.md"
    source.write_text("First")
    added = watch.snapshot([tmp_path])
    assert added != before
    source.write_text("Updated example")
    assert watch.snapshot([tmp_path]) != added
    source.unlink()
    (tmp_path / "output.pdf").write_bytes(b"pdf")
    (tmp_path / "cache.pyc").write_bytes(b"cache")
    assert watch.snapshot([tmp_path]) == before


def test_failed_build_waits_for_a_source_change_then_retries(tmp_path, monkeypatch):
    source = tmp_path / "de.md"
    source.write_text("First")
    calls = []

    def build(command, cwd):
        calls.append(command)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return subprocess.CompletedProcess(command, 1)

    sleeps = 0

    def sleep(interval):
        nonlocal sleeps
        sleeps += 1
        if sleeps == 2:
            source.write_text("Updated example")

    monkeypatch.setattr(watch.subprocess, "run", build)
    monkeypatch.setattr(watch.time, "sleep", sleep)
    with pytest.raises(KeyboardInterrupt):
        watch.watch(["render"], [tmp_path])
    assert calls == [["render"], ["render"]]
    assert sleeps == 3


def test_a_manifest_can_be_watched_without_watching_all_generated_media(tmp_path):
    manifest = tmp_path / "examples.toml"
    manifest.write_text('[demo]\nsource = "example.md"\n')
    before = watch.snapshot([manifest])
    manifest.write_text('[demo]\nsource = "changed.md"\n')
    assert watch.snapshot([manifest]) != before
