kind: meson

sources:
- kind: git_repo
  url: github:elementary/initial-setup.git
  track: main
  ref: 8.0.1-37-g48bc641ab46464e98669c626e2a3bbbfe59a2060
build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst
- gnome-build-meta.bst:sdk/json-glib.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/accountsservice.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- deps/granite-7.bst
- gnome-build-meta.bst:sdk/gtk.bst
- freedesktop-sdk.bst:components/libxkbcommon.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- deps/pantheon-wayland.bst
