kind: manual
description: >-
  Athens' os-release. The branding keys (NAME, PRETTY_NAME, ID, VARIANT, the
  URLs, LOGO, ANSI_COLOR, CPE_NAME, DEFAULT_HOSTNAME) are tunaos.toml's,
  rendered by scripts/render-branding.sh into files/branding/generated/.
  This element adds only the technical keys.

sources:
- kind: local
  path: files/branding/generated/os-release

build-depends:
- freedesktop-sdk.bst:public-stacks/runtime-gnu.bst

# Staged after GNOME OS's os-release, whose two files this one replaces.
depends:
- gnome-build-meta.bst:oci/integration/os-release.bst

public:
  bst:
    overlap-whitelist:
    - "%{sysconfdir}/os-release"
    - "%{indep-libdir}/os-release"

variables:
  strip-binaries: ""

config:
  build-commands:
    - mkdir -p %{install-root}%{indep-libdir}/ %{install-root}%{sysconfdir}/
    - |
      {
        cat os-release
        echo 'VERSION="athens.%{freedesktop-sdk-flatpak-branch}"'
        echo 'VERSION_ID="athens.%{freedesktop-sdk-flatpak-branch}"'
        echo 'ID_LIKE="org.freedesktop.platform"'
      } >"%{install-root}%{indep-libdir}/os-release"
      ln -sf ../usr/lib/os-release %{install-root}%{sysconfdir}/os-release
