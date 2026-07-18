"""Exploratory analysis of the Indonesian earthquake catalog (USGS, 2015-2026).

Reads data/indonesia_earthquakes.csv (produced by src/fetch_data.py) and writes:
  - six figures to reports/figures/
  - the ten strongest events to reports/top_events.csv
  - key statistics to stdout

Usage:
    py -3.12 src/analysis.py
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

# --- Paths --------------------------------------------------------------------

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(PROJECT_ROOT, "data", "indonesia_earthquakes.csv")
FIGURE_DIR = os.path.join(PROJECT_ROOT, "reports", "figures")
TOP_EVENTS_PATH = os.path.join(PROJECT_ROOT, "reports", "top_events.csv")

# --- Visual style (single-hue blue system on a light surface) ------------------

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"

BLUE = "#2a78d6"          # primary series color
BLUE_LIGHT = "#9ec5f4"    # light step of the same ramp (partial-year / context)
BLUE_DARK = "#104281"     # dark step for emphasis

# Sequential blue ramp used for continuous magnitude encodings (depth, density).
# Starts at a mid-light step so the lightest mark still reads on the surface.
SEQ_BLUES = LinearSegmentedColormap.from_list(
    "seq_blues",
    ["#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6",
     "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"],
)

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
    "font.size": 10,
    "text.color": INK,
    "axes.edgecolor": BASELINE,
    "axes.labelcolor": INK_SECONDARY,
    "axes.titlecolor": INK,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlepad": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": INK_MUTED,
    "ytick.color": INK_MUTED,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.frameon": False,
    "legend.fontsize": 9,
})


def save(fig: plt.Figure, name: str) -> None:
    path = os.path.join(FIGURE_DIR, name)
    fig.savefig(path)
    plt.close(fig)
    print(f"  saved {os.path.relpath(path, PROJECT_ROOT)}")


# --- Load ----------------------------------------------------------------------

def load_catalog() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["time"])
    df = df.dropna(subset=["mag", "depth", "latitude", "longitude"])
    df["time"] = df["time"].dt.tz_localize(None)  # all timestamps are UTC
    df["year"] = df["time"].dt.year
    df["month"] = df["time"].dt.to_period("M")
    return df


# --- Figure 1: events per year ---------------------------------------------------

def plot_events_per_year(df: pd.DataFrame, partial_year: int) -> pd.Series:
    counts = df.groupby("year").size()

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [BLUE_LIGHT if year == partial_year else BLUE for year in counts.index]
    ax.bar(counts.index, counts.values, color=colors, width=0.72)

    peak_year = counts.idxmax()
    ax.annotate(
        f"{counts[peak_year]}",
        xy=(peak_year, counts[peak_year]),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center",
        fontsize=9,
        fontweight="bold",
        color=INK,
    )
    last = counts.index.max()
    if last == partial_year:
        ax.annotate(
            "partial year",
            xy=(partial_year, counts[partial_year]),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            fontsize=8,
            color=INK_MUTED,
        )

    ax.set_title("Earthquakes (M >= 4.5) in the Indonesian region per year")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of events")
    ax.set_xticks(counts.index)
    ax.grid(axis="x", visible=False)
    save(fig, "events_per_year.png")
    return counts


# --- Figure 2: magnitude distribution -------------------------------------------

def plot_magnitude_distribution(df: pd.DataFrame) -> None:
    bins = np.arange(4.5, df["mag"].max() + 0.2, 0.1)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(df["mag"], bins=bins, color=BLUE, edgecolor=SURFACE, linewidth=0.4)
    ax.set_yscale("log")
    ax.set_title("Magnitude distribution (log frequency scale)")
    ax.set_xlabel("Moment magnitude")
    ax.set_ylabel("Number of events (log scale)")
    ax.grid(axis="x", visible=False)

    median_mag = df["mag"].median()
    ax.axvline(median_mag, color=INK_SECONDARY, linewidth=1.2, linestyle="--")
    ax.annotate(
        f"median M{median_mag:.1f}",
        xy=(median_mag, ax.get_ylim()[1]),
        xytext=(6, -14),
        textcoords="offset points",
        fontsize=9,
        color=INK_SECONDARY,
    )
    save(fig, "magnitude_distribution.png")


# --- Figure 3: Gutenberg-Richter -------------------------------------------------

def plot_gutenberg_richter(df: pd.DataFrame) -> dict:
    """Fit the Gutenberg-Richter relation log10 N(>=M) = a - bM."""
    mags = np.round(np.arange(4.5, df["mag"].max() + 0.05, 0.1), 1)
    cum_counts = np.array([(df["mag"] >= m).sum() for m in mags])

    # Fit only where the cumulative count is statistically meaningful.
    fit_mask = cum_counts >= 10
    x_fit = mags[fit_mask]
    y_fit = np.log10(cum_counts[fit_mask])
    slope, intercept = np.polyfit(x_fit, y_fit, 1)
    b_value = -slope
    a_value = intercept

    # Standard error of the slope from the fit residuals.
    residuals = y_fit - (intercept + slope * x_fit)
    dof = len(x_fit) - 2
    slope_se = np.sqrt(
        (residuals ** 2).sum() / dof / ((x_fit - x_fit.mean()) ** 2).sum()
    )

    # Maximum-likelihood estimate (Aki, 1965) as a cross-check.
    mc = 4.5
    bin_width = 0.1
    b_mle = np.log10(np.e) / (df["mag"].mean() - (mc - bin_width / 2))

    fig, ax = plt.subplots(figsize=(9, 5.5))
    positive = cum_counts > 0
    ax.scatter(
        mags[positive],
        cum_counts[positive],
        s=26,
        facecolors="none",
        edgecolors=BLUE,
        linewidths=1.4,
        label="Observed cumulative count",
        zorder=3,
    )
    fit_line_x = np.array([x_fit.min(), x_fit.max()])
    ax.plot(
        fit_line_x,
        10 ** (intercept + slope * fit_line_x),
        color=INK_SECONDARY,
        linewidth=1.6,
        linestyle="--",
        label=f"Least-squares fit (b = {b_value:.2f} +/- {slope_se:.2f})",
        zorder=2,
    )
    ax.set_yscale("log")
    ax.set_title("Gutenberg-Richter frequency-magnitude relation")
    ax.set_xlabel("Magnitude M")
    ax.set_ylabel("Cumulative number of events N(>=M), log scale")
    ax.legend(loc="upper right")
    ax.annotate(
        f"log10 N = {a_value:.2f} - {b_value:.2f} M",
        xy=(0.04, 0.08),
        xycoords="axes fraction",
        fontsize=10,
        color=INK_SECONDARY,
    )
    save(fig, "gutenberg_richter.png")

    return {
        "b_lsq": b_value,
        "b_lsq_se": slope_se,
        "a": a_value,
        "b_mle": b_mle,
    }


# --- Figure 4: depth ---------------------------------------------------------------

def plot_depth(df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))

    # Panel A: depth histogram
    bins = np.arange(0, df["depth"].max() + 25, 25)
    ax1.hist(df["depth"], bins=bins, color=BLUE, edgecolor=SURFACE, linewidth=0.4)
    ax1.set_yscale("log")
    ax1.set_title("Hypocenter depth distribution")
    ax1.set_xlabel("Depth (km)")
    ax1.set_ylabel("Number of events (log scale)")
    ax1.grid(axis="x", visible=False)
    for boundary, label in [(70, "shallow | intermediate"), (300, "intermediate | deep")]:
        ax1.axvline(boundary, color=BASELINE, linewidth=1.0, linestyle=":")
        ax1.annotate(
            label,
            xy=(boundary, ax1.get_ylim()[1]),
            xytext=(4, -12),
            textcoords="offset points",
            fontsize=7.5,
            color=INK_MUTED,
        )

    # Panel B: depth vs magnitude density
    hb = ax2.hexbin(
        df["mag"],
        df["depth"],
        gridsize=42,
        cmap=SEQ_BLUES,
        bins="log",
        mincnt=1,
        linewidths=0.2,
        edgecolors=SURFACE,
    )
    ax2.invert_yaxis()  # depth increases downward, as in a cross-section
    ax2.set_title("Depth vs magnitude (event density)")
    ax2.set_xlabel("Magnitude M")
    ax2.set_ylabel("Depth (km), increasing downward")
    ax2.grid(visible=False)
    cbar = fig.colorbar(hb, ax=ax2, shrink=0.9, pad=0.02)
    cbar.set_label("Events per cell (log scale)", color=INK_SECONDARY, fontsize=9)
    cbar.ax.tick_params(color=INK_MUTED, labelcolor=INK_MUTED, labelsize=8)
    cbar.outline.set_edgecolor(BASELINE)

    fig.tight_layout()
    save(fig, "depth_profile.png")


# --- Figure 5: spatial map -----------------------------------------------------------

def plot_spatial_map(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(14, 7))

    sizes = 3.0 * 2.2 ** (df["mag"] - 4.5)
    sc = ax.scatter(
        df["longitude"],
        df["latitude"],
        c=df["depth"],
        s=sizes,
        cmap=SEQ_BLUES,
        alpha=0.65,
        edgecolors=SURFACE,
        linewidths=0.25,
    )
    ax.set_aspect("equal")
    ax.set_xlim(94, 142)
    ax.set_ylim(-12, 7)
    ax.set_title(
        "Epicenters, 2015-2026: color = hypocenter depth, size = magnitude"
    )
    ax.set_xlabel("Longitude (deg E)")
    ax.set_ylabel("Latitude (deg N)")

    cbar = fig.colorbar(sc, ax=ax, shrink=0.85, pad=0.015)
    cbar.set_label("Depth (km)", color=INK_SECONDARY, fontsize=9)
    cbar.ax.tick_params(color=INK_MUTED, labelcolor=INK_MUTED, labelsize=8)
    cbar.outline.set_edgecolor(BASELINE)

    # Rough geographic annotations (no basemap needed: the seismicity itself
    # traces the plate boundaries).
    annotations = [
        (97.5, 3.8, "SUMATRA"),
        (110.0, -6.6, "JAVA"),
        (114.0, 0.8, "BORNEO"),
        (121.5, -0.6, "SULAWESI"),
        (127.5, -5.2, "BANDA SEA"),
        (138.5, -3.2, "NEW GUINEA"),
        (104.0, -8.5, "Sunda (Java) Trench"),
    ]
    for lon, lat, label in annotations:
        style = "italic" if "Trench" in label else "normal"
        ax.annotate(
            label,
            xy=(lon, lat),
            ha="center",
            fontsize=8,
            style=style,
            color=INK_MUTED,
            zorder=5,
        )

    # Size legend for magnitude classes.
    handles = [
        Line2D(
            [], [],
            marker="o",
            linestyle="none",
            markersize=np.sqrt(3.0 * 2.2 ** (m - 4.5)),
            markerfacecolor="none",
            markeredgecolor=INK_SECONDARY,
            markeredgewidth=1.0,
            label=f"M {m:.1f}",
        )
        for m in (4.5, 5.5, 6.5, 7.5)
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        title="Magnitude",
        title_fontsize=9,
        labelcolor=INK_SECONDARY,
        borderpad=0.9,
        labelspacing=0.8,
    )
    ax.get_legend().get_title().set_color(INK_SECONDARY)

    save(fig, "spatial_map.png")


# --- Figure 6: monthly temporal pattern ------------------------------------------------

def plot_monthly(df: pd.DataFrame) -> pd.Series:
    monthly = df.groupby("month").size()
    monthly.index = monthly.index.to_timestamp()
    rolling = monthly.rolling(12, center=True).mean()

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(
        monthly.index,
        monthly.values,
        color=BLUE_LIGHT,
        linewidth=1.2,
        label="Events per month",
    )
    ax.plot(
        rolling.index,
        rolling.values,
        color=BLUE_DARK,
        linewidth=2.0,
        label="12-month rolling mean",
    )

    peak = monthly.idxmax()
    ax.annotate(
        f"{monthly.max()} events\n{peak.strftime('%b %Y')}",
        xy=(peak, monthly.max()),
        xytext=(-8, -10),
        textcoords="offset points",
        ha="right",
        fontsize=8.5,
        color=INK_SECONDARY,
    )

    ax.set_title("Monthly seismicity (M >= 4.5), 2015-2026")
    ax.set_xlabel("Date")
    ax.set_ylabel("Events per month")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    save(fig, "monthly_activity.png")
    return monthly


# --- Top events table --------------------------------------------------------------

def export_top_events(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    top = (
        df.nlargest(n, "mag")
        .loc[:, ["time", "mag", "place", "depth", "latitude", "longitude"]]
        .rename(
            columns={
                "time": "date_utc",
                "mag": "magnitude",
                "depth": "depth_km",
            }
        )
        .reset_index(drop=True)
    )
    top["date_utc"] = top["date_utc"].dt.strftime("%Y-%m-%d %H:%M:%S")
    top.to_csv(TOP_EVENTS_PATH, index=False)
    print(f"  saved {os.path.relpath(TOP_EVENTS_PATH, PROJECT_ROOT)}")
    return top


# --- Main ---------------------------------------------------------------------------

def main() -> None:
    os.makedirs(FIGURE_DIR, exist_ok=True)

    df = load_catalog()
    partial_year = df["year"].max()

    print("Generating figures ...")
    yearly = plot_events_per_year(df, partial_year)
    plot_magnitude_distribution(df)
    gr = plot_gutenberg_richter(df)
    plot_depth(df)
    plot_spatial_map(df)
    monthly = plot_monthly(df)
    top = export_top_events(df)

    shallow = (df["depth"] < 70).mean() * 100
    intermediate = ((df["depth"] >= 70) & (df["depth"] < 300)).mean() * 100
    deep = (df["depth"] >= 300).mean() * 100
    largest = df.loc[df["mag"].idxmax()]
    full_years = yearly.drop(partial_year, errors="ignore")

    print("\n================ KEY STATISTICS ================")
    print(f"Total events (M >= 4.5):    {len(df)}")
    print(f"Catalog span:               {df['time'].min():%Y-%m-%d} to {df['time'].max():%Y-%m-%d}")
    print(f"Events per full year:       mean {full_years.mean():.0f} "
          f"(min {full_years.min()} in {full_years.idxmin()}, "
          f"max {full_years.max()} in {full_years.idxmax()})")
    print("\nEvents per year:")
    for year, count in yearly.items():
        suffix = " (partial)" if year == partial_year else ""
        print(f"  {year}: {count}{suffix}")
    print(f"\nBusiest month:              {monthly.idxmax():%B %Y} ({monthly.max()} events)")
    print(f"Largest event:              M{largest['mag']:.1f} - {largest['place']}")
    print(f"                            {largest['time']:%Y-%m-%d %H:%M} UTC, "
          f"depth {largest['depth']:.0f} km")
    print(f"\nMedian magnitude:           M{df['mag'].median():.1f}")
    print(f"Median depth:               {df['depth'].median():.0f} km")
    print(f"Depth classes:              shallow (<70 km) {shallow:.1f}%, "
          f"intermediate (70-300 km) {intermediate:.1f}%, deep (>300 km) {deep:.1f}%")
    print(f"\nGutenberg-Richter b-value:  {gr['b_lsq']:.2f} +/- {gr['b_lsq_se']:.2f} (least squares)")
    print(f"                            {gr['b_mle']:.2f} (Aki maximum likelihood)")
    print(f"G-R a-value:                {gr['a']:.2f}")
    print("\nTop 10 strongest events:")
    print(top.to_string(index=False))


if __name__ == "__main__":
    main()
