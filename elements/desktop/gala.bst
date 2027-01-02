kind: meson

sources:
- kind: git_repo
  url: github:elementary/gala.git
  track: main
  ref: 9.0.0-1-g44b628c1772b0ba4c8d41487a76c8f1daece0228

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- gnome-build-meta.bst:core/sysprof-app.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst

runtime-depends:
- gnome-build-meta.bst:core/gnome-session.bst
- desktop/portals.bst
- freedesktop-sdk.bst:components/xdg-desktop-portal.bst
- deps/xdg-desktop-portal-gtk.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/systemd.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/sqlite.bst
- gnome-build-meta.bst:sdk/gtk.bst
- freedesktop-sdk.bst:components/gtk3.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- gnome-build-meta.bst:sdk/libgee.bst
- gnome-build-meta.bst:core/gnome-desktop.bst
- gnome-build-meta.bst:core/mutter.bst
- gnome-build-meta.bst:core-deps/libhandy.bst
- deps/granite-6.bst
- deps/granite-7.bst
