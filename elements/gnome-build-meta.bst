kind: junction

# Ref, options and the patch queue match projectbluefin/dakota, so that
# junction elements get Dakota's cache keys and come from
# cache.projectbluefin.io (tuna-os/bst-ci#142). follow-dakota.yml keeps the
# ref and Dakota's patches the same as Dakota's. Athens' own patches are
# numbered 0100 and up, and the sync keeps them. The differences from Dakota
# are listed in .github/dakota-alignment-allow.txt.
sources:
- kind: git_repo
  url: gnome:gnome-build-meta.git
  track: gnome-51
  ref: 51.2-2-g8e34f984977d9dc8843b407649ea6dcc8b881c3c
- kind: patch_queue
  path: patches/gnome-build-meta

config:
  options:
    arch: '%{arch}'
    x86_64_v3: false
    # Same as Dakota: compile in each element's own sandbox.
    recc: passthrough
    (?):
    - arch == 'x86_64' and x86_64_v3:
        x86_64_v3: true

  overrides:
    # This along with the patches is required and has to match what gnome-build-meta is using
    freedesktop-sdk.bst: freedesktop-sdk.bst

    # Dakota's bootc element (v1.17.5). It has the v1.16.8 fix for the
    # `bootc switch` deadlock (brussels#353).
    gnomeos-deps/bootc.bst: gnomeos-deps/bootc.bst

    # Install dnsmasq under %{prefix}; Dakota's element, see it for the exit condition
    freedesktop-sdk-extra.bst:components/dnsmasq.bst: core/dnsmasq.bst

    # Pantheon needs the portals that GNOME builds off; see the element.
    core-deps/xdg-desktop-portal-gtk.bst: deps/xdg-desktop-portal-gtk.bst

    # Not taken from Dakota: its Plymouth theme and os-release are Bluefin
    # branding, and its kernel modules use Dakota's Secure Boot key.

    plugins/buildstream-plugins.bst: plugins/buildstream-plugins.bst
    plugins/buildstream-plugins-community.bst: plugins/buildstream-plugins-community.bst

    # Apple Silicon (docs/aurora.md).
    (?):
    - aurora == true:
        oci/initramfs/deps.bst: aurora/initramfs-deps.bst
        gnomeos/initramfs/signed-modules.bst: aurora/unsigned-modules.bst
