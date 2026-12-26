kind: meson

sources:
- kind: git_repo
  url: github:elementary/portals.git
  track: main
  ref: 9.0.0-0-gfeebeab40e13c9d3f23c20ec0750ebf6a0ba6b7e

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:core-deps/vte.bst
- freedesktop-sdk.bst:components/systemd.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/accountsservice.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- deps/pantheon-wayland.bst
- deps/granite-7.bst
