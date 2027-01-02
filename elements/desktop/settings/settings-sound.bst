kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-sound.git
  track: main
  ref: 8.0.3-30-gc99a5504a02d396c2471fe82585416d7ce560d98

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- gnome-build-meta.bst:sdk/libgee.bst
- desktop/settings/switchboard.bst
- freedesktop-sdk.bst:components/libpulse.bst
- gnome-build-meta.bst:core-deps/libcanberra.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- deps/libgexiv14.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
