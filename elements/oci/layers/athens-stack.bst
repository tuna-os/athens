kind: stack
description: Athens Pantheon desktop layered on the GNOME OS runtime

depends:
  # Pantheon desktop and shared desktop applications, without the disk image's
  # generic base-system stack (GNOME OS provides the base runtime).
  - stacks/pantheon.bst
  # Athens multimedia additions.
  - stacks/codecs.bst
  # GNOME OS provides the bootc-compatible base runtime.
  - gnome-build-meta.bst:oci/gnomeos/stack.bst
  # What the boot gate reads from the console.
  - desktop/boot-contract.bst
  # Branding from tunaos.toml (scripts/render-branding.sh). Last, so the
  # os-release, /etc/issue, fastfetch and plymouthd.defaults here replace
  # GNOME OS's in the layer.
  - os-release.bst
  - branding/athens.bst

(?):
# Apple Silicon: firmware handoff and the Stage 2 boot chain.
- aurora == true:
    depends:
      (>):
      - aurora/system.bst
