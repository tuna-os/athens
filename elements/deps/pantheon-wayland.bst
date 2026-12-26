# Dummy package only
kind: meson

sources:
- kind: git_repo
  url: github:elementary/pantheon-wayland.git
  track: main
  ref: 9.0.0-0-g07aba22def28f9fa9d1d862fd7b06976b130d722

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/wayland.bst
- gnome-build-meta.bst:sdk/gtk.bst
