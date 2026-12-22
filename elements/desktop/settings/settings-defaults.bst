kind: meson

sources:
- kind: git_repo
  url: github:elementary/default-settings.git
  track: main
  ref: 8.1.1-8-g915d1a0b63865ce3f0d44a68318d55ef9ca90fe6

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst
- gnome-build-meta.bst:freedesktop-sdk-extra.bst:components/accountsservice.bst

depends:
- freedesktop-sdk.bst:components/libcupsfilters.bst
- freedesktop-sdk.bst:components/systemd.bst
- freedesktop-sdk.bst:components/dbus.bst
- freedesktop-sdk.bst:components/polkit-gobject.bst

# The Athens wallpaper (branding/athens.bst) is the default of a Pantheon
# session, in light and dark style.
variables:
  athens-wallpaper: /usr/share/backgrounds/TunaOS/Athens/athens-wallpaper.png
  meson-local: >-
    -Ddefault-wallpaper=%{athens-wallpaper}
    -Ddefault-wallpaper-dark=%{athens-wallpaper}

public:
  bst:
    overlap-whitelist:
      - /usr/share/cups/data/default-testpage.pdf
