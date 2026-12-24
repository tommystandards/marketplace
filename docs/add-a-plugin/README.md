# Add or change a plugin

Every plugin the tommystandards organization publishes has one table in
[`plugins.toml`](../../plugins.toml). The two manifests are generated from it, so
never edit them by hand.

```toml
[plugins.rust]
repository = "rust"             # under github.com/tommystandards, unless `owner` says otherwise
path = "plugins/rust"           # the plugin's folder; leave out for the repository root
match = ["Cargo.toml", "*.rs"]  # files that select it for a project

[plugins.diesel]
repository = "rust"
path = "plugins/diesel"
dependencies = ["rust"]         # plugins Claude Code installs with it
```

A plugin without `match` is never selected from a project's files: a project
names it explicitly.

A plugin published by another organization also names its repository's owner:

```toml
[plugins.example]
owner = "tjentic"               # the repository is github.com/tjentic/standards
repository = "standards"
path = "plugins/example"
```

`owner` accepts only the organizations that `Owner` in
[`catalog.py`](../../src/marketplace/catalog.py) lists. To add one, also have the
[Renovate preset](https://github.com/tommystandards/renovate-config) move its pins
with the other publisher pins.

The table name is the plugin's name, and it must equal the `name` in the plugin's
`.claude-plugin/plugin.json` (and `.codex-plugin/plugin.json` when it has one).
`match` patterns are case-sensitive and use
[`PurePosixPath.match`](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.match),
so `*.rs` matches a Rust file in any folder.

Then, from a checkout, write the manifests and run the checks:

```sh
uv sync --locked
uv run --locked marketplace generate
uv run --locked marketplace check
uv run --locked marketplace verify
claude plugin validate .
```

`generate` keeps the commit each repository is already pinned to and pins a new
repository to the head of its default branch. `verify` needs network access: it
fetches each pinned commit and reports a plugin that is missing or published under
another name. Commit `plugins.toml` and both manifests together.
