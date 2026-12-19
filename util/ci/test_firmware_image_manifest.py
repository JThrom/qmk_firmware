import hashlib
import unittest

from firmware_image_manifest import create_manifest, parse_flash_bounds


class ParseFlashBoundsTests(unittest.TestCase):
    def test_reads_exclusive_linker_bounds(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        self.assertEqual(parse_flash_bounds(linker_map), (0x10000000, 0x10000004))

    def test_requires_both_symbols(self):
        with self.assertRaisesRegex(ValueError, "missing linker symbol"):
            parse_flash_bounds("0x10000000 __flash_binary_start = .")

    def test_rejects_duplicate_symbols(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        with self.assertRaisesRegex(ValueError, "duplicate linker symbol"):
            parse_flash_bounds(linker_map)

    def test_rejects_nonpositive_range(self):
        linker_map = """
                0x10000004 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        with self.assertRaisesRegex(ValueError, "greater than"):
            parse_flash_bounds(linker_map)


class CreateManifestTests(unittest.TestCase):
    def test_hashes_raw_bin_and_optional_uf2(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        raw_bin = bytes((1, 2, 3, 4))
        uf2 = b"test uf2"
        manifest = create_manifest(
            "LH", linker_map, raw_bin, "left.bin", 0x10000004, uf2, "left.uf2"
        )

        self.assertEqual(manifest["executable_flash"]["size_bytes"], 4)
        self.assertEqual(manifest["executable_flash"]["start"], "0x10000000")
        self.assertEqual(manifest["executable_flash"]["end_exclusive"], "0x10000004")
        self.assertEqual(manifest["raw_bin"]["sha256"], hashlib.sha256(raw_bin).hexdigest())
        self.assertEqual(manifest["uf2"]["sha256"], hashlib.sha256(uf2).hexdigest())

    def test_rejects_binary_size_mismatch(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        with self.assertRaisesRegex(ValueError, "does not match linker range"):
            create_manifest("RH", linker_map, b"short", "right.bin", 0x10000004)

    def test_rejects_image_overlapping_mutable_storage(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        with self.assertRaisesRegex(ValueError, "overlaps mutable flash storage"):
            create_manifest("RH", linker_map, bytes(4), "right.bin", 0x10000003)

    def test_requires_uf2_name_when_uf2_is_present(self):
        linker_map = """
                0x10000000 __flash_binary_start = .
                0x10000004 __flash_binary_end = .
        """
        with self.assertRaisesRegex(ValueError, "uf2_name is required"):
            create_manifest("RH", linker_map, bytes(4), "right.bin", 0x10000004, b"uf2")


if __name__ == "__main__":
    unittest.main()
