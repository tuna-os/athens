kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-desktop.git
  track: main
  ref: 9.0.0-0-g47e87238f087342cdf9b422c7d4fd9ca6d567737

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

runtime-depends:
- deps/tumbler.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- gnome-build-meta.bst:sdk/libgee.bst
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- deps/libgexiv14.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
