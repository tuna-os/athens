kind: meson

sources:
- kind: git_repo
  url: github:elementary/onboarding.git
  track: main
  ref: 8.1.0-29-gf43e30dbde6223a9d91f4a337213b83078d476fb

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- deps/pantheon-wayland.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- deps/granite-9.bst
