kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-useraccounts.git
  track: main
  ref: 9.0.0-1-gf8d8d8c9dfb668e23f22aec80c0b25f199ed325f

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/accountsservice.bst
- gnome-build-meta.bst:core/gnome-desktop.bst
- freedesktop-sdk.bst:components/polkit-gobject.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- freedesktop-sdk.bst:components/pwquality.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
