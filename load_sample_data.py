import zipfile
import argparse
import os
import sys
import shutil

PROJECT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {
    "UV": {
        1: {
            "files": ["cyanine.txt", "carbocyanine.txt", "dicarbocyanine.txt"],
            "description": "UV spectra of three cyanine dyes",
        },
        2: {
            "files": ["[Cr(acac)3].txt", "[Cr(en)3][Cl]3.txt", "[Cr(H2O)4Cl2][Cl] · 2H2O.txt", "[Cr(H2O)6][NO3]3 · 3H2O.txt"],
            "description": "UV spectra of four Cr(III) complexes",
        },
    },
    "IR": {
        1: {
            "files": ["[Fe(acac)3].txt"],
            "description": "IR spectrum of tris(acetylacetonato)iron(III)",
        },
        2: {
            "files": ["Ala-Leu-OMe.txt"],
            "description": "IR spectrum of the dipeptide Ala-Leu-OMe",
        },
    },
    "NMR": {
        1: {
            "files": ["fid", "acqus"],
            "description": "¹H NMR spectrum of tridec-1-en-4-ol",
        },
        2: {
            "files": ["1"],
            "description": "¹³C NMR spectrum of tridec-1-en-4-ol",
        },
    },
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Extract sample files to process. Choose the technique and the test number."
    )
    parser.add_argument(
        "-t", "--technique",
        choices=["UV", "IR", "NMR"],
        default="UV",
        help="Choose which technique to process (default: UV)",
    )
    parser.add_argument(
        "-n", "--number",
        type=int,
        choices=[1, 2],
        default=1,
        help="Which test to run (1 or 2)",
    )
    parser.add_argument(
        "-c", "--confirm",
        choices=["y", "n"],
        default="n",
        help="Confirm deletion of existing files in the output directory (default: n)",
    )
    return parser.parse_args()


def clear_folder(destination, confirmed):
    """Empty the folder, asking for confirmation unless confirmed is True."""
    if not os.path.isdir(destination) or not os.listdir(destination):
        return
    if confirmed:
        answer = "y"
    else:
        answer = input(
            f"'{os.path.basename(destination)}' is not empty. Delete its contents? (y/n) "
        ).strip().lower()
    if answer != "y":
        sys.exit("Aborted: nothing was extracted.")
    for entry in os.listdir(destination):
        path = os.path.join(destination, entry)
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)


def extract_samples(technique, number, confirmed, archive):
    """Extract the chosen sample set into input_<technique>.

    Returns a message about what was extracted and a description of the sample.
    """
    destination = os.path.join(PROJECT_DIRECTORY, f"input_{technique}")
    files = SAMPLES[technique][number]["files"]
    description = SAMPLES[technique][number]["description"]

    # the archive is opened first, so a missing archive never empties the folder
    with zipfile.ZipFile(archive, "r") as zf:
        os.makedirs(destination, exist_ok=True)
        clear_folder(destination, confirmed)
        for file in files:
            if file == "1":  # a whole folder: extract everything inside it
                for name in zf.namelist():
                    if name.startswith("1/"):
                        zf.extract(name, destination)
            else:
                zf.extract(file, destination)

    kind = "folder" if files[0] == "1" else "file(s)"
    return f"\nExtracted {len(files)} {kind} into {os.path.basename(destination)}", description


if __name__ == "__main__":
    args = parse_args()
    archive = os.path.join(PROJECT_DIRECTORY, "archive.zip")
    try:
        message, description = extract_samples(
            args.technique, args.number, args.confirm == "y", archive
        )
    except FileNotFoundError:
        sys.exit(f"Archive not found: {archive}")
    except zipfile.BadZipFile:
        sys.exit(f"Not a valid zip archive: {archive}")
    print(message, description, sep="\n")
