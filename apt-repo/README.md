# Kiwi Linux apt repository

Served at <https://kiwi-linux.github.io/apt>. Nothing large lives in git:

- `.deb` files are stored as **release assets** (`kiwi-packages`, `kernel-<version>`).
- `publish.yml` downloads them, builds a signed index (`scripts/make-repo.sh`)
  and deploys it to GitHub Pages.
- `kernel.yml` tracks CachyOS's BORE kernel every 6 hours and builds new versions.
- `packages.yml` rebuilds Kiwi's packages when `packages/` changes in
  [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux).

Source of truth: the `apt-repo/` folder of the main repository.
Secret `APT_SIGNING_KEY`: the archive signing key (fingerprint
`0CFC 5869 4065 0329 A294  5383 84D5 A760 2EC7 9C87`).
