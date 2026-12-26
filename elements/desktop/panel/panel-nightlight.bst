kind: meson

sources:
- kind: git_repo
  url: github:elementary/panel-nightlight.git
  track: main
  ref: 2.1.3-88-g13c1e311fe0d9b3aa47a68ff3d282c914201f004

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- desktop/panel/wingpanel.bst
- deps/granite-7.bst
