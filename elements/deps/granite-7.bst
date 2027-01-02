kind: meson

sources:
- kind: git_repo
  url: github:elementary/granite.git
  track: granite-7
  ref: 7.9.0-0-g8dc2b718f4c8ee7aec87c69a66bc68c3faf820e2

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/sassc.bst
- gnome-build-meta.bst:core-deps/libshumate.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libgee.bst
