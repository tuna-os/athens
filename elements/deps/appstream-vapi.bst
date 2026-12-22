# The Vala bindings (appstream.vapi) for freedesktop-sdk's appstream.
#
# AppCenter, Feedback and System Settings are written in Vala and need
# appstream.vapi. freedesktop-sdk builds appstream without it. Athens used
# to override components/appstream.bst with its own build, but that gave
# flatpak and about 60 other junction elements keys that Dakota's cache
# does not have. This element builds the same appstream source with
# -Dvapi=true and installs only the binding files. The library itself still
# comes from freedesktop-sdk.bst:components/appstream.bst.
kind: meson

(@):
- freedesktop-sdk.bst:elements/include/appstream-source.yml

build-depends:
- freedesktop-sdk.bst:public-stacks/buildsystem-meson.bst
- freedesktop-sdk.bst:bootstrap/sed.bst
- freedesktop-sdk.bst:components/gperf.bst
- freedesktop-sdk.bst:components/itstool.bst
- freedesktop-sdk.bst:components/vala.bst
- freedesktop-sdk.bst:components/systemd-libs.bst

depends:
- freedesktop-sdk.bst:components/appstream.bst

variables:
  meson-local: >-
    -Dstemming=false
    -Dcompose=false
    -Ddocs=false
    -Dapidocs=false
    -Dman=false
    -Dblake3-support=false
    -Dgir=true
    -Dvapi=true

config:
  install-commands:
    (>):
    - |
      vapidir="%{install-root}%{datadir}/vala/vapi"
      mv "$vapidir" "%{build-root}/vapi-only"
      # The install root is a mount point: empty it, do not remove it.
      find "%{install-root}" -mindepth 1 -delete
      mkdir -p "$(dirname "$vapidir")"
      mv "%{build-root}/vapi-only" "$vapidir"
      ls "$vapidir"/appstream.vapi
