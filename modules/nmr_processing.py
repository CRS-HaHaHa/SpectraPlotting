import contextlib
import io
import warnings
import nmrglue as ng
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

PALETTE = [
    ("#111111", "-"),   # charcoal black - solid
    ("#0066CC", "--"),  # cobalt blue - dashed
    ("#D55E00", "-."),  # burnt orange - dash-dot
    ("#007A5E", ":"),   # forest green - dotted
    ("#AA2277", "-"),   # saturated magenta - solid
]


def read_fid(folder):
    """Read the raw FID and the instrument parameters from a Bruker folder."""
    dic, data = ng.bruker.read(folder, read_pulseprogram=False)
    data = ng.bruker.remove_digital_filter(dic, data)
    return dic, data


def process_fid(data):
    """FID -> spectrum: zero filling, Fourier transform and automatic phase correction."""
    data = ng.proc_base.zf_size(data, data.size * 4)
    data = ng.proc_base.fft(data)
    with contextlib.redirect_stdout(io.StringIO()):
        data = ng.proc_autophase.autops(data, "acme")
    return ng.proc_base.di(data)


def is_referenced(dic):
    """True if the experiment has a 'procs' file, so the ppm axis uses the spectrometer's referencing."""
    return "procs" in dic


def ppm_axis(dic, raw, spectrum_size):
    """Return the chemical shift axis (ppm) for a spectrum of spectrum_size points."""
    with warnings.catch_warnings():
        # the same condition is reported to the user by is_referenced()
        warnings.filterwarnings("ignore", message="The chemical shift referencing")
        udic = ng.bruker.guess_udic(dic, raw)
    udic[0]["size"] = spectrum_size  # match the size after zero filling
    uc = ng.fileio.fileiobase.uc_from_udic(udic, dim=0)
    return uc.ppm_scale()


def create_graph(ppm, spectrum, nucleus, output, sample, title="NMR spectrum", palette=PALETTE):
    """Plot an NMR spectrum and save a PNG. nucleus is '1H' or '13C' and sets the x range."""
    fig, ax = plt.subplots()
    ax.plot(ppm[::-1], spectrum, linewidth=0.6, color=palette[0][0], linestyle=palette[0][1], label=sample)
    ax.legend()

    ax.set_title(title)
    ax.set_xlabel("Chemical shift (ppm)")
    ax.set_ylabel("Intensity (a.u.)")
    ax.set_yticks([])  # hide the y ticks and numbers

    if nucleus == "13C":
        ax.set_xlim(220, 0)  # from 220 ppm (left) to 0 ppm (right)
        ax.xaxis.set_major_locator(MultipleLocator(20))
        ax.xaxis.set_minor_locator(MultipleLocator(10))
    else:  # 1H
        ax.set_xlim(12, 0)  # from 12 ppm (left) to 0 ppm (right)
        ax.xaxis.set_major_locator(MultipleLocator(1.0))
        ax.xaxis.set_minor_locator(MultipleLocator(0.5))
    ax.grid(True, which="major", linestyle="-", linewidth=0.6, alpha=0.6)
    ax.grid(True, which="minor", axis="x", linestyle=":", linewidth=0.5, alpha=0.4)
    ax.grid(True)

    fig.savefig(output, dpi=600, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
