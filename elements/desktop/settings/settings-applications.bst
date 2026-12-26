kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-applications.git
  track: main
  ref: 8.3.1-0-gacac1554a6df04c01681a2ac5d482cc0fe1e7feb

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- freedesktop-sdk.bst:components/flatpak.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
