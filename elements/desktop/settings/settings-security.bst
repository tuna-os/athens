kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-security-privacy
  track: main
  ref: 8.0.3-4-g14c3499f6ec92216625f68e8f111e8026e2e00dd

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
