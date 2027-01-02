kind: meson

sources:
- kind: git_repo
  url: github:elementary/shortcut-overlay.git
  track: main
  ref: 8.1.0-85-g22a32694ea4be7a170f3842a3f3f0b2b2e73abc3

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- gnome-build-meta.bst:sdk/libgee.bst
- deps/pantheon-wayland.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- freedesktop-sdk.bst:components/sqlite.bst
- deps/granite-9.bst
