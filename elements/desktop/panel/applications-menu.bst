kind: meson

sources:
- kind: git_repo
  url: github:elementary/applications-menu
  track: main
  ref: 8.0.4-23-gcd14bd318e57620972e7bede719dc926337b1019

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

runtime-depends:
- freedesktop-sdk.bst:components/librsvg.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- freedesktop-sdk.bst:components/glib.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/json-glib.bst
- gnome-build-meta.bst:sdk/libnotify.bst
- deps/granite-7.bst
- desktop/panel/wingpanel.bst
- desktop/settings/switchboard.bst
- deps/libzeitgeist.bst
