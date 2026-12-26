kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-network.git
  track: main
  ref: 8.2.0-37-gd76883b4f394bf5d444f1bd34c69a1aa138851bb

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

runtime-depends:
- desktop/network/nm-connection-editor.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core-deps/libnma.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
