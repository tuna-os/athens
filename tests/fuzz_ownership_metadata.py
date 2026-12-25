"""Fuzz the parsers of scripts/ownership_metadata.py. Run it with `just fuzz`.

Those parsers read OCI layouts and JSON sidecars that other tools wrote, and
must refuse bad input through _fail() and in no other way. The name has no
test_ prefix, so the contract tests do not collect this file: it needs
hypothesis, which tests/requirements.txt does not list.
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import tarfile
import tempfile
import traceback
import unittest
from pathlib import Path
from typing import Any, Callable

from hypothesis import HealthCheck, given, settings, strategies as st


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ownership_metadata.py"
SPEC = importlib.util.spec_from_file_location("ownership_metadata", SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


# Before the tests: @given takes the profile that is loaded when it runs.
settings.register_profile("fuzz", max_examples=int(os.environ.get("FUZZ_EXAMPLES", "1500")),
                          deadline=None, database=None, suppress_health_check=list(HealthCheck))
settings.load_profile("fuzz")


class Rejected(ValueError):
    """What _fail() raises here, so that no other ValueError passes for it."""


def _reject(message: str) -> None:
    raise Rejected(message)


tool._fail = _reject

DEEP_JSON = b"[" * 200_000
LONG_INTEGER_JSON = b'{"a":' + b"9" * 5000 + b"}"


def fault_of(error: Exception) -> tuple[str, str]:
    """The exception's type and the function of the tool it came through last."""
    frames = [frame.name for frame in traceback.extract_tb(error.__traceback__)
              if frame.filename == str(SCRIPT)]
    return type(error).__name__, frames[-1] if frames else ""


def attempt(parser: Callable[..., Any], *args: Any) -> Any:
    """Run a parser. Return None if it rejects the input or has a known fault."""
    try:
        return parser(*args)
    except Rejected:
        return None
    except Exception as error:
        if fault_of(error) in KNOWN_FAULTS:
            return None
        raise


def write_layout(root: Path, layers: list[bytes], manifest: Any = None, index: Any = None) -> Path:
    """Write an OCI layout. The digests are right unless the caller overrides them."""
    blobs = root / "blobs/sha256"
    blobs.mkdir(parents=True)

    def add(data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        (blobs / digest).write_bytes(data)
        return "sha256:" + digest

    descriptors = [{"digest": add(layer), "mediaType": "application/vnd.oci.image.layer.v1.tar"}
                   for layer in layers]
    if manifest is None:
        manifest = {"layers": descriptors}
    digest = add(json.dumps(manifest).encode())
    if index is None:
        index = {"manifests": [{"digest": digest}]}
    (root / "index.json").write_text(json.dumps(index))
    return root


def write_layer(members: list[tarfile.TarInfo], global_headers: dict[str, str] | None = None) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.PAX_FORMAT,
                      pax_headers=global_headers) as archive:
        for member in members:
            # Six bytes of this are a valid GNU sparse 1.0 map: one block, at 0, of 1 byte.
            archive.addfile(member, io.BytesIO(b"1\n0\n1\n"[:member.size]))
    return output.getvalue()


def file_layer(size: int, headers: dict[str, str]) -> bytes:
    member = tarfile.TarInfo("a")
    member.size = size
    member.pax_headers = headers
    return write_layer([member])


def snapshot_with_header(root: Path, key: str, value: str) -> Any:
    """Snapshot a layer whose only member, a one-byte file, has this PAX header."""
    return tool.oci_snapshot(write_layout(root, [file_layer(1, {key: value})]))


def final_bytes(snapshot: Any, entries: Any, **changes: Any) -> bytes:
    return json.dumps({
        "schema": tool.SCHEMA, "arch": "amd64", "variant": "default", "basis_sha256": "0" * 64,
        "layer_artifact": "layer", "oci_manifest_digest": "sha256:" + "0" * 64, "binding": "oci-layout",
        "snapshot_sha256": tool._canonical(snapshot), "snapshot": snapshot, "entries": entries, **changes,
    }).encode()


def load_final(path: Path) -> None:
    final = tool._load_final(path)
    tool._validate_entries(final["entries"], final["snapshot"])


def parse_bytes(parser: Callable[[Path], Any], root: Path, data: bytes) -> Any:
    path = root / "input.json"
    path.write_bytes(data)
    return parser(path)


def parse_mtime(value: str) -> int:
    member = tarfile.TarInfo("a")
    member.pax_headers = {"mtime": value}
    return tool._tar_mtime_ns(member)


# Faults the tool has now, each with an input that shows it. The tool is a
# verbatim copy of projectbluefin/dakota's and follow-dakota.yml overwrites it,
# so each fix belongs there. test_known_faults fails when a fault is gone: then
# delete its line. Do not add a line for a fault that Athens can fix itself.
KNOWN_FAULTS: dict[tuple[str, str], Callable[[Path], Any]] = {
    ("RecursionError", "_read_json"): lambda root: parse_bytes(tool._read_json, root, DEEP_JSON),
    ("ValueError", "_read_json"): lambda root: parse_bytes(tool._read_json, root, LONG_INTEGER_JSON),
    ("KeyError", "_validate_entries"):
        lambda root: parse_bytes(load_final, root, final_bytes({"a": {}}, [])),
    ("TypeError", "_validate_entries"):
        lambda root: parse_bytes(load_final, root, final_bytes({"a": None}, [])),
    ("ValueError", "_tar_mtime_ns"): lambda root: parse_mtime("nan"),
    ("OverflowError", "_tar_mtime_ns"): lambda root: parse_mtime("inf"),
    ("Overflow", "_tar_mtime_ns"): lambda root: parse_mtime("1e999999"),
    ("ReadError", "oci_snapshot"): lambda root: tool.oci_snapshot(write_layout(root, [b""])),
    # tarfile lets both of these out while it reads the member's size or sparse map.
    ("ValueError", "oci_snapshot"): lambda root: snapshot_with_header(root, "GNU.sparse.map", "x"),
    ("OSError", "oci_snapshot"): lambda root: snapshot_with_header(root, "GNU.sparse.map", "0,-9999,0,1"),
    # main() does report this one cleanly: it catches OSError.
    ("FileNotFoundError", "_hash_file"): lambda root: tool.oci_snapshot(
        write_layout(root, [], index={"manifests": [{"digest": "sha256:" + "0" * 64}]})),
}


# Text as tarfile decodes it: a byte that is not UTF-8 becomes a surrogate.
tar_text = st.binary(max_size=12).map(lambda raw: raw.decode("utf-8", "surrogateescape"))
names = st.one_of(
    st.lists(st.sampled_from(["a", "b", "usr", ".", "..", "", ".wh.a", ".wh.", ".wh..wh..opq"]),
             min_size=1, max_size=4).map("/".join),
    tar_text,
)
numbers = st.one_of(
    st.decimals().map(str),
    st.sampled_from(["0", "-1.5", "1e30", "1e999999", "inf", "nan", "sNaN", "", "1_0", "x"]),
    tar_text,
)
plain_headers = st.fixed_dictionaries({}, optional={
    "mtime": numbers,
    "SCHILY.xattr.user.a": tar_text,
    "SCHILY.xattr.": tar_text,
    "freedesktopsdk.checksum.sha256": st.one_of(st.just("0" * 64), tar_text),
})
# Headers that tarfile itself acts on. Sparse sizes stay small: the tool hashes
# the holes of a sparse file, so a huge size would not fail but run without end.
sparse_integers = st.integers(-9999, 2000).map(str)
sparse_numbers = st.one_of(sparse_integers, st.sampled_from(["", "x", "1e3", "\udcff"]))
sparse_headers = st.one_of(
    # Format 0.0, 0.1 and 1.0, then any mixture.
    st.fixed_dictionaries({"GNU.sparse.size": sparse_numbers}, optional={
        "GNU.sparse.offset": sparse_numbers, "GNU.sparse.numbytes": sparse_numbers}),
    st.fixed_dictionaries({"GNU.sparse.map": st.one_of(
        st.lists(sparse_integers, min_size=1, max_size=6).map(",".join),
        st.just("0,-9999,0,1"), sparse_numbers)},  # the constant seeks to before the layer's start
        optional={"GNU.sparse.size": sparse_numbers}),
    st.fixed_dictionaries({"GNU.sparse.major": st.just("1"), "GNU.sparse.minor": st.just("0")},
                          optional={"GNU.sparse.realsize": sparse_numbers}),
    st.dictionaries(st.sampled_from(["GNU.sparse." + key for key in (
        "map", "size", "realsize", "major", "minor", "offset", "numbytes", "name")]), sparse_numbers),
)
field_headers = st.fixed_dictionaries({}, optional={
    "size": st.one_of(numbers, st.integers(-1, 6).map(str), st.sampled_from(["9" * 18, "9" * 23])),
    "uid": numbers, "gid": numbers, "path": names, "linkpath": names,
    "hdrcharset": st.sampled_from(["BINARY", "x"]),
})
json_values = st.recursive(
    st.one_of(st.none(), st.booleans(), st.integers(), st.floats(), st.text(max_size=8),
              st.sampled_from(["file", "symlink", "directory", "/a", "a", "b"])),
    lambda inner: st.one_of(st.lists(inner, max_size=3), st.dictionaries(st.text(max_size=8), inner, max_size=3)),
    max_leaves=8,
)
json_bytes = st.one_of(
    st.binary(max_size=64),
    json_values.map(lambda value: json.dumps(value).encode()),
    # Python refuses both, but not as a JSONDecodeError.
    st.sampled_from([DEEP_JSON, LONG_INTEGER_JSON]),
)


def mostly(strategy: st.SearchStrategy, other: st.SearchStrategy = json_values) -> st.SearchStrategy:
    """Mainly well-formed values, so that the fuzzer gets past the first check."""
    return st.integers(0, 7).flatmap(lambda pick: other if pick == 7 else strategy)


# tarfile refuses many of its own headers, so most members have none of them.
pax_headers = st.builds(lambda *parts: {key: value for part in parts for key, value in part.items()},
                        plain_headers, mostly(st.just({}), sparse_headers), mostly(st.just({}), field_headers))

json_paths = st.sampled_from(["a", "b", "usr/c"])
owner_entries = st.lists(mostly(st.fixed_dictionaries({
    "path": mostly(json_paths.map("/".__add__)),
    "component": mostly(st.sampled_from(["x", "y"])),
    "producer": mostly(st.just("p")),
    "interval": mostly(st.just("monthly")),
})), max_size=3)
kinds = mostly(st.sampled_from(["file", "symlink", "directory"]))
snapshots = st.dictionaries(json_paths, mostly(st.fixed_dictionaries(
    {"type": kinds}, optional={"hardlink": mostly(json_paths)})), max_size=3)


@st.composite
def basis_files(draw: st.DrawFn) -> bytes:
    data = {
        "schema": tool.SCHEMA, "layer_artifact": "layer",
        "structure": draw(mostly(st.dictionaries(json_paths, kinds, max_size=3))),
        "entries": draw(mostly(owner_entries)),
    }
    data.update(draw(mostly(st.just({}), st.dictionaries(st.sampled_from(sorted(data)), json_values))))
    return json.dumps(data).encode()


@st.composite
def final_files(draw: st.DrawFn) -> bytes:
    snapshot, entries = draw(mostly(snapshots)), draw(mostly(owner_entries))
    changes = draw(mostly(st.just({}), st.dictionaries(
        st.sampled_from(["schema", "arch", "binding", "snapshot_sha256"]), json_values)))
    return final_bytes(snapshot, entries, **changes)


@st.composite
def tar_members(draw: st.DrawFn) -> tarfile.TarInfo:
    member = tarfile.TarInfo(draw(names))
    member.type = draw(st.sampled_from([
        tarfile.REGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE, tarfile.LNKTYPE,
        tarfile.CHRTYPE, tarfile.BLKTYPE, tarfile.FIFOTYPE, b"Z",
    ]))
    member.linkname = draw(names)
    member.size = draw(st.integers(0, 6)) if member.type == tarfile.REGTYPE else 0
    member.uid = draw(st.integers(-1, 2**40))
    member.pax_headers = draw(pax_headers)
    return member


@st.composite
def tar_layers(draw: st.DrawFn) -> bytes:
    data = bytearray(write_layer(
        draw(st.lists(tar_members(), max_size=4)), draw(mostly(st.just({}), sparse_headers))))
    damage = draw(st.sampled_from(["none", "none", "header", "truncate", "bytes"]))
    if damage == "header":
        # Correct the checksum after the change, or tarfile stops there.
        start = 512 * draw(st.integers(0, len(data) // 512 - 1))
        patch = draw(st.binary(min_size=1, max_size=12))
        offset = start + draw(st.sampled_from([0, 100, 108, 124, 136, 156, 157, 257, 329, 345]))
        data[offset:offset + len(patch)] = patch
        data[start + 148:start + 156] = b" " * 8
        data[start + 148:start + 156] = b"%06o\0 " % sum(data[start:start + 512])
    elif damage == "truncate":
        del data[draw(st.integers(0, len(data))):]
    elif damage == "bytes":
        return draw(st.binary(max_size=1024))
    return bytes(data)


digests = st.one_of(st.just("sha256:" + "0" * 64), st.text(max_size=8), json_values)
descriptors = st.lists(mostly(st.fixed_dictionaries({}, optional={
    "digest": digests, "mediaType": mostly(st.just("application/vnd.oci.image.layer.v1.tar")),
})), max_size=2)


class OwnershipMetadataFuzz(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def parse(self, parser: Callable[[Path], Any], data: bytes) -> None:
        attempt(parse_bytes, parser, self.root, data)

    def snapshot(self, *args: Any) -> None:
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            attempt(tool.oci_snapshot, write_layout(Path(directory), *args))

    def test_known_faults(self) -> None:
        for number, (fault, reproduce) in enumerate(KNOWN_FAULTS.items()):
            root = self.root / str(number)
            root.mkdir()
            with self.subTest(fault=fault):
                found = None
                try:
                    reproduce(root)
                except Exception as error:  # assertRaises drops the traceback
                    found = fault_of(error)
                self.assertEqual(found, fault)

    @given(st.one_of(names, st.text()))
    def test_oci_path(self, name: str) -> None:
        path = attempt(tool._oci_path, name)
        if path:
            self.assertFalse(path.startswith("/") or ".." in path.split("/"))

    @given(numbers)
    def test_tar_mtime(self, value: str) -> None:
        attempt(parse_mtime, value)

    @given(st.dictionaries(st.one_of(tar_text, tar_text.map("SCHILY.xattr.".__add__)), tar_text))
    def test_tar_xattrs(self, headers: dict[str, str]) -> None:
        member = tarfile.TarInfo("a")
        member.pax_headers = headers
        attempt(tool._tar_xattrs, member)

    @given(json_bytes)
    def test_read_json(self, data: bytes) -> None:
        self.parse(tool._read_json, data)

    @given(st.one_of(basis_files(), json_bytes))
    def test_load_basis(self, data: bytes) -> None:
        self.parse(tool._load_basis, data)

    @given(st.one_of(final_files(), json_bytes))
    def test_load_final(self, data: bytes) -> None:
        self.parse(load_final, data)

    @given(st.lists(tar_layers(), min_size=1, max_size=3))
    def test_oci_layers(self, layers: list[bytes]) -> None:
        self.snapshot(layers)

    # Random layers seldom get as far as reading a file with such headers.
    @given(st.integers(0, 6), st.one_of(sparse_headers, field_headers))
    def test_oci_file_headers(self, size: int, headers: dict[str, str]) -> None:
        self.snapshot([file_layer(size, headers)])

    @given(st.one_of(json_values, st.fixed_dictionaries({"layers": mostly(descriptors)})))
    def test_oci_manifest(self, manifest: Any) -> None:
        self.snapshot([], manifest)

    @given(st.one_of(json_values, st.fixed_dictionaries({"manifests": mostly(descriptors)})))
    def test_oci_index(self, index: Any) -> None:
        self.snapshot([], None, index)


if __name__ == "__main__":
    unittest.main()
