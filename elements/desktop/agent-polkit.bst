kind: meson

sources:
- kind: git_repo
  url: github:elementary/pantheon-agent-polkit.git
  track: main
  ref: 8.1.0-22-gb8f4abb73eedf6a0167ebcc3eca738a1d2852925

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- deps/granite-7.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- deps/pantheon-wayland.bst
- freedesktop-sdk.bst:components/systemd.bst
- freedesktop-sdk.bst:components/polkit.bst
- freedesktop-sdk.bst:components/polkit-gobject.bst
- gnome-build-meta.bst:sdk/gcr.bst
