kind: meson

sources:
- kind: git_repo
  url: github:elementary/session-settings.git
  track: main
  ref: 9.1.0-4-g4c715af80dc01ff6f88b8ee97d6b999692f768af

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
