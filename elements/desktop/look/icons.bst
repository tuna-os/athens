kind: meson

sources:
- kind: git_repo
  url: github:elementary/icons.git
  track: main
  ref: 9.0.0-54-g809bc78199dfc7a7d73c1d6611d2294276592bf7

runtime-depends:
- freedesktop-sdk.bst:components/gdk-pixbuf.bst

depends:
- freedesktop-sdk.bst:components/librsvg.bst

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- deps/xcursorgen.bst
