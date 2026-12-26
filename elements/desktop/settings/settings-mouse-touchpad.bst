kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-mouse-touchpad.git
  track: main
  ref: 9.0.0-0-g00fdf0505526c1e8d9534fd00fa9366717ab3a52

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
