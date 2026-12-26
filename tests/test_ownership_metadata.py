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
from unittest import mock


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


class RefusalTests(OwnershipTestCase):
    """The fail-closed branches, one bad input each."""

    def test_relative_refuses_bad_paths(self) -> None:
        for path in ("xa", "/a\tb", "/a\nb"):
            with self.subTest(path=path), self.refuses("invalid ownership path"):
                tool._relative(path)

    def test_safe_digest_refuses_a_swapped_file(self) -> None:
        (self.dir / "a").write_text("a")
        (self.dir / "b").write_text("b")
        with self.refuses("file changed while hashing"):
            tool._safe_digest(self.dir / "a", os.lstat(self.dir / "b"))

    def test_root_must_be_a_real_directory(self) -> None:
        (self.dir / "file").write_text("")
        (self.dir / "link").symlink_to(self.dir)
        for walk in (tool.snapshot, tool._structure):
            for name in ("file", "link"):
                with self.subTest(walk=walk.__name__, root=name), self.refuses("not a real directory"):
                    walk(self.dir / name)

    def test_verify_basis_compares_the_whole_tree(self) -> None:
        (self.dir / "root/d").mkdir(parents=True)
        (self.dir / "root/d/a").write_text("")
        basis = {"schema": tool.SCHEMA, "layer_artifact": "layer",
                 "structure": {"d": "directory", "d/a": "file"}, "entries": [owner("/d/a")]}
        tool.verify_basis(self.dir / "root", self.write_json(basis))
        (self.dir / "root/d/b").write_text("")
        with self.refuses(r"\(1 paths; first: \['d/b'\]\)"):
            tool.verify_basis(self.dir / "root", self.write_json(basis))

    def test_owners_must_be_clean_strings(self) -> None:
        for field in ("component", "producer", "interval"):
            for value in ("", 1, "x\ty", "x\ny"):
                entry = {**owner("/a"), field: value}
                basis = {"schema": tool.SCHEMA, "layer_artifact": "layer",
                         "structure": {"a": "file"}, "entries": [entry]}
                with self.subTest(field=field, value=value):
                    with self.refuses("invalid basis owner: /a"):
                        tool._load_basis(self.write_json(basis))
                    with self.refuses("invalid base owner: /a"):
                        tool._owner(entry, "base")
        with self.refuses("base contains non-object entry"):
            tool._owner("/a", "base")

    def test_layout_and_manifest_shape(self) -> None:
        layout = self.dir / "layout"
        digest = write_layout(layout, layer((member("a"), b"")))
        index = layout / "index.json"
        good = {"digest": digest}
        for manifests, message in (([good, good], "exactly one image manifest"),
                                   (["x"], "exactly one image manifest"),
                                   ([{"digest": "sha256:short"}], "invalid image manifest digest")):
            index.write_text(json.dumps({"manifests": manifests}))
            with self.subTest(manifests=manifests), self.refuses(message):
                tool.oci_snapshot(layout)
        for layers, message in (([], "has no layers"), ({"a": 1}, "has no layers"),
                                ([{"digest": "sha256:short", "mediaType": LAYER_TYPE}], "invalid layer digest")):
            data = json.dumps({"layers": layers}).encode()
            name = hashlib.sha256(data).hexdigest()
            (layout / "blobs/sha256" / name).write_bytes(data)
            index.write_text(json.dumps({"manifests": [{"digest": "sha256:" + name}]}))
            with self.subTest(layers=layers), self.refuses(message):
                tool.oci_snapshot(layout)

    def test_refuses_bad_whiteouts(self) -> None:
        cases = {"directory": (member(".wh.a", tarfile.DIRTYPE), b""),
                 "with content": (member(".wh.a"), b"x"),
                 "no name": (member(".wh."), b"")}
        for name, entry in cases.items():
            write_layout(self.dir / name, layer(entry))
            with self.subTest(name), self.refuses("invalid OCI whiteout"):
                tool.oci_snapshot(self.dir / name)

    def test_write_json_refuses_a_non_regular_output(self) -> None:
        (self.dir / "target").write_text("")
        (self.dir / "link").symlink_to(self.dir / "target")
        with self.refuses("refusing to overwrite non-regular"):
            tool._write_json(self.dir / "link", {})

    def test_os_release_change_needs_two_regular_files(self) -> None:
        for expected, actual in (("symlink", "symlink"), ("file", "symlink")):
            with self.subTest(expected=expected, actual=actual):
                self.assertFalse(tool._os_release_change({"type": expected}, {"type": actual}))


class LayeringTests(OwnershipTestCase):
    def tree(self, *layers: list[tarfile.TarInfo]) -> dict[str, dict[str, Any]]:
        layout = Path(tempfile.mkdtemp(dir=self.dir)) / "layout"
        write_layout(layout, *(layer(*((info, b"") for info in members)) for members in layers))
        return tool.oci_snapshot(layout)[0]

    def test_replacing_and_whiteouting_directories(self) -> None:
        lower = [member("d", tarfile.DIRTYPE), member("d/x")]
        self.assertIn("d/x", self.tree(lower, [member("d", tarfile.DIRTYPE)]))
        self.assertEqual(list(self.tree(lower, [member("d")])), ["d"])
        self.assertEqual(list(self.tree(lower, [member(".wh.d")])), [])
        self.assertEqual(list(self.tree(lower, [member(".wh.absent")])), ["d", "d/x"])

    def test_checksum_header_is_used_only_when_well_formed(self) -> None:
        good = "f" * 64
        for header, expected in ((good, good), ("junk", hashlib.sha256(b"").hexdigest())):
            tree = self.tree([member("a", **{"freedesktopsdk.checksum.sha256": header})])
            self.assertEqual(tree["a"]["sha256"], expected)


class OverlayTests(OwnershipTestCase):
    """A base image with a sidecar, plus one additive layer under /usr/boot."""

    BASE = (("usr", tarfile.DIRTYPE), ("usr/app", tarfile.REGTYPE), ("usr/lib", tarfile.DIRTYPE),
            ("usr/lib/os-release", tarfile.REGTYPE))
    OVERLAY = (("./", tarfile.DIRTYPE), ("usr", tarfile.DIRTYPE), ("usr/boot", tarfile.DIRTYPE),
               ("usr/boot/uki", tarfile.REGTYPE))

    def setUp(self) -> None:
        super().setUp()
        self.base_data = layer(*((member(name, kind), b"") for name, kind in self.BASE))
        write_layout(self.dir / "base", self.base_data)
        root = self.dir / "root"
        (root / "usr/lib").mkdir(parents=True)
        (root / "usr/lib/os-release").write_text("")
        self.sidecar = self.dir / "base.json"
        tool.finalize_oci(self.dir / "base", root, self.basis(self.BASE[:3]), "amd64", "default", self.sidecar)

    def basis(self, members: tuple[tuple[str, bytes], ...]) -> Path:
        structure = {name: "directory" if kind == tarfile.DIRTYPE else "file"
                     for name, kind in members if name != "./"}
        path = Path(tempfile.mkdtemp(dir=self.dir)) / "basis.json"
        path.write_text(json.dumps({
            "schema": tool.SCHEMA, "layer_artifact": "layer", "structure": structure,
            "entries": [owner("/" + name, "boot") for name, kind in structure.items() if kind == "file"]}))
        return path

    def overlay(self, members: Any = OVERLAY, prefixes: Any = ("/usr/boot",), basis: Any = None,
                require: Any = (), headers: Any = None, extra: tuple[bytes, ...] = ()) -> dict[str, Any]:
        layout = Path(tempfile.mkdtemp(dir=self.dir)) / "image"
        data = layer(*((member(name, kind, **(headers or {}).get(name, {})), b"") for name, kind in members))
        write_layout(layout, self.base_data, *extra, data)
        output = layout.parent / "out.json"
        tool.finalize_overlay(layout, self.dir / "base", self.sidecar, basis or self.basis(members),
                              list(prefixes), "amd64", "default", output, list(require))
        return json.loads(output.read_text())

    def edit_sidecar(self, **changes: Any) -> None:
        self.sidecar.write_text(json.dumps({**json.loads(self.sidecar.read_text()), **changes}))

    def test_keeps_base_owners_and_adds_overlay_owners(self) -> None:
        result = self.overlay(require=["/usr/app"])
        self.assertEqual({entry["path"]: entry["component"] for entry in result["entries"]},
                         {"/usr/app": "boot", "/usr/boot/uki": "boot", "/usr/lib/os-release": "dakota.integration"})
        self.assertEqual(result["os_release_lines"], [])
        self.assertEqual(result["overlay"]["allow_prefixes"], ["/usr/boot"])

    def test_sidecar_without_os_release_lines(self) -> None:
        data = json.loads(self.sidecar.read_text())
        del data["os_release_lines"]
        self.sidecar.write_text(json.dumps(data))
        self.assertNotIn("os_release_lines", self.overlay())

    def test_overlay_path_may_equal_a_prefix_but_not_sit_beside_it(self) -> None:
        self.overlay(prefixes=["/usr/boot/uki"])
        for name in ("usr/boot/ukify", "usr/other"):
            members = (*self.OVERLAY, (name, tarfile.REGTYPE))
            with self.subTest(name), self.refuses(f"outside the allowed prefixes: /{name}$"):
                self.overlay(members, prefixes=["/usr/boot/uki"])
        with self.refuses("outside the allowed prefixes: /usr/boot/other$"):
            self.overlay((*self.OVERLAY, ("usr/boot/other", tarfile.DIRTYPE)), prefixes=["/usr/boot/uki"])

    def test_refusals(self) -> None:
        os_release = (*self.OVERLAY, ("usr/lib", tarfile.DIRTYPE), ("usr/lib/os-release", tarfile.REGTYPE))
        cases = {
            "at least one allowed prefix": {"prefixes": []},
            r"lacks paths the overlay needs: \['/usr/nope'\]": {"require": ["/usr/app", "/usr/nope"]},
            r"\(1 paths; first: \['usr/boot/uki'\]\)": {"basis": self.basis(self.OVERLAY[:-1])},
            "exact base layers plus one": {"extra": (layer((member("x"), b""),),)},
            "ancestor directory metadata: /usr$": {"headers": {"usr": {"SCHILY.xattr.user.a": "b"}}},
            "must not replace os-release": {"members": os_release, "prefixes": ["/usr/boot", "/usr/lib"]},
        }
        for message, arguments in cases.items():
            with self.subTest(message), self.refuses(message):
                self.overlay(**arguments)

    def test_overlay_may_not_hide_base_content(self) -> None:
        with self.refuses(r"changes base paths it does not contain \(3"):
            self.overlay((("usr", tarfile.REGTYPE),), prefixes=["/usr"])

    def test_base_sidecar_must_match(self) -> None:
        entries = json.loads(self.sidecar.read_text())["entries"]
        for changes, message in (({"entries": entries + entries[:1]}, "duplicate base sidecar entry"),
                                 ({"oci_manifest_digest": "sha256:" + "0" * 64}, "not bound to the staged base"),
                                 ({"binding": "final-image"}, "not bound to an OCI layout")):
            self.edit_sidecar(**changes)
            with self.subTest(message), self.refuses(message):
                self.overlay()


class CommandTests(OwnershipTestCase):
    def test_compare_counts_the_differences(self) -> None:
        (self.dir / "old").write_text("# head\n\n/a\tx\tm\n/b\tx\tm\n/c\tx\tm\n")
        (self.dir / "new").write_text("/a\tx\tm\n/b\ty\tm\n")
        tool.compare(self.dir / "old", self.dir / "new", self.dir / "out")
        self.assertEqual(json.loads((self.dir / "out").read_text()), {
            "legacy_effective_paths": 3, "generated_paths": 2, "legacy_only_paths": 1,
            "generated_only_paths": 0, "owner_or_interval_changes": 1, "changed_paths": ["b"]})
        (self.dir / "new").write_text("/a\tx\n")
        with self.refuses("malformed TSV row"):
            tool.compare(self.dir / "old", self.dir / "new", self.dir / "out")

    def test_main_runs_only_the_named_command(self) -> None:
        commands = {
            "verify-basis": ("verify_basis", "root basis"),
            "finalize-oci": ("finalize_oci", "layout root basis arch variant output"),
            "finalize-overlay": ("finalize_overlay", "layout base-layout base-sidecar overlay-basis "
                                                     "allow-prefix arch variant output"),
            "rebind-exported": ("rebind_exported", "root sidecar image-id output"),
            "validate-exported": ("validate_exported", "root sidecar"),
            "prepare-chunkify": ("prepare_chunkify_manifest", "sidecar image-id manifest output"),
            "compare": ("compare", "legacy manifest output"),
        }
        names = [function for function, _ in commands.values()]
        for command, (function, options) in commands.items():
            argv = ["tool", command, *(part for option in options.split() for part in ("--" + option, "v"))]
            with self.subTest(command), mock.patch.multiple(tool, **{name: mock.DEFAULT for name in names}) as mocks:
                with mock.patch("sys.argv", argv):
                    self.assertEqual(tool.main(), 0)
                self.assertEqual([name for name, called in mocks.items() if called.called], [function])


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

    def test_rebind_accepts_only_the_empty_root_owned_sys(self) -> None:
        # Podman creates /sys as root, which the test user cannot do.
        sys_record = {"type": "directory", "mode": 0o755, "uid": 0, "gid": 0, "xattrs": {}}
        actual = {**tool.snapshot(self.root), "sys": sys_record}
        with mock.patch.object(tool, "snapshot", return_value=actual):
            self.assertEqual(json.loads(self.rebind().read_text())["snapshot"]["sys"], sys_record)

    def test_finalize_without_an_os_release(self) -> None:
        write_layout(self.dir / "bare", layer((member("a"), b"")))
        basis = self.write_json({"schema": tool.SCHEMA, "layer_artifact": "layer",
                                 "structure": {"a": "file"}, "entries": [owner("/a")]})
        tool.finalize_oci(self.dir / "bare", self.root, basis, "amd64", "default", self.sidecar)
        self.assertNotIn("os_release_lines", json.loads(self.sidecar.read_text()))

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
