kind: meson

sources:
- kind: git_repo
  url: github:elementary/bluetooth-daemon.git
  track: main
  ref: 8.0.0-0-gb08a820e9b0cb44492da6e8a876ea922f295898c

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
