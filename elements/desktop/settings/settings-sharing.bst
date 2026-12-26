kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-sharing.git
  track: main
  ref: 8.0.3-19-g3e385ba062c314ef95dcb2a87d9270cffcc51aaa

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
