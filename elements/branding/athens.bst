kind: manual
description: >-
  Original Athens identity artwork by TunaOS: icon, wordmark, and wallpaper
  asset. It is separate from Elementary OS artwork.

sources:
- kind: local
  path: branding/athens

# Shell and coreutils for install-commands; runtime-minimal carries no
# shell since freedesktop-sdk 26.08.
build-depends:
- core/sandbox-tools.bst

depends:
- gnome-build-meta.bst:freedesktop-sdk.bst:public-stacks/runtime-minimal.bst

config:
  install-commands:
  - install -Dm644 athens-logo.svg '%{install-root}%{datadir}/icons/hicolor/scalable/apps/athens-logo.svg'
  - install -Dm644 athens-wordmark.svg '%{install-root}%{datadir}/tunaos/branding/athens-wordmark.svg'
  - install -Dm644 athens-wallpaper.svg '%{install-root}%{datadir}/tunaos/branding/athens-wallpaper.svg'
  - install -Dm644 athens-wallpaper.png '%{install-root}%{datadir}/backgrounds/TunaOS/Athens/athens-wallpaper.png'
  # TunaOS fastfetch branding, the layout the bootc images generate in
  # tuna-os/tunaOS build_scripts/90-image-info.sh (and tuna-os/ohio ships for
  # its BuildStream image): Athens' name as a two-tone lettermark, read from
  # /etc/xdg after the user's own ~/.config/fastfetch, so no alias passes
  # --config. The lettermark was rendered with tunaOS scripts/branding/
  # make-fastfetch-logos.py's renderer (pyfiglet 1.0.4, ANSI Shadow).
  # fastfetch itself is deps/fastfetch.bst.
  - install -Dm644 athens-fastfetch.txt '%{install-root}%{datadir}/tunaos/fastfetch/athens.txt'
  - install -Dm644 fastfetch.jsonc '%{install-root}%{sysconfdir}/xdg/fastfetch/config.jsonc'
  - install -Dm644 tunaos-fastfetch.sh '%{install-root}%{sysconfdir}/profile.d/tunaos-fastfetch.sh'
  - install -Dm644 tunaos-fastfetch.fish '%{install-root}%{datadir}/fish/vendor_conf.d/tunaos-fastfetch.fish'
  - '%{install-extra}'

variables:
  strip-binaries: ''
