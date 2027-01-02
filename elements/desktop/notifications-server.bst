kind: meson

sources:
- kind: git_repo
  url: github:elementary/notifications.git
  track: main
  ref: 9.0.0-1-gdf7c6da8a28d262ab20c80a1460ee770e2270144

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- gnome-build-meta.bst:core-deps/libcanberra.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- deps/granite-7.bst
