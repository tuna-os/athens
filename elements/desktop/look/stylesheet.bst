kind: meson

sources:
- kind: git_repo
  url: github:elementary/stylesheet.git
  track: main
  ref: 8.2.2-48-gc77370990ffa85fc7fe3e37463c9533b1d9176bf

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/sassc.bst
