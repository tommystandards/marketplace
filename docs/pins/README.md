# How pins move

Each publisher repository is pinned to one full 40-character commit. The pin is
written only in the two manifests, once in each plugin's `source.sha`:

```json
"source": {
  "source": "git-subdir",
  "url": "https://github.com/tommystandards/rust.git",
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

A publisher may belong to another organization that
[`plugins.toml`](../add-a-plugin/README.md) names as the plugin's `owner`. Its pin
moves the same way. The preset decides when: it moves `tommystandards` and `tjentic`
pins at any time.

Every plugin from one repository shares its pin: `rust`, `diesel`, `seaorm` and
`sqlx` all install the same `tommystandards/rust` commit. `marketplace check` fails if
the two manifests, or two plugins from one repository, disagree, and if a manifest
no longer matches the list.
