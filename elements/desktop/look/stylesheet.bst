kind: meson

sources:
- kind: git_repo
  url: github:elementary/stylesheet.git
  track: main
  ref: 8.2.2-47-gd46c5c6ed083094b5ca4b084733094ffb81634c1

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/sassc.bst
