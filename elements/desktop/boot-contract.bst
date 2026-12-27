kind: manual
description: >-
  The desktop contract that the boot gate reads from the console
  (.github/workflows/build-multirunner.yml, tunaOS scripts/corral-boot-gate.sh).
  The unit runs only with the kernel argument tunaos.e2e.

sources:
- kind: local
  path: files/boot-contract

# Shell and coreutils for install-commands; runtime-minimal carries no
# shell since freedesktop-sdk 26.08.
build-depends:
- core/sandbox-tools.bst

depends:
- freedesktop-sdk.bst:public-stacks/runtime-minimal.bst

variables:
  strip-binaries: ''

config:
  install-commands:
  - install -Dm755 athens-boot-contract '%{install-root}%{libexecdir}/athens/boot-contract'
  - install -Dm644 athens-boot-contract.service '%{install-root}%{indep-libdir}/systemd/system/athens-boot-contract.service'
  - '%{install-extra}'
  - |
    # Enable the unit for graphical.target, and by preset for `systemctl preset-all`
    install -d '%{install-root}%{indep-libdir}/systemd/system/graphical.target.wants'
    ln -sf ../athens-boot-contract.service \
      '%{install-root}%{indep-libdir}/systemd/system/graphical.target.wants/athens-boot-contract.service'
    install -Dm644 athens-boot-contract.preset \
      '%{install-root}%{indep-libdir}/systemd/system-preset/10-athens-boot-contract.preset'
