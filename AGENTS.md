# Athens: rules for agents

Athens is TunaOS's Pantheon image: a bootc OCI image that BuildStream builds
on top of GNOME OS. It is a sibling of `tuna-os/tromso` (KDE) and
`tuna-os/brussels` (XFCE). The default branch is `bst`.
[README.md](README.md) explains the design. Issue #22 lists what is missing.

## Layout

| Path | Content |
|---|---|
| `elements/oci/athens.bst` | The image: `oci/layers/athens.bst` on the GNOME OS image |
| `elements/stacks/pantheon.bst` | What the desktop contains |
| `elements/desktop/`, `elements/deps/` | Pantheon and the libraries it needs |
| `elements/*.bst` junctions, `patches/` | freedesktop-sdk and gnome-build-meta, as Dakota pins them |
| `files/branding/generated/` | Rendered from tunaOS `tunaos.toml`. Never edit it |
| `mkosi.*` | The older disk image. CI does not build it |

## Commands

```bash
python3 -m pip install -r tests/requirements.txt       # once, in a venv
python3 -m unittest discover -s tests -p 'test_*.py'   # contract tests
just bst show oci/athens.bst                           # resolve the graph
gh actions-lock && gh actions-lock --verify            # after a workflow edit
scripts/render-branding.sh                             # after a move of branding/tunaos.pin
gh workflow run build-multirunner.yml --ref bst        # build in CI
```

Do not build the image on a laptop or on a shared host. A full build takes
hours and CI has the caches.

## Rules

- **Follow Dakota.** Junction refs, options and patches are those of
  projectbluefin/dakota, so that its cache has the elements. `follow-dakota.yml`
  moves them. Do not move them by hand. Athens' own gnome-build-meta patches
  start at 0100.
- **A new alignment cause is a fault to fix.** Add it to
  `.github/dakota-alignment-allow.txt` only when Athens needs the difference,
  with the reason.
- **Use gnome-build-meta's element** when it has one. A local copy needs a
  reason in the element.
- **The later file wins in the image.** The layer's files replace those of the
  GNOME OS parent. The parent brings GDM and a passwordless sudo rule for test
  VMs, so check what it ships before you add a service or a rule.
- **Never delete a file of the parent in the layer.** Empty it instead: a
  whiteout there broke `podman pull` for Brussels.
- **One bst-ci commit.** The workflows, `bst_ci_commit` in the `Justfile` and
  `scripts/cas-restore-stream.sh` name the same tuna-os/bst-ci commit. Move
  all of them together.
- **Pin everything:** images by digest, workflows by commit.

## Publishing

- Only a run on `bst` pushes, and only to testing tags. `latest`, `stable` and
  the website chooser are decisions for the owner.
- Only the job `secure_boot_sign` may read the Secure Boot key, and it runs no
  code of this repository (`tests/test_secure_boot_environment.py`).
- `just lint` runs `scripts/check-image-access.sh`: no stored password, no
  passwordless sudo, no autologin. Never relax it to get a build through.
- Builds run on GitHub's runners. AWS (`runner=runs-on`) needs tuna-os/ci
  decision 0004 to allow it first.
- Say that an image works only with a run id and a digest.
