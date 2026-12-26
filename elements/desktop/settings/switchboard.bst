kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings.git
  track: main
  ref: 9.0.0-0-g5ee064b6ca78323317b209d1891aa549f5460f79

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libgee.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/sassc.bst
- deps/granite-7.bst
