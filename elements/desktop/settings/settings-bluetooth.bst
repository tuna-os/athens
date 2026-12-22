kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-bluetooth.git
  track: main
  ref: 8.0.2-49-g7efa18b301aa9c8f27b0437aa9e8b714601c6856

build-depends:
  - freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
  - freedesktop-sdk.bst:components/vala.bst

runtime-depends:
  - desktop/settings/bluetooth-daemon.bst

depends:
  - freedesktop-sdk.bst:components/systemd.bst
  - desktop/settings/switchboard.bst
  - gnome-build-meta.bst:core/gnome-settings-daemon.bst
  - gnome-build-meta.bst:sdk/libadwaita.bst
  - gnome-build-meta.bst:sdk/gtk.bst
  - deps/granite-7.bst