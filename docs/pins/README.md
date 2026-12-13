# How pins move

Each publisher repository is pinned to one full 40-character commit. The pin is
written only in the two manifests, once in each plugin's `source.sha`:

```json
"source": {
  "source": "git-subdir",
  "url": "https://github.com/tommystandards/rust-standards.git",
  "path": "plugins/diesel",
  "sha": "00f3f869050ab2ef7b9d2cc387086f7db38578c5"
}
```

[`plugins.toml`](../../plugins.toml) holds everything else and no commit, so a
publisher merge changes only the files Renovate already updates.

| Step | What happens |
| --- | --- |
| A publisher merges to `main` | Its head moves. |
| Renovate runs | The [tommystandards Renovate preset](https://github.com/tommystandards/renovate-config) finds every `url` and `sha` pair in both manifests, and opens one pull request that moves every pin of that repository to its new head. |
| CI runs on that pull request | `marketplace check` passes because both manifests still agree with each other and with the list. `marketplace verify` fetches the new commit and checks it still publishes each listed plugin. |
| CI passes | Renovate merges the pull request. |

Every plugin from one repository shares its pin: `rust`, `diesel`, `seaorm` and
`sqlx` all install the same `rust-standards` commit. `marketplace check` fails if
the two manifests, or two plugins from one repository, disagree, and if a manifest
no longer matches the list.

## What keeps pins moving

A repository transfer or a new organization drops both of these, and pins then
stop without an error.

| Needed | Where |
| --- | --- |
| The Renovate app installed | The organization that owns the marketplace and its publishers |
| Renovate as a bypass actor for pull requests | The marketplace's `main` ruleset, so a plugin pin pull request merges without `tj review`. A publisher's ruleset matters only for its own pin pull requests |

The [Pins workflow](../../.github/workflows/pins.yml) fails when a publisher's
change has been unpinned for 12 hours. A pin pull request with a failing check
holds a pin back too.
