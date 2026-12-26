kind: meson

sources:
- kind: git_repo
  url: github:elementary/monitor.git
  track: main
  ref: 8.0.1-186-g2e05fe4bbaf3ff1cc6500cae140b4876ba28b311

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/pkg-config.bst
- freedesktop-sdk.bst:components/gettext.bst
- freedesktop-sdk.bst:components/vala.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/sassc.bst
- freedesktop-sdk.bst:components/libsoup.bst
- gnome-build-meta.bst:core-deps/libgtop.bst
- gnome-build-meta.bst:sdk/libportal.bst
- freedesktop-sdk.bst:components/json-glib.bst
- freedesktop-sdk.bst:components/libxml2.bst
- gnome-build-meta.bst:core-deps/udisks2.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
- freedesktop-sdk.bst:components/systemd.bst
- freedesktop-sdk.bst:components/glib.bst
- freedesktop-sdk.bst:components/flatpak.bst
- freedesktop-sdk.bst:components/pciutils.bst
- deps/liblivechart.bst
- gnome-build-meta.bst:sdk/gtk.bst
- gnome-build-meta.bst:sdk/libadwaita.bst
- freedesktop-sdk.bst:components/dbus.bst
- freedesktop-sdk.bst:components/desktop-file-utils.bst
- deps/granite-7.bst
- deps/granite-6.bst

# Keep nvidia support off for now
variables:
  meson-local: >-
    -Dnvidia=disabled
