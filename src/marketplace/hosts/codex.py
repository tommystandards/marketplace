"""The Codex marketplace manifest.

Codex installs no dependencies, so a project selects each plugin a plugin needs.
"""

import json
from collections.abc import Mapping
from pathlib import PurePosixPath

from marketplace.catalog import Catalog, Repository

PATH = PurePosixPath(".agents/plugins/marketplace.json")


def render(catalog: Catalog, pins: Mapping[Repository, str]) -> str:
    manifest = {
        "name": catalog.name,
        "interface": {"displayName": catalog.display_name},
        "plugins": [
            {
                "name": name,
                "source": plugin.source(pins[plugin.publisher]),
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }
            for name, plugin in catalog.plugins.items()
        ],
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
