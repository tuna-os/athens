kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-system
  track: main
  ref: 8.2.3-22-g02290836b8a169e9223d5390157d1d6d6b247f84

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/gobject-introspection.bst
- deps/appstream-vapi.bst

depends:
- gnome-build-meta.bst:core-deps/fwupd.bst
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- gnome-build-meta.bst:sdk/gtk.bst
- freedesktop-sdk.bst:components/vala.bst
- gnome-build-meta.bst:core-deps/udisks2.bst
- freedesktop-sdk.bst:components/polkit-gobject.bst
- gnome-build-meta.bst:core-deps/libgtop.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- gnome-build-meta.bst:sdk/libsoup.bst
- desktop/settings/switchboard.bst
- deps/packagekit-glib2.bst
- deps/granite-7.bst
