import csv
import os
import sys
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, MaxNLocator, AutoMinorLocator


PALETTE = [
    ("#111111", "-"),   # charcoal black - solid
    ("#0066CC", "--"),  # cobalt blue - dashed
    ("#D55E00", "-."),  # burnt orange - dash-dot
    ("#007A5E", ":"),   # forest green - dotted
    ("#AA2277", "-"),   # saturated magenta - solid
]


def read_file(path, technique):
    """Read a UV or IR export and return two lists: x values and y values.

    Instruments write headers of different lengths, so every row before the
    first numeric pair is treated as header and skipped.
    """
    x_values, y_values = [], []
    delimiter = "," if technique == "UV" else "\t"
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for row in csv.reader(f, delimiter=delimiter):
                try:
                    x, y = float(row[0].strip().replace(",", ".")), float(row[1].strip().replace(",", "."))
                except (IndexError, ValueError):
                    if x_values:  # a bad row after the data has started
                        raise
                    continue  # still in the header
                x_values.append(x)
                y_values.append(y)
    except (OSError, csv.Error, IndexError, ValueError) as exc:
        sys.exit(f"Error reading file '{os.path.basename(path)}': {exc}")
    if not x_values:
        sys.exit(f"Error reading file '{os.path.basename(path)}': no numeric data found")
    return x_values, y_values


def create_graph(spectra, output, technique, title="UV/IR spectrum", palette=PALETTE):
    """Plot one or more spectra, given as (x_values, y_values, label) tuples, and save a PNG."""
    fig, ax = plt.subplots()
    line_width = 1.1 if technique == "UV" else 0.6
    for (color, linestyle), (x_values, y_values, label) in zip(palette, spectra):
        ax.plot(x_values, y_values, color=color, linestyle=linestyle, linewidth=line_width, label=label)
    ax.legend()

    ax.set_title(title)
    ax.set_xlabel("Wavelength (nm)" if technique == "UV" else "Wavenumber (cm⁻¹)")
    ax.set_ylabel("Absorbance (Abs.)" if technique == "UV" else "Transmittance (%T)")

    if technique == "UV":
        ax.xaxis.set_major_locator(MaxNLocator(nbins=10, steps=[1, 2, 5, 10]))
        ax.xaxis.set_minor_locator(AutoMinorLocator(2))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    else:  # IR
        ax.invert_xaxis()
        min_transmittance = min(spectra[0][1])
        y_min = max(0, min_transmittance - 5) if min_transmittance >= 50 else min(0, min_transmittance - 5)
        y_max = max(100, max(spectra[0][1]) + 5)
        ax.set_ylim(y_min, y_max)
        ax.xaxis.set_major_locator(MultipleLocator(500))
        ax.xaxis.set_minor_locator(MultipleLocator(250))
        ax.yaxis.set_major_locator(MultipleLocator(20))
        ax.yaxis.set_minor_locator(MultipleLocator(10))
    ax.grid(True, which="major", linestyle="-", linewidth=0.6, alpha=0.6)
    ax.grid(True, which="minor", linestyle=":", linewidth=0.5, alpha=0.4)
    ax.grid(True)

    fig.savefig(output, dpi=600, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
