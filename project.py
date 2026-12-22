import os
import sys
import modules.nmr_processing as nmr
import modules.uv_ir_processing as uv_ir


MAX_FILES = {"UV": 5, "IR": 1, "NMR": 1}
PROJECT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))


def main():
    try:
        data = collect_inputs()
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nCancelled.")

    print("\nGenerating plot...")
    notes = []
    if data["technique"] == "NMR":
        notes = process_nmr(data)
    else:
        process_uv_ir(data)

    print("Saved:", relative_path(data["output"], "output", data["technique"]))
    for note in notes:
        print("Note:", note)


def collect_inputs():
    print("Which spectroscopic technique are you analyzing?")
    while True:
        technique = input("Please enter 'UV', 'IR' or 'NMR': ").strip().upper()
        if technique in MAX_FILES:
            break

    files = ask_files(technique)
    title = ask_required("\nEnter the title of the graph: ").replace("$", r"\$")
    output = ask_output(technique)

    return {"technique": technique, "files": files, "title": title, "output": output}


def find_nmr_folders(base_folder):
    """Return every folder under base_folder that contains both 'fid' and 'acqus'."""
    folders = []
    for root, _, files in os.walk(base_folder):
        if "fid" in files and "acqus" in files:
            folders.append(os.path.abspath(root))
    return folders


def find_spectrum_files(base_folder):
    """Return the .txt files directly inside base_folder, sorted by path."""
    found = []
    for entry in os.scandir(base_folder):
        if entry.is_file() and os.path.splitext(entry.path)[1].lower() == ".txt":
            found.append(entry.path)
    return sorted(found)


def relative_path(path, kind, technique):
    """Shorten a path so it starts at the 'input_<technique>' or 'output_<technique>' folder.

    kind is either 'input' or 'output'. Raises ValueError if that folder is not in the path.
    """
    parts = os.path.normpath(path).split(os.sep)
    index = parts.index(f"{kind}_{technique}")
    return os.path.join(*parts[index:])


def ask_files(technique):
    directory = os.path.join(PROJECT_DIRECTORY, f"input_{technique}")
    os.makedirs(directory, exist_ok=True)
    limit = MAX_FILES[technique]

    files = []
    if technique == "NMR":
        while True:
            print(f"\nPlace the 'fid' and 'acqus' files, or the whole folder you want to analyze, in the 'input_{technique}' folder.")
            input("Press Enter when you are ready to continue: ")
            folders = find_nmr_folders(directory)
            if len(folders) == 0:
                print("⚠ No folder containing both 'fid' and 'acqus' files was found.")
                continue
            elif len(folders) > limit:
                print("⚠ More than one folder containing 'fid' and 'acqus' files was found. Please keep only one.")
                continue
            else:
                folder = folders[0]
                shown = relative_path(folder, "input", technique)
                break
        print("\nFolder containing 'fid' and 'acqus' files found:", shown)
        answer = input("Use the folder name as the sample name? (y/n) ").strip().lower()
        if answer == "y":
            sample = os.path.basename(os.path.normpath(folder))
        else:
            sample = ask_required("Sample name: ")
        files.append({"path": folder, "sample": sample.replace("$", r"\$")})

    else:  # UV / IR
        while True:
            print(f"\nPlace the files you want to analyze (.txt format, maximum {limit}) in the 'input_{technique}' folder.")
            input("Press Enter when you are ready to continue: ")

            found = find_spectrum_files(directory)
            count = len(found)
            if count == 0:
                print("⚠ No valid .txt files were found.")
                continue
            elif count > limit:
                print(f"⚠ More than {limit} valid files were found. Please keep at most {limit}.")
                continue
            else:
                break
        print(f"\nFound {count} file(s):")
        for path in found:
            print("• ", relative_path(path, "input", technique))
        answer = input("Use the file names as sample names? (y/n) ").strip().lower()
        for path in found:
            if answer == "y":
                sample = os.path.splitext(os.path.basename(path))[0]
            else:
                sample = ask_required(f"Sample name for {relative_path(path, 'input', technique)}: ")
            files.append({"path": path, "sample": sample.replace("$", r"\$")})

    return files


def ask_output(technique):
    directory = os.path.join(PROJECT_DIRECTORY, f"output_{technique}")
    os.makedirs(directory, exist_ok=True)
    while True:
        # basename() keeps the image inside the output folder, even if a path is typed
        name = os.path.basename(ask_required("\nEnter a name for the output image (without extension): "))
        if name:
            break
    count = 0
    while True:
        file = f"{name}.png" if count == 0 else f"{name}_{count}.png"
        output = os.path.join(directory, file)
        if not os.path.exists(output):
            return output
        count += 1


def ask_required(prompt):
    """Ask until the user types something that is not empty."""
    while True:
        answer = input(prompt).strip()
        if answer:
            return answer


def process_nmr(data):
    try:
        dic, raw = nmr.read_fid(data["files"][0]["path"])
        spectrum = nmr.process_fid(raw)
        ppm = nmr.ppm_axis(dic, raw, spectrum.size)
    except (KeyError, ValueError, OSError) as e:
        sys.exit(f"\nCould not process this NMR experiment: {e}")
    nucleus = dic.get("acqus", {}).get("NUC1", "").strip("<> ")  # '1H' or '13C'
    nmr.create_graph(ppm, spectrum, nucleus, data["output"], data["files"][0]["sample"], data["title"])

    notes = []
    if not nmr.is_referenced(dic):
        notes.append(
            "no 'procs' file found in the experiment folder, so the ppm axis is not referenced "
            "and peak positions may be slightly shifted. Use the whole experiment folder to avoid this."
        )
    return notes


def process_uv_ir(data):
    spectra = []
    for file in data["files"]:
        x_values, y_values = uv_ir.read_file(file["path"], data["technique"])
        spectra.append((x_values, y_values, file["sample"]))
    uv_ir.create_graph(spectra, data["output"], data["technique"], data["title"])


if __name__ == "__main__":
    main()
