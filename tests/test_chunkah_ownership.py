from __future__ import annotations

import importlib.util
import io
import json
import sys
import tarfile
import types
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "chunkah-ownership.py"


class ElementError(Exception):
    pass


class DirectoryError(Exception):
    pass


def load_plugin():
    buildstream = types.ModuleType("buildstream")
    buildstream.Element = type("Element", (), {})
    buildstream.ElementError = ElementError
    storage = types.ModuleType("buildstream.storage")
    directory = types.ModuleType("buildstream.storage.directory")
    directory.DirectoryError = DirectoryError
    directory.FileType = object
    modules = {
        "buildstream": buildstream,
        "buildstream.storage": storage,
        "buildstream.storage.directory": directory,
    }
    with mock.patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location("chunkah_ownership", PLUGIN)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class FakeDirectory:
    def __init__(self, name, payload):
        self.name, self.payload = name, payload

    def open_directory(self, *_args, **_kwargs):
        return self

    def export_to_tar(self, archive, _path):
        data = self.payload.encode()
        info = tarfile.TarInfo(self.name)
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))


class InheritClaimsTest(unittest.TestCase):
    def inherit(self, payload):
        module = load_plugin()
        element = module.ChunkahOwnershipElement.__new__(module.ChunkahOwnershipElement)
        element.metadata_path = "ownership.json"
        element.inherit_from = []
        element._metadata = [types.SimpleNamespace(name="dep.bst")]
        return element._inherit_claims(FakeDirectory("ownership.json", payload), {})

    def test_non_object_json_raises_element_error(self):
        for payload in ("[1,2]", '"x"'):
            with self.subTest(payload=payload), self.assertRaises(ElementError):
                self.inherit(payload)

    def test_non_string_path_raises_element_error(self):
        entry = {"path": 5, "component": "a", "producer": "b", "interval": "weekly"}
        with self.assertRaises(ElementError):
            self.inherit(json.dumps({"schema": 3, "entries": [entry]}))

    def test_valid_document(self):
        self.assertEqual(self.inherit(json.dumps({"schema": 3, "entries": []})), {})


if __name__ == "__main__":
    unittest.main()
