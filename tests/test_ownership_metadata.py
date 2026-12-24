"""Unit tests of scripts/ownership_metadata.py, on tiny OCI layouts.

The script is a verbatim copy of projectbluefin/dakota's, so a failure after a
follow-dakota.yml update means that Dakota changed what the script accepts.
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import json
import os
import tarfile
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from typing import Any


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ownership_metadata.py"
SPEC = importlib.util.spec_from_file_location("ownership_metadata", SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)

IMAGE_ID = "a" * 64
LAYER_TYPE = "application/vnd.oci.image.layer.v1.tar"


def owner(path: str, component: str = "app") -> dict[str, str]:
    return {"path": path, "component": component, "producer": "app.bst", "interval": "monthly"}


def member(name: str, kind: bytes = tarfile.REGTYPE, linkname: str = "", **headers: str) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.type, info.linkname, info.pax_headers = kind, linkname, headers
    return info


def layer(*members: tuple[tarfile.TarInfo, bytes]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for info, data in members:
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return output.getvalue()


def layer_of(root: Path) -> bytes:
    """Pack a real tree, with the exact mtimes and the xattrs its host gave it."""
    members = []
    with tarfile.open(fileobj=io.BytesIO(), mode="w") as archive:
        for path in sorted(root.rglob("*")):
            info = archive.gettarinfo(path, path.relative_to(root).as_posix())
            info.pax_headers = {"mtime": str(Decimal(os.lstat(path).st_mtime_ns) / 1_000_000_000)}
            for name in os.listxattr(path, follow_symlinks=False):
                value = os.getxattr(path, name, follow_symlinks=False)
                info.pax_headers["SCHILY.xattr." + name] = value.decode("utf-8", "surrogateescape")
            members.append((info, path.read_bytes() if info.isreg() else b""))
    return layer(*members)


def write_layout(layout: Path, *layers: bytes) -> str:
    """Write an OCI layout and return its manifest digest."""
    blobs = layout / "blobs/sha256"
    blobs.mkdir(parents=True)

    def add(data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        (blobs / digest).write_bytes(data)
        return "sha256:" + digest

    manifest = {"layers": [{"digest": add(data), "mediaType": LAYER_TYPE} for data in layers]}
    digest = add(json.dumps(manifest).encode())
    (layout / "index.json").write_text(json.dumps({"manifests": [{"digest": digest}]}))
    return digest


class OwnershipTestCase(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)

    def refuses(self, message: str) -> Any:
        # The message tells _fail()'s ValueError from one that Python raised.
        return self.assertRaisesRegex(ValueError, message)

    def write_json(self, value: Any) -> Path:
        path = self.dir / "input.json"
        path.write_text(json.dumps(value))
        return path


class TarParserTests(OwnershipTestCase):
    def test_oci_path_accepts_relative_paths(self) -> None:
        for name, expected in {"./a/b": "a/b", "a/b": "a/b", "a..b": "a..b", "./": "", ".": ""}.items():
            with self.subTest(name=name):
                self.assertEqual(tool._oci_path(name), expected)

    def test_oci_path_refuses_unsafe_paths(self) -> None:
        for name in ("/x", "../x", "./../x", "a/../b", "a/..", "..", "a//b", "a/./b"):
            with self.subTest(name=name), self.refuses("unsafe OCI layer path"):
                tool._oci_path(name)

    def test_mtime_keeps_nanoseconds(self) -> None:
        self.assertEqual(tool._tar_mtime_ns(member("a", mtime="1700000000.123456789")), 1700000000123456789)
        plain = member("a")
        plain.mtime = 7
        self.assertEqual(tool._tar_mtime_ns(plain), 7_000_000_000)

    def test_mtime_refuses_a_bad_header(self) -> None:
        for value in ("", "yesterday", "1.2.3"):
            with self.subTest(value=value), self.refuses("invalid OCI layer mtime"):
                tool._tar_mtime_ns(member("a", mtime=value))

    def test_xattrs_are_base64_of_the_raw_bytes(self) -> None:
        raw = b"\x01\x00\xff"
        info = member("a", mtime="1", **{
            "SCHILY.xattr.user.b": "text",
            "SCHILY.xattr.security.capability": raw.decode("utf-8", "surrogateescape"),
        })
        self.assertEqual(tool._tar_xattrs(info), {
            "security.capability": base64.b64encode(raw).decode(), "user.b": "dGV4dA=="})


class SnapshotTests(OwnershipTestCase):
    def snapshot(self, *layers: bytes) -> dict[str, dict[str, Any]]:
        layout = self.dir / "layout"
        digest = write_layout(layout, *layers)
        tree, manifest_digest = tool.oci_snapshot(layout)
        self.assertEqual(manifest_digest, digest)
        return tree

    def test_records_describe_the_members(self) -> None:
        tree = self.snapshot(layer(
            (member("./", tarfile.DIRTYPE), b""),
            (member("./usr", tarfile.DIRTYPE), b""),
            (member("./usr/b", mtime="1.5"), b"data"),
            (member("./usr/a", tarfile.LNKTYPE, "./usr/b", mtime="1.5"), b""),
            (member("./link", tarfile.SYMTYPE, "usr/b"), b""),
        ))
        self.assertEqual(list(tree), ["link", "usr", "usr/a", "usr/b"])
        self.assertEqual(tree["usr"]["type"], "directory")
        self.assertEqual((tree["link"]["type"], tree["link"]["target"]), ("symlink", "usr/b"))
        file = {"mode": 0o644, "uid": 0, "gid": 0, "mtime_ns": 1_500_000_000, "xattrs": {},
                "type": "file", "sha256": hashlib.sha256(b"data").hexdigest()}
        # The anchor of a hardlink group is its first path, not the tar's target.
        self.assertEqual(tree["usr/a"], file)
        self.assertEqual(tree["usr/b"], {**file, "hardlink": "usr/a"})

    def test_whiteouts_remove_only_lower_layers(self) -> None:
        lower = layer((member("d", tarfile.DIRTYPE), b""), (member("d/old"), b""), (member("gone"), b""),
                      (member("kept"), b""))
        upper = layer((member("d/new"), b""), (member("d/.wh..wh..opq"), b""), (member(".wh.gone"), b""))
        self.assertEqual(list(self.snapshot(lower, upper)), ["d", "d/new", "kept"])

    def test_refuses_unsafe_layers(self) -> None:
        cases = {
            "unsafe OCI layer path": [member("../x")],
            "duplicate OCI layer path": [member("a"), member("./a")],
            "hardlink target is unavailable": [member("a", tarfile.LNKTYPE, "b")],
        }
        for number, (message, members) in enumerate(cases.items()):
            layout = self.dir / str(number)
            write_layout(layout, layer(*((info, b"") for info in members)))
            with self.subTest(message), self.refuses(message):
                tool.oci_snapshot(layout)

    def test_refuses_a_changed_layer_blob(self) -> None:
        data = layer((member("a"), b"one"))
        write_layout(self.dir / "layout", data)
        blob = self.dir / "layout/blobs/sha256" / hashlib.sha256(data).hexdigest()
        blob.write_bytes(layer((member("a"), b"two")))
        with self.refuses("layer blob digest does not match"):
            tool.oci_snapshot(self.dir / "layout")


class SidecarTests(OwnershipTestCase):
    SNAPSHOT = {"a": {"type": "file"}, "b": {"type": "symlink"}, "d": {"type": "directory"}}

    def final(self, **changes: Any) -> dict[str, Any]:
        return {"schema": tool.SCHEMA, "arch": "amd64", "variant": "default", "basis_sha256": "0" * 64,
                "layer_artifact": "layer", "oci_manifest_digest": "sha256:" + "0" * 64,
                "binding": "oci-layout", "snapshot_sha256": tool._canonical(self.SNAPSHOT),
                "snapshot": self.SNAPSHOT, "entries": [owner("/a"), owner("/b")], **changes}

    def test_load_final_accepts_a_good_sidecar(self) -> None:
        self.assertEqual(tool._load_final(self.write_json(self.final())), self.final())

    def test_load_final_refuses_a_malformed_sidecar(self) -> None:
        incomplete = self.final()
        del incomplete["arch"]
        cases = [
            (incomplete, "unsupported final metadata schema"),
            (self.final(schema=tool.SCHEMA - 1), "unsupported final metadata schema"),
            (self.final(entries={}), "unsupported final metadata schema"),
            (self.final(snapshot=[]), "unsupported final metadata schema"),
            (self.final(snapshot={}), "invalid final snapshot digest"),
            ([], "metadata is not an object"),
        ]
        for value, message in cases:
            with self.subTest(value=value), self.refuses(message):
                tool._load_final(self.write_json(value))
        broken = self.dir / "broken.json"
        broken.write_text("{")
        with self.refuses("cannot parse metadata"):
            tool._load_final(broken)

    def test_load_final_does_not_follow_a_symlink(self) -> None:
        link = self.dir / "link.json"
        link.symlink_to(self.write_json(self.final()))
        with self.refuses("cannot read metadata"):
            tool._load_final(link)

    def test_check_identity(self) -> None:
        tool._check_identity(self.final(), "amd64", "default")
        tool._check_identity(self.final(), None, None)
        with self.refuses("architecture 'amd64' does not match 'arm64'"):
            tool._check_identity(self.final(), "arm64", "default")
        with self.refuses("variant 'default' does not match 'nvidia'"):
            tool._check_identity(self.final(), "amd64", "nvidia")

    def test_validate_entries_sorts_the_owners(self) -> None:
        self.assertEqual(
            [entry["path"] for entry in tool._validate_entries([owner("/b"), owner("/a")], self.SNAPSHOT)],
            ["/a", "/b"])

    def test_validate_entries_refuses_bad_entries(self) -> None:
        a, b = owner("/a"), owner("/b")
        cases = {
            "duplicate": ([a, b, a], "invalid final ownership entry: /a"),
            "unknown path": ([a, b, owner("/c")], "invalid final ownership entry: /c"),
            "directory": ([a, b, owner("/d")], "invalid final ownership entry: /d"),
            "missing path": ([a], "lacks ownership entries"),
            "traversal": ([owner("/../a"), b], "invalid ownership path"),
            "relative path": ([owner("a"), b], "invalid ownership path"),
            "not an object": (["/a", b], "non-object entry"),
            "tab in the owner": ([owner("/a", "x\ty"), b], "invalid owner for /a"),
        }
        for name, (entries, message) in cases.items():
            with self.subTest(name), self.refuses(message):
                tool._validate_entries(entries, self.SNAPSHOT)

    def test_validate_entries_refuses_two_owners_of_one_inode(self) -> None:
        tree = {"a": {"type": "file"}, "b": {"type": "file", "hardlink": "a"}}
        tool._validate_entries([owner("/a"), owner("/b")], tree)
        with self.refuses("conflicting hardlink ownership"):
            tool._validate_entries([owner("/a"), owner("/b", "other")], tree)

    def test_load_basis(self) -> None:
        basis = {"schema": tool.SCHEMA, "layer_artifact": "layer",
                 "structure": {"a": "file", "d": "directory"}, "entries": [owner("/a")]}
        owners, structure, artifact, _ = tool._load_basis(self.write_json(basis))
        self.assertEqual((owners["a"]["component"], structure, artifact), ("app", basis["structure"], "layer"))
        cases = [
            ({"schema": 0}, "unsupported basis schema"),
            ({"structure": {"a": 1}}, "invalid basis structure"),
            ({"entries": [owner("/a"), owner("/a")]}, "duplicate or structurally invalid basis path"),
            ({"entries": [owner("/a"), owner("/d")]}, "duplicate or structurally invalid basis path"),
            ({"entries": []}, "basis lacks ownership entries"),
        ]
        for changes, message in cases:
            with self.subTest(changes=changes), self.refuses(message):
                tool._load_basis(self.write_json({**basis, **changes}))


class ExportTests(OwnershipTestCase):
    """The image build's order: finalize-oci, rebind or validate, prepare-chunkify."""

    def setUp(self) -> None:
        super().setUp()
        self.root = self.dir / "root"
        (self.root / "usr/lib").mkdir(parents=True)
        (self.root / "usr/app").write_text("app")
        os.link(self.root / "usr/app", self.root / "usr/app-link")
        (self.root / "app").symlink_to("usr/app")
        self.release = self.root / "usr/lib/os-release"
        self.release.write_text("ID=athens\nVERSION_ID=1\n")
        write_layout(self.dir / "layout", layer_of(self.root))
        # os-release is not in the basis, so it is the integration step's.
        structure = {"usr": "directory", "usr/lib": "directory",
                     "usr/app": "file", "usr/app-link": "file", "app": "symlink"}
        basis = self.write_json({
            "schema": tool.SCHEMA, "layer_artifact": "layer", "structure": structure,
            "entries": [owner("/usr/app"), owner("/usr/app-link"), owner("/app")]})
        self.sidecar = self.dir / "out/final.json"
        self.manifest = self.dir / "out/manifest.tsv"
        tool.finalize_oci(self.dir / "layout", self.root, basis, "amd64", "default", self.sidecar)

    def validate(self, arch: str = "amd64") -> None:
        tool.validate_exported(self.root, self.sidecar, arch, "default", self.manifest)

    def rebind(self) -> Path:
        bound = self.dir / "out/bound.json"
        tool.rebind_exported(self.root, self.sidecar, IMAGE_ID, "amd64", "default", bound, self.manifest)
        return bound

    def edit_release(self, text: str) -> None:
        info = self.release.stat()
        self.release.write_text(text)
        os.utime(self.release, ns=(info.st_atime_ns, info.st_mtime_ns))

    def test_round_trip(self) -> None:
        self.validate()
        self.assertEqual(self.manifest.read_text().splitlines()[1:], [
            "/app\tapp\tmonthly",
            "/usr/app\tapp\tmonthly",
            "/usr/app-link\tapp\tmonthly",
            "/usr/lib/os-release\tdakota.integration\tmonthly",
        ])

    def test_validate_refuses_another_arch_or_a_changed_root(self) -> None:
        with self.refuses("architecture"):
            self.validate("arm64")
        (self.root / "extra").write_text("")
        with self.refuses("unexplained changes: .*'extra'"):
            self.validate()
        self.assertFalse(self.manifest.exists())

    def test_rebind_allows_only_version_changes(self) -> None:
        self.edit_release("ID=athens\nVERSION_ID=2\n")
        bound = json.loads(self.rebind().read_text())
        self.assertEqual((bound["binding"], bound["image_id"]), ("final-image", IMAGE_ID))
        self.edit_release("ID=other\nVERSION_ID=2\n")
        with self.refuses("os-release export change is not an allowed"):
            self.rebind()

    def test_rebind_refuses_a_filled_sys(self) -> None:
        (self.root / "sys").mkdir()
        (self.root / "sys/x").write_text("")
        with self.refuses("unexpected /sys tree"):
            self.rebind()

    def test_chunkify_takes_only_the_bound_manifest(self) -> None:
        bound, output = self.rebind(), self.dir / "frozen.tsv"
        refused = [
            (self.sidecar, IMAGE_ID, "not bound to the requested image ID"),
            (bound, "b" * 64, "not bound to the requested image ID"),
            (bound, "latest", "invalid immutable image ID"),
        ]
        for sidecar, image_id, message in refused:
            with self.subTest(sidecar=sidecar.name, image_id=image_id), self.refuses(message):
                tool.prepare_chunkify_manifest(sidecar, image_id, self.manifest, output)
        tool.prepare_chunkify_manifest(bound, IMAGE_ID, self.manifest, output)
        self.assertEqual(output.read_bytes(), self.manifest.read_bytes())
        with self.manifest.open("a") as manifest:
            manifest.write("/x\tapp\tmonthly\n")
        with self.refuses("does not match the image-bound sidecar"):
            tool.prepare_chunkify_manifest(bound, IMAGE_ID, self.manifest, self.dir / "other.tsv")


if __name__ == "__main__":
    unittest.main()
