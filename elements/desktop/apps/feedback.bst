kind: meson

sources:
- kind: git_repo
  url: github:elementary/feedback.git
  track: main
  ref: 8.1.1-41-g397d6327a56df362ca9ee2049bc2ec4ac2bd2958

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- deps/appstream-vapi.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- deps/granite-9.bst
