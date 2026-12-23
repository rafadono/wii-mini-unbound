import csv
import json
import unittest
from pathlib import Path


class PreliminaryBomTests(unittest.TestCase):
    def test_bom_rows_have_unique_designators_and_explicit_unverified_status(self):
        bom_path = Path(__file__).resolve().parents[3] / "hardware" / "main-pcb" / "bom.csv"
        with bom_path.open(newline="", encoding="utf-8") as bom_file:
            rows = list(csv.DictReader(bom_file))

        self.assertGreater(len(rows), 20)
        designators = [row["Designator"] for row in rows]
        self.assertEqual(len(designators), len(set(designators)))
        self.assertTrue(all(row["MPN"] for row in rows))
        self.assertTrue(all(row["Status"] == "Specification only" for row in rows))

    def test_root_schematic_references_all_functional_sheets(self):
        project_dir = Path(__file__).resolve().parents[3] / "hardware" / "main-pcb"
        root_schematic = (project_dir / "main-pcb.kicad_sch").read_text(encoding="utf-8")
        sheet_names = (
            "01_Power.kicad_sch",
            "02_USB_Storage.kicad_sch",
            "03_RP2350_Video_GC.kicad_sch",
            "04_Control_Thermal.kicad_sch",
        )

        for sheet_name in sheet_names:
            with self.subTest(sheet=sheet_name):
                self.assertIn(f'"{sheet_name}"', root_schematic)
                self.assertTrue((project_dir / sheet_name).is_file())

    def test_kicad_project_settings_are_valid_json(self):
        project_file = Path(__file__).resolve().parents[3] / "hardware" / "main-pcb" / "main-pcb.kicad_pro"

        project = json.loads(project_file.read_text(encoding="utf-8"))

        self.assertEqual(project["meta"]["filename"], "main-pcb.kicad_pro")


if __name__ == "__main__":
    unittest.main()
