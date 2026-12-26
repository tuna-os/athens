kind: meson

sources:
- kind: git_repo
  url: github:elementary/panel-bluetooth.git
  track: main
  ref: 8.0.0-60-gc009a9817dc4371d21cde1016cf6c836252cf2ab

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

runtime-depends:
- desktop/settings/bluetooth-daemon.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- desktop/panel/wingpanel.bst
- deps/granite-7.bst
