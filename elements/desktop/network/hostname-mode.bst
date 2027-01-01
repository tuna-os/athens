kind: import
description: NetworkManager does not rename the host.

sources:
- kind: local
  path: files/network

config:
  target: '%{indep-libdir}/NetworkManager/conf.d'
