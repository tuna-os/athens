kind: meson

sources:
- kind: git_repo
  url: github:elementary/quick-settings
  track: main
  ref: 1.4.0-25-g24a5608e2eeef71daaa2942f61725fa0811b38e1

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/accountsservice.bst
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- gnome-build-meta.bst:sdk/libportal.bst
- freedesktop-sdk.bst:components/gsettings-desktop-schemas.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- deps/granite-7.bst
- deps/packagekit-glib2.bst
- desktop/panel/wingpanel.bst
