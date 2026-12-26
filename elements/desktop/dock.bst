kind: meson

sources:
- kind: git_repo
  url: github:elementary/dock.git
  track: main
  ref: 8.3.3-40-g5673a4426444204e7316966d6effac936131f399

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

runtime-depends:
- freedesktop-sdk.bst:components/librsvg.bst
- freedesktop-sdk.bst:components/gdk-pixbuf.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/wayland.bst
- gnome-build-meta.bst:sdk/gtk.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:core/gnome-desktop.bst
- deps/granite-7.bst
