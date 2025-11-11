import os
import LayoutEditorAPI


OUTPUT_DIR = "schematic_plan"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "RFID_TIN_layout.bmp")


if not os.path.exists(OUTPUT_DIR):
    os.mkdir(OUTPUT_DIR)
LayoutEditorAPI.DumpLayoutImage(OUTPUT_FILE)

os.startfile(OUTPUT_DIR)
