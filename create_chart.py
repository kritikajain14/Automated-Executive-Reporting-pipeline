import pandas as pd
try:
    import matplotlib  # type: ignore
    # Use a non-interactive backend to avoid GUI/backend import issues in headless
    # environments.
    matplotlib.use("Agg")
    # Import pyplot via importlib after setting the backend to avoid
    # backend-selection issues in some environments and to make the import
    # resolution more robust for static analyzers.
    import importlib
    plt = importlib.import_module("matplotlib.pyplot")
except Exception as e:  # pragma: no cover - module import fallback
    raise ImportError(
        "matplotlib is required to run this script. Install it with `pip install matplotlib`."
    ) from e
from pathlib import Path

# ---------------------------------------------------------
# Paths
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "output/weekly_sales.csv"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "revenue_trend.png"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------
# Load data
# ---------------------------------------------------------

df = pd.read_csv(DATA_FILE)

df["week_start"] = pd.to_datetime(df["week_start"])

# ---------------------------------------------------------
# Aggregate weekly revenue
# ---------------------------------------------------------

weekly_revenue = (
    df.groupby("week_start", as_index=False)["revenue"]
    .sum()
    .sort_values("week_start")
)

# ---------------------------------------------------------
# Northeast revenue
# ---------------------------------------------------------

northeast = (
    df[df["region"] == "Northeast"]
    .groupby("week_start", as_index=False)["revenue"]
    .sum()
    .sort_values("week_start")
)

# ---------------------------------------------------------
# Find anomaly window
#
# The NovaWell dataset contains a Northeast disruption.
# We identify unusually low Northeast weeks automatically
# instead of hardcoding dates.
# ---------------------------------------------------------

# Calculate a trailing 4-week average for Northeast revenue
northeast["baseline"] = (
    northeast["revenue"]
    .rolling(window=4, min_periods=1)
    .mean()
)

# Compare each week with its previous 4-week baseline
northeast["previous_4_week_avg"] = (
    northeast["revenue"]
    .shift(1)
    .rolling(window=4, min_periods=1)
    .mean()
)

# Flag weeks where revenue is >15% below previous 4-week average
northeast["anomaly"] = (
    northeast["revenue"]
    < northeast["previous_4_week_avg"] * 0.85
)

# Get anomaly dates
anomaly_dates = northeast.loc[
    northeast["anomaly"], "week_start"
]

# ---------------------------------------------------------
# Create chart
# ---------------------------------------------------------

fig, ax = plt.subplots(figsize=(12, 6))

# Overall revenue
ax.plot(
    weekly_revenue["week_start"],
    weekly_revenue["revenue"],
    marker="o",
    linewidth=2,
    label="Total Revenue"
)

# ---------------------------------------------------------
# Shade anomaly window
# ---------------------------------------------------------

if not anomaly_dates.empty:

    anomaly_start = anomaly_dates.min()

    anomaly_end = anomaly_dates.max()

    ax.axvspan(
        anomaly_start,
        anomaly_end + pd.Timedelta(days=7),
        alpha=0.2,
        label="Northeast Anomaly"
    )

# ---------------------------------------------------------
# Formatting
# ---------------------------------------------------------

ax.set_title(
    "NovaWell Weekly Revenue Trend",
    fontsize=16,
    fontweight="bold"
)

ax.set_xlabel("Week")

ax.set_ylabel("Revenue ($)")

ax.grid(
    True,
    alpha=0.25
)

ax.legend()

plt.xticks(
    rotation=45,
    ha="right"
)

# Format revenue axis
ax.get_yaxis().set_major_formatter(
    plt.FuncFormatter(
        lambda x, p: f"${x:,.0f}"
    )
)

plt.tight_layout()

# ---------------------------------------------------------
# Save chart
# ---------------------------------------------------------

plt.savefig(
    OUTPUT_FILE,
    dpi=200,
    bbox_inches="tight"
)

plt.close()

print(f"Chart created successfully:")
print(OUTPUT_FILE)

if not anomaly_dates.empty:
    print(
        f"Anomaly window: "
        f"{anomaly_start.date()} → "
        f"{anomaly_end.date()}"
    )
else:
    print("No anomaly window detected.")