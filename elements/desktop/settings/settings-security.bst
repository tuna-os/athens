kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-security-privacy
  track: main
  ref: 8.0.3-0-g503bc5702d54d2531fac44fbb60bac134f3ffac9

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/polkit-gobject.bst
- deps/libzeitgeist.bst

depends:
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
