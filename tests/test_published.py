import json
from collections.abc import Callable
from pathlib import Path

import pytest

from marketplace.catalog import Catalog, Owner, Repository
from marketplace.published import PublishedError, problems

type Publish = Callable[[str, dict[str, str]], str]

RUST = {
    ".claude-plugin/plugin.json": json.dumps({"name": "rust"}),
    ".codex-plugin/plugin.json": json.dumps({"name": "rust"}),
    "plugins/diesel/.claude-plugin/plugin.json": json.dumps({"name": "diesel"}),
}
PYTHON = {".claude-plugin/plugin.json": json.dumps({"name": "python"})}


def pinned(rust: str, python: str) -> dict[Repository, str]:
    return {
        Repository(Owner.TOMMYSTANDARDS, "rust"): rust,
        Repository(Owner.TOMMYSTANDARDS, "python"): python,
    }


@pytest.fixture
def store(tmp_path: Path, github: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty object store whose fetches from GitHub reach the local publishers."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.{github.as_uri()}/.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "https://github.com/tommystandards/")
    monkeypatch.setenv("GIT_CONFIG_KEY_1", f"url.{github.as_uri()}/tjentic/.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "https://github.com/tjentic/")
    path = tmp_path / "store"
    path.mkdir()
    return path


def test_problems_accepts_commits_that_publish_every_listed_plugin(
    catalog: Catalog, publish: Publish, store: Path
) -> None:
    pins = pinned(publish("rust", RUST), publish("python", PYTHON))

    assert problems(catalog, pins, store) == []


def test_problems_fetches_a_plugin_from_the_owner_the_list_names(
    write_list: Callable[[str], Path], publish: Publish, store: Path
) -> None:
    catalog = Catalog.read(
        write_list('[plugins.rust]\nowner = "tjentic"\nrepository = "standards"\n')
    )
    pin = publish("tjentic/standards", RUST)

    assert problems(catalog, {Repository(Owner.TJENTIC, "standards"): pin}, store) == []


def test_problems_reads_the_pinned_commit_not_the_head(
    catalog: Catalog, publish: Publish, store: Path
) -> None:
    pins = pinned(publish("rust", RUST), publish("python", PYTHON))
    publish("rust", {".claude-plugin/plugin.json": "{}"})

    assert problems(catalog, pins, store) == []


@pytest.mark.parametrize(
    ("changed", "problem"),
    [
        (
            {"plugins/diesel/.claude-plugin/plugin.json": '{"name": "orm"}'},
            "diesel: tommystandards/rust "
            "{pin}:plugins/diesel/.claude-plugin/plugin.json names orm",
        ),
        (
            {".codex-plugin/plugin.json": '{"name": "rusty"}'},
            "rust: tommystandards/rust {pin}:.codex-plugin/plugin.json names rusty",
        ),
        (
            {".claude-plugin/plugin.json": "{}"},
            "rust: tommystandards/rust {pin}:.claude-plugin/plugin.json is invalid",
        ),
    ],
)
def test_problems_reports_a_plugin_published_under_another_name(
    catalog: Catalog,
    publish: Publish,
    store: Path,
    changed: dict[str, str],
    problem: str,
) -> None:
    pin = publish("rust", RUST | changed)
    pins = pinned(pin, publish("python", PYTHON))

    assert problems(catalog, pins, store) == [problem.format(pin=pin)]


def test_problems_reports_a_plugin_missing_from_its_commit(
    catalog: Catalog, publish: Publish, store: Path
) -> None:
    moved = publish("python", {"README.md": "Moved"})
    pins = pinned(publish("rust", RUST), moved)

    assert problems(catalog, pins, store) == [
        f"python: tommystandards/python has no {moved}:.claude-plugin/plugin.json"
    ]


def test_problems_starts_no_maintenance_between_fetches(
    catalog: Catalog,
    publish: Publish,
    store: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Background maintenance rewrites `shallow` while a later fetch relies on it."""
    pins = pinned(publish("rust", RUST), publish("python", PYTHON))
    trace = tmp_path / "trace"
    monkeypatch.setenv("GIT_TRACE2_EVENT", str(trace))

    problems(catalog, pins, store)

    events = [json.loads(line) for line in trace.read_text("utf-8").splitlines()]
    commands = [event["argv"] for event in events if event["event"] == "start"]
    assert any("fetch" in command for command in commands)
    assert not [command for command in commands if "maintenance" in command]


def test_problems_reports_a_commit_it_cannot_fetch(
    catalog: Catalog, publish: Publish, store: Path
) -> None:
    publish("python", PYTHON)
    pins = pinned(publish("rust", RUST), "f" * 40)

    with pytest.raises(PublishedError, match="git fetch failed"):
        problems(catalog, pins, store)
