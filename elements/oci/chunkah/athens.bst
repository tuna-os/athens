# Chunkah ownership for the exact oci/layers/athens.bst compose artifact.
# The plugin (plugins/chunkah-ownership.py, a copy of Dakota's) reads the
# layer and the element manifests of its inputs. It does not compose the
# layer a second time. oci/athens.bst checks it against the staged layer
# and binds it to the finished OCI archive. The same flow as
# tuna-os/brussels (oci/chunkah/xfce-linux.bst).
#
# The provenance roots are the inputs of the layer compose: the stack and
# gcc. A path that no element claims (prepare-image, sysusers, dconf
# output) falls back to the integration owner.
kind: chunkah-ownership

build-depends:
  - oci/layers/athens.bst
  - oci/layers/athens-stack.bst
  - freedesktop-sdk.bst:components/gcc.bst

config:
  layer-dependency: oci/layers/athens.bst
  provenance-dependencies:
    - oci/layers/athens-stack.bst
    - components/gcc.bst
