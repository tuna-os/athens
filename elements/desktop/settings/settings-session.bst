kind: meson

sources:
- kind: git_repo
  url: github:elementary/session-settings.git
  track: main
  ref: 9.1.0-7-ge3adf0f8e29cad6b541ea44b2b2d0cfcc21d9f77

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
