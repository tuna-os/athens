# Apple Silicon (Aurora Silicon)

`-o arch aarch64 -o aurora true` builds for Apple Silicon Macs with the
[Aurora Silicon](https://github.com/aurora-silicon) kernel, Mesa, aura, U-Boot
and firmware handoff. The option defaults to off, and other builds have the same
element keys as without it. No workflow publishes an Aurora image.

```sh
BST_FLAGS="-o arch aarch64 -o aurora true" just bst build oci/athens.bst
```

`elements/aurora/`, `files/aurora/` and `patches/aurora/` come from
[tuna-os/ohio](https://github.com/tuna-os/ohio) at
`287c2c99f3e03a04c24b4140b784a71773c9550f` (tuna-os/ohio#389). Its
`docs/aurora.md` describes the elements, how to install and update the boot
chain, and the source pins that have to move together.

## How this repository uses them

The kernel replaces `components/linux.bst`. `vm/mesa-default.bst` is overridden with `aurora/mesa-default.bst`.

gnome-build-meta's `oci/initramfs/deps.bst` is overridden with
`aurora/initramfs-deps.bst`, and its `signed-modules.bst` with
`aurora/unsigned-modules.bst`: this kernel does not trust that signing key.

`aurora/system.bst` (firmware handoff and boot chain) is added to the image's
package stack.

## Not proven

GitHub Actions is disabled on this repository, so `aurora.yml` does not run;
none of these elements has been built here.

Nothing here has booted on a Mac.

## Full image

`.github/workflows/aurora-image.yml` builds the whole image on arm64 and runs
`scripts/check-aurora-image.py` on it (kernel, Mesa driver, boot chain,
firmware handoff, initramfs). It publishes no image; it saves BuildStream
artifacts to GHCR so that a re-run resumes. Actions is disabled here, so it has never run.
