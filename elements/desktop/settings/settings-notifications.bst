kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-notifications.git
  track: main
  ref: 8.0.1-20-ga71531c7ed0e8c323ffcaa966ab0383376cb48eb

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
