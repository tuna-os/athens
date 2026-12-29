kind: script
description: |
  Athens OCI image — Pantheon desktop layered on the GNOME OS bootc base.

build-depends:
  - gnome-build-meta.bst:freedesktop-sdk.bst:components/fakecap.bst
  - gnome-build-meta.bst:freedesktop-sdk.bst:components/oci-builder.bst
  - freedesktop-sdk.bst:components/glib.bst
  - gnome-build-meta.bst:core-deps/dconf.bst
  - gnome-build-meta.bst:freedesktop-sdk.bst:vm/prepare-image.bst
  - oci/layers/athens-init-scripts.bst
  - filename: gnome-build-meta.bst:oci/gnomeos/image.bst
    config:
      location: /parent
  - filename: oci/layers/athens.bst
    config:
      location: /layer
  # Chunkah ownership (the chunkify recipe in the Justfile). Neither one
  # enters the image: the sidecar goes next to the OCI layout, in .dakota/.
  - filename: oci/chunkah/athens.bst
    config:
      location: /ownership
  - filename: oci/chunkah-metadata-tool.bst
    config:
      location: /ownership-tool

environment:
  LD_PRELOAD: /usr/libexec/fakecap/fakecap.so
  FAKECAP_DB: /fakecap

variables:
  sysroot-seed: 6e3d9bb4-d4d4-4f87-ae6c-10d44c7a7be2

config:
  commands:
    - mkdir /fakecap
    # The ownership basis must describe the staged layer exactly, before
    # the commands below change it.
    - |
      python3 /ownership-tool/ownership-tool/ownership_metadata.py verify-basis \
        --root /layer --basis /ownership/ownership/basis.json

    - |
      prepare-image.sh \
         --sysroot /layer \
         --initscripts /initial_scripts \
         --seed "%{sysroot-seed}" \
         --noroot --noboot >/dev/null

    - |
      systemd-sysusers --root /layer

    # gnome-build-meta's oci/gnomeos/stack.bst brings freedesktop-sdk's
    # vm/config/sudo-nopasswd.bst, a rule for test VMs, in the parent image
    # and in this layer. Empty the file here: a whiteout breaks `podman pull`
    # (brussels run 46247113959), and the layer's file replaces the parent's.
    # vm/config/sudo.bst already gives wheel sudo with a password.
    - |
      test -f /layer/etc/sudoers.d/wheel
      echo '# Emptied by Athens: sudo asks for a password.' >/layer/etc/sudoers.d/wheel-nopasswd

    - |
      glib-compile-schemas /layer/usr/share/glib-2.0/schemas

    - |
      dconf update /layer/etc/dconf/db

    # bootc images must not have both /etc and /usr/etc.
    - |
      if [ -d /layer/usr/etc ]; then
        mkdir -p /layer/etc
        cp -a /layer/usr/etc/. /layer/etc/
        rm -rf /layer/usr/etc
      fi

    # bootc resolves /root inside the target root to inject the root SSH key,
    # and an absolute link to /var/* leaves that root ("a path led outside of
    # the filesystem"). So both links are relative.
    - |
      test -L /layer/root || test ! -e /layer/root
      test -L /layer/home || test ! -e /layer/home
      ln -snfT var/roothome /layer/root
      ln -snfT var/home /layer/home
      test "$(readlink /layer/root)" = var/roothome
      test "$(readlink /layer/home)" = var/home

    - |
      # The image's name, description and vendor come from tunaos.toml,
      # through the branding the layer carries (branding/athens.bst).
      for env in /layer/usr/share/*/sibling-branding.env; do . "$env"; done
      test -n "${SIBLING_NAME:-}"
      # oci_builder compares a new symlink with itself, not with the parent's,
      # so it drops a changed link whose metadata matches (/root and /home).
      # Run a corrected copy. Patching the junction would leave Dakota's cache
      # keys. The greps stop the build when upstream changes the line.
      installed="$(python3 -c 'import oci_builder, os; print(os.path.dirname(oci_builder.__file__))')"
      fixed="$(mktemp -d)"
      cp -r "$installed" "$fixed/oci_builder"
      rm -rf "$fixed/oci_builder/__pycache__"
      builder="$fixed/oci_builder/layer_builder.py"
      grep -qF 'if tinfo.linkname == os.readlink(path):' "$builder"
      sed -i 's/if tinfo\.linkname == os\.readlink(path):/if tinfo.linkname == lower_found.linkname:/' "$builder"
      grep -qF 'if tinfo.linkname == lower_found.linkname:' "$builder"
      export PYTHONPATH="$fixed${PYTHONPATH:+:$PYTHONPATH}"
      cd "%{install-root}"
      build-oci <<EOF
      mode: oci
      gzip: disabled
      images:
      - os: linux
        architecture: "%{go-arch}"
        parent:
          image: /parent
        layer: /layer
        comment: "Import ${SIBLING_NAME} ${SIBLING_DESKTOP} desktop layer"
        config:
          Labels:
            'com.github.containers.toolbox': 'true'
            'org.opencontainers.image.title': '${SIBLING_NAME}'
            'org.opencontainers.image.description': '${SIBLING_DESCRIPTION}'
            'org.opencontainers.image.vendor': '${TUNAOS_PROJECT_NAME}'
            'org.opencontainers.image.licenses': 'GPL-3.0'
            'org.opencontainers.image.url': 'https://github.com/tuna-os/athens'
            'org.opencontainers.image.source': 'https://github.com/tuna-os/athens'
            'containers.bootc': '1'
        index-annotations:
          'org.opencontainers.image.ref.name': 'ghcr.io/tuna-os/athens:latest'
      EOF

    # build-oci normalizes generated metadata, so bind ownership to the
    # finished archive (all layers, the gnomeos parent too), not to /layer.
    # The sidecar path is the one Dakota uses; `just export` reads it.
    - |
      python3 /ownership-tool/ownership-tool/ownership_metadata.py finalize-oci \
        --layout "%{install-root}" --root /layer \
        --basis /ownership/ownership/basis.json \
        --arch "%{go-arch}" --variant default \
        --output /ownership/final.json
      mkdir -p "%{install-root}/.dakota"
      cp /ownership/final.json "%{install-root}/.dakota/ownership-final.json"
