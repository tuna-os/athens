kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-keyboard.git
  track: main
  ref: 9.1.0-0-g76cb85532d380038ebe10996b8fd54610c68f9a7

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst
- deps/libxklavier.bst
- freedesktop-sdk.bst:components/libxml2.bst
- freedesktop-sdk.bst:components/dbus.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
