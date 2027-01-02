kind: meson

sources:
- kind: git_repo
  url: github:elementary/panel-network
  track: main
  ref: 8.0.1-65-gec0aea42b751288980cee3ac423cfe26df834e74

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- gnome-build-meta.bst:core-deps/libnma.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- desktop/panel/wingpanel.bst
- deps/granite-7.bst
- desktop/panel/wingpanel.bst
