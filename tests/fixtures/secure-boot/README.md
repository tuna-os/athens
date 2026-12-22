`gnome-build-meta-snakeoil-vendor.crt` is the public test certificate that
gnome-build-meta signs systemd-boot with
(`files/boot-keys/snakeoil/SECURE_BOOT_VENDOR_CRT` at 8e34f984). Its private key
is public too. The `candidate` job uses the certificate only to reject an image
that still has that signature.
