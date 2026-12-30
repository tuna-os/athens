# BuildStream 2.8 (gnome-build-meta 51.1-69 requires it); the same digest as tuna-os/ohio.
export bst2_image := env("BST2_IMAGE", "registry.gitlab.com/freedesktop-sdk/infrastructure/freedesktop-sdk-docker-images/bst2@sha256:ca6001c4fb10ddab1a6d48d50f781e09bcf9525321338ab2935962dd4f5196cc")
default:
    #!/usr/bin/env bash
    set -xeuo pipefail
    just --choose


build-image:
    #!/usr/bin/env bash
    set -euo pipefail
    MKOSI="$(command -v mkosi || echo "$HOME/.local/bin/mkosi")"
    sudo rm -rf mkosi.output/
    sudo "$MKOSI" build -ff
    sudo chown -R "$(id -u):$(id -g)" mkosi.output
    sudo chmod -R u+rwX mkosi.output



genkey:
    # Like `mkosi genkey`, but with a fixed-length serial so every build's verity signature is the same size.
    # A random serial is a byte shorter 1 in 256 times, and a shorter signature written over a longer one
    # by an installed system's sysupdate leaves the old tail behind and breaks boot.
    OPENSSL_CONF=/dev/null openssl req -new -x509 -newkey rsa:2048 -keyout mkosi.key -out mkosi.crt \
        -days 730 -subj "/CN=mkosi of root/" -nodes -set_serial "0x40$(openssl rand -hex 19)"

image_name := env("BUILD_IMAGE_NAME", "athens")

# tuna-os/bst-ci commit for scripts/chunkify.sh. Keep it equal to the
# multirunner-build.yml pin in .github/workflows/build-multirunner.yml.
bst_ci_commit := "197cea0de14816ca71d736ce2ec3afcc05aa818a"

build-oci:
    just bst build oci/athens.bst


export-oci:
    # Export the already-built OCI layout outside mkosi.output/.
    just bst artifact checkout oci/athens.bst --directory buildstream-oci

load-oci:
    # Import the local OCI layout into Podman's image store; no registry access.
    podman pull oci:buildstream-oci


lint-oci:
    # Validate the imported image locally; this does not publish it.
    podman run --rm --privileged --pull=never ghcr.io/tuna-os/athens:latest bootc container lint
    podman run --rm -i --pull=never ghcr.io/tuna-os/athens:latest sh -s -- / < scripts/check-image-access.sh
    podman run --rm -i --pull=never ghcr.io/tuna-os/athens:latest sh -s -- / < scripts/check-image-links.sh

# ── CI path (build-multirunner.yml): export, chunkify, lint ─────────────

# Check out oci/athens.bst, load it into the rootful Podman store as
# localhost/athens:<tag>, and bind its Chunkah ownership to the image ID in
# .build-ownership/<image id>/ (projectbluefin/dakota's flow, as in
# tuna-os/brussels). `just chunkify` reads only that bound manifest.
# EXPORT_REUSE_CHECKOUT=1 uses an existing .build-out checkout, for CI,
# which deletes the BuildStream cache before this step.
export image_tag="latest":
    #!/usr/bin/env bash
    set -euo pipefail
    SUDO_CMD=""
    if [ "$(id -u)" -ne 0 ]; then
        SUDO_CMD="sudo"
    fi
    if [ "${EXPORT_REUSE_CHECKOUT:-0}" = "1" ] && [ -d .build-out ]; then
        echo "==> Using the existing .build-out checkout"
    else
        rm -rf .build-out
        just bst artifact checkout oci/{{image_name}}.bst --directory /src/.build-out
    fi
    rm -rf .build-ownership-source
    SIDECAR=.build-out/.dakota/ownership-final.json
    if [ ! -f "$SIDECAR" ] || [ -L "$SIDECAR" ]; then
        echo "ERROR: oci/{{image_name}}.bst did not produce a regular ownership sidecar" >&2
        exit 1
    fi
    mkdir -p .build-ownership-source
    cp --no-dereference "$SIDECAR" .build-ownership-source/ownership-oci.json

    echo "==> Loading the OCI image..."
    IMAGE_ID=$($SUDO_CMD podman pull -q oci:.build-out)
    IMAGE_ID=${IMAGE_ID#sha256:}
    if [[ ! "$IMAGE_ID" =~ ^[0-9a-f]{64}$ ]]; then
        echo "ERROR: Podman returned an invalid image ID: $IMAGE_ID" >&2
        exit 1
    fi
    rm -rf .build-out
    $SUDO_CMD podman tag "$IMAGE_ID" "{{image_name}}:{{image_tag}}"

    # Check the loaded root against the sidecar and bind the result to the
    # image ID. Chunkify refuses a manifest that is not bound to its image.
    OWNERSHIP_DIR=".build-ownership/${IMAGE_ID}"
    rm -rf "$OWNERSHIP_DIR"
    mkdir -p "$OWNERSHIP_DIR"
    MOUNT=$($SUDO_CMD podman image mount "$IMAGE_ID")
    cleanup_ownership() { $SUDO_CMD podman image umount "$IMAGE_ID" >/dev/null 2>&1 || true; }
    trap cleanup_ownership EXIT
    OWNERSHIP_ARCH=$($SUDO_CMD podman image inspect --format '{{"{{"}}.Architecture{{"}}"}}' "$IMAGE_ID")
    $SUDO_CMD python3 scripts/ownership_metadata.py rebind-exported \
        --root "$MOUNT" --sidecar .build-ownership-source/ownership-oci.json \
        --image-id "$IMAGE_ID" --arch "$OWNERSHIP_ARCH" --variant default \
        --output "$OWNERSHIP_DIR/ownership-final.json" \
        --manifest "$OWNERSHIP_DIR/fakecap-manifest.tsv"
    if [ -n "$SUDO_CMD" ]; then
        $SUDO_CMD chown --reference="$OWNERSHIP_DIR" \
            "$OWNERSHIP_DIR/ownership-final.json" "$OWNERSHIP_DIR/fakecap-manifest.tsv"
    fi
    printf '%s\n' "$IMAGE_ID" > "$OWNERSHIP_DIR/image-id"
    cleanup_ownership
    trap - EXIT
    rm -rf .build-ownership-source
    echo "==> Export complete: localhost/{{image_name}}:{{image_tag}}"

# Split the exported image into component layers with chunkah, with the
# shared tuna-os/bst-ci script. BUILD_SKIP_CHUNKIFY=1 skips it.
chunkify image_ref=("localhost/" + image_name + ":latest"):
    #!/usr/bin/env bash
    set -euo pipefail
    dir="${HOME}/.cache/bst-ci/{{bst_ci_commit}}"
    if [ ! -x "$dir/scripts/chunkify.sh" ]; then
        rm -rf "$dir"; git init -q "$dir"
        git -C "$dir" fetch -q --depth 1 https://github.com/tuna-os/bst-ci "{{bst_ci_commit}}"
        git -C "$dir" checkout -q FETCH_HEAD
    fi
    "$dir/scripts/chunkify.sh" --project-dir "{{justfile_directory()}}" "{{image_ref}}"

# Check an exported image: bootc's lint, then scripts/check-image-access.sh,
# which fails on an empty password, a stored root password, a NOPASSWD sudo
# rule or an autologin, then scripts/check-image-links.sh, which fails when
# /root or /home is not a relative link into /var. It does not publish anything.
lint image_ref=("localhost/" + image_name + ":latest"):
    #!/usr/bin/env bash
    set -euo pipefail
    SUDO_CMD=""
    if [ "$(id -u)" -ne 0 ]; then
        SUDO_CMD="sudo"
    fi
    $SUDO_CMD podman run --rm --privileged --pull=never "{{image_ref}}" bootc container lint
    $SUDO_CMD podman run --rm -i --pull=never "{{image_ref}}" sh -s -- / < scripts/check-image-access.sh
    $SUDO_CMD podman run --rm -i --pull=never "{{image_ref}}" sh -s -- / < scripts/check-image-links.sh

# The virtual environment is for hypothesis, which the contract tests do not
# need. `examples` is the bound for each of the ten targets.
# Fuzz the parsers of scripts/ownership_metadata.py.
fuzz examples="1500":
    #!/usr/bin/env bash
    set -euo pipefail
    venv=.cache/fuzz-venv
    [ -x "$venv/bin/pip" ] || python3 -m venv "$venv"
    "$venv/bin/pip" install --quiet --disable-pip-version-check hypothesis==6.177.3
    FUZZ_EXAMPLES="{{examples}}" timeout 600 "$venv/bin/python" tests/fuzz_ownership_metadata.py

# Each mutant changes one operator of a scratch copy and runs
# tests/test_ownership_metadata.py. EQUIVALENT in the runner lists the mutants
# that no test can kill, with the reason. CI does not run it.
# Mutation-test scripts/ownership_metadata.py.
mutate:
    timeout 600 python3 tests/mutate_ownership_metadata.py

bst *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p "${HOME}/.cache/buildstream"
    podman run --rm \
        --privileged \
        --device /dev/fuse \
        --network=host \
        -v "{{justfile_directory()}}:/src:rw" \
        -v "${HOME}/.cache/buildstream:/root/.cache/buildstream:rw" \
        -w /src \
        "{{bst2_image}}" \
        bash -c 'if [ -t 1 ]; then bst --colors "$@"; else bst --no-colors "$@"; fi' -- ${BST_FLAGS:-} {{ARGS}}

clean:
    #!/usr/bin/env bash
    set -euo pipefail
    MKOSI="$(command -v mkosi || echo "$HOME/.local/bin/mkosi")"
    sudo "$MKOSI" clean
