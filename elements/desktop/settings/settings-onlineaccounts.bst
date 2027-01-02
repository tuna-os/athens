kind: meson

sources:
- kind: git_repo
  url: github:elementary/settings-onlineaccounts.git
  track: main
  ref: 8.0.2-44-g438ed76478a392093b6e5777883b6faaca8a32df

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:components/vala.bst

depends:
- freedesktop-sdk.bst:components/systemd.bst
- desktop/settings/switchboard.bst
- gnome-build-meta.bst:core-deps/evolution-data-server.bst
- gnome-build-meta.bst:core/gnome-settings-daemon.bst
- gnome-build-meta.bst:sdk/gtk.bst
- deps/granite-7.bst
