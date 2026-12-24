import json

from marketplace.catalog import Catalog, Owner, Repository
from marketplace.hosts import codex

PINS = {
    Repository(Owner.TOMMYSTANDARDS, "rust"): "a" * 40,
    Repository(Owner.TOMMYSTANDARDS, "python"): "b" * 40,
}


def test_render_offers_each_plugin_without_installing_it(catalog: Catalog) -> None:
    manifest = json.loads(codex.render(catalog, PINS))

    assert manifest["name"] == "tommystandards"
    assert manifest["interface"] == {"displayName": "tommystandards"}
    assert manifest["plugins"][2] == {
        "name": "python",
        "source": catalog.plugins["python"].source("b" * 40),
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Productivity",
    }


def test_render_leaves_dependencies_to_the_project(catalog: Catalog) -> None:
    plugins = json.loads(codex.render(catalog, PINS))["plugins"]

    assert all("dependencies" not in plugin for plugin in plugins)
