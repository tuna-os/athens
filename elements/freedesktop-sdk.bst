kind: junction

# Ref, options, patch queue and overrides match projectbluefin/dakota, so
# that junction elements get Dakota's cache keys and come from
# cache.projectbluefin.io (tuna-os/bst-ci#142). follow-dakota.yml keeps the
# ref and the patch queue the same as Dakota's. The differences from Dakota
# are listed in .github/dakota-alignment-allow.txt.

sources:
- kind: git_repo
  url: gitlab:freedesktop-sdk/freedesktop-sdk.git
  track: freedesktop-sdk-26.08*
  ref: freedesktop-sdk-26.08.6-0-gc5c56bafc5ffd18a979e91622533d0b6bc1b9406
# Dakota's own patch queue. follow-dakota.yml keeps it the same as Dakota's.
# Athens adds no freedesktop-sdk patches.
- kind: patch_queue
  path: patches/freedesktop-sdk-dakota

config:
  options:
    target_arch: '%{arch}'
    x86_64_v3: false
    (?):
    - arch == 'x86_64' and x86_64_v3:
        x86_64_v3: true
    - arch == 'x86_64':
        bootstrap_build_arch: 'x86_64'
    - arch == 'aarch64':
        bootstrap_build_arch: 'aarch64'
    - arch == "ppc64le":
        bootstrap_build_arch: "ppc64le"
    - arch == "riscv64":
        bootstrap_build_arch: "x86_64"

  overrides:
    components/at-spi2-core.bst: gnome-build-meta.bst:sdk/at-spi2-core.bst
    components/cairo.bst: gnome-build-meta.bst:sdk/cairo.bst
    components/fcitx5-gtk.bst: gnome-build-meta.bst:sdk/fcitx5-gtk.bst
    components/gcab.bst: gnome-build-meta.bst:sdk/gcab.bst
    components/gdk-pixbuf.bst: gnome-build-meta.bst:sdk/gdk-pixbuf.bst
    components/glib-networking.bst: gnome-build-meta.bst:sdk/glib-networking.bst
    components/glib.bst: gnome-build-meta.bst:sdk/glib.bst
    components/glycin.bst: gnome-build-meta.bst:sdk/glycin.bst
    components/gobject-introspection.bst: gnome-build-meta.bst:sdk/gobject-introspection.bst
    components/python3-gi-docgen.bst: gnome-build-meta.bst:sdk/gi-docgen.bst
    components/graphene.bst: gnome-build-meta.bst:sdk/graphene.bst
    components/gsettings-desktop-schemas.bst: gnome-build-meta.bst:sdk/gsettings-desktop-schemas.bst
    components/gtk3.bst: gnome-build-meta.bst:sdk/gtk+-3.bst
    components/krb5.bst: gnome-build-meta.bst:sdk/krb5.bst
    components/libibus.bst: gnome-build-meta.bst:sdk/libibus.bst
    components/json-glib.bst: gnome-build-meta.bst:sdk/json-glib.bst
    components/libglycin.bst: gnome-build-meta.bst:sdk/libglycin.bst
    components/libnotify.bst: gnome-build-meta.bst:sdk/libnotify.bst
    components/librsvg.bst: gnome-build-meta.bst:sdk/librsvg.bst
    components/libsoup.bst: gnome-build-meta.bst:sdk/libsoup.bst
    components/pango.bst: gnome-build-meta.bst:sdk/pango.bst
    components/pygobject.bst: gnome-build-meta.bst:sdk/pygobject.bst
    components/vala.bst: gnome-build-meta.bst:sdk/vala.bst
    components/libsecret.bst: gnome-build-meta.bst:sdk/libsecret.bst

    # While freedesktop-sdk provides a zenity element, it's the
    # gtk3 version which we don't want, and we also override it
    # to a void element to avoid zenity ending up in our Runtime.
    # However mutter depends on zenity when building the tests,
    # so we will add it to core-deps, oci images and gnomeos but
    # not the Flatpak runtime, as its easy to bundle when needed.
    components/zenity.bst: gnome-build-meta.bst:void/zenity.bst

    # Athens keeps GNOME's module certificate element. Dakota's embeds the
    # Dakota Secure Boot certificate in the kernel keyring, and Athens must
    # not trust Dakota's key. GNOME's element takes its key from the
    # gnome-build-meta patch 0100 (snakeoil by default).
    components/linux-module-cert.bst: gnome-build-meta.bst:gnomeos/linux-module-cert.bst
    components/_private/systemd-base.bst: gnome-build-meta.bst:core-deps/systemd-base.bst
    components/systemd.bst: gnome-build-meta.bst:core-deps/systemd.bst
    components/systemd-ukify.bst: gnome-build-meta.bst:core-deps/systemd-ukify.bst
    components/systemd-libs.bst: gnome-build-meta.bst:core-deps/systemd-libs.bst

    # swick has signed up for dealing with all the issues from building these from git
    components/_private/xdg-desktop-portal-base.bst: gnome-build-meta.bst:core-deps/xdg-desktop-portal-base.bst
    components/xdg-desktop-portal.bst: gnome-build-meta.bst:core-deps/xdg-desktop-portal.bst
    components/flatpak.bst: gnome-build-meta.bst:core-deps/flatpak.bst

    # gnome-calendar still requires libical 3.x. Nothing in the flatpak runtimes depends
    # on it, so this can be reverted in a stable branch
    components/libical.bst: gnome-build-meta.bst:core-deps/libical3.bst

    # Dakota selects its own kernel recipe (core/linux-fdsdk.bst) here.
    # Athens builds freedesktop-sdk's components/linux.bst: the kernel
    # build depends on the module certificate above, so it cannot share
    # Dakota's artifacts anyway.

    vm/mesa-default.bst: core/mesa-default.bst

    # Apple Silicon (docs/aurora.md).
    (?):
    - aurora == true:
        components/linux.bst: aurora/linux.bst
        vm/mesa-default.bst: aurora/mesa-default.bst
