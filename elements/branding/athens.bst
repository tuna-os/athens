kind: manual
description: >-
  Athens' branding. The brand comes from tunaos.toml ([[sibling_images]]
  athens, [project], [defaults.branding]): scripts/render-branding.sh renders
  files/branding/generated/rootfs/ (fastfetch and its lettermark, /etc/issue,
  the project logo under os-release LOGO, plymouthd.defaults and the splash it
  names, identity.env, and the runtime branding check with its boot unit)
  with tunaOS's scripts/branding/render-sibling-branding.py at the commit in
  branding/tunaos.pin. The original Athens artwork by TunaOS (icon, wordmark,
  wallpaper), separate from Elementary OS artwork, is drawn, so it stays in
  branding/athens/; the Athens icon is installed over the logo's icon names.

sources:
- kind: local
  path: files/branding/generated/rootfs
  directory: generated
- kind: local
  path: branding/athens
  directory: art

# Shell and coreutils for install-commands; runtime-minimal carries no
# shell since freedesktop-sdk 26.08.
build-depends:
- core/sandbox-tools.bst

depends:
- gnome-build-meta.bst:freedesktop-sdk.bst:public-stacks/runtime-minimal.bst
# The GNOME OS elements whose files the branding replaces. As runtime
# dependencies they are staged first; the files are in overlap-whitelist.
- gnome-build-meta.bst:gnomeos-deps/plymouth-gnome-theme.bst
- gnome-build-meta.bst:core-deps/plymouth.bst
- gnome-build-meta.bst:oci/integration/os-release.bst

config:
  install-commands:
  - cp -a generated/. '%{install-root}/'
  - install -Dm644 art/athens-logo.svg '%{install-root}%{datadir}/icons/hicolor/scalable/apps/athens-logo.svg'
  # os-release LOGO is the project id (tunaos.toml); Athens shows its own icon
  # under that name, as Ohio does with its mark.
  - |
    for logo in "%{install-root}%{datadir}"/pixmaps/*.svg "%{install-root}%{datadir}"/icons/hicolor/scalable/apps/*.svg; do
      [ "$(basename "$logo")" = athens-logo.svg ] || install -m644 art/athens-logo.svg "$logo"
    done
  - install -Dm644 art/athens-wordmark.svg '%{install-root}%{datadir}/tunaos/branding/athens-wordmark.svg'
  - install -Dm644 art/athens-wallpaper.svg '%{install-root}%{datadir}/tunaos/branding/athens-wallpaper.svg'
  - install -Dm644 art/athens-wallpaper.png '%{install-root}%{datadir}/backgrounds/TunaOS/Athens/athens-wallpaper.png'
  - '%{install-extra}'

variables:
  strip-binaries: ''

public:
  bst:
    overlap-whitelist:
    - '%{datadir}/plymouth/plymouthd.defaults'
    - '%{sysconfdir}/issue'
    split-rules:
      runtime:
        (>):
        - '%{sysconfdir}/**'
        - '%{datadir}/**'
        - '%{libexecdir}/**'
        - '%{indep-libdir}/systemd/**'
