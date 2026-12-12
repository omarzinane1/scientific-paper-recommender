"""Non-interactive aggregate charts; never plot individual identifiers."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns


def make_figures(summary, out_dir, dpi=150, fmt="png", minimum=10):
    out_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    created = []

    def bars(name, title, labels, values, ylabel):
        # Withhold a whole chart if a nonzero category falls below the disclosure threshold.
        if not values or any(v is None or 0 < v < minimum for v in values):
            return
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.bar(labels, values, color="#437f97")
        ax.set(title=title, ylabel=ylabel)
        ax.tick_params(axis="x", rotation=35)
        fig.tight_layout()
        path = out_dir / f"{name}.{fmt}"
        fig.savefig(path, dpi=dpi)
        plt.close(fig)
        created.append(path.name)

    explicit = summary["explicit"]
    bars(
        "rating_distribution",
        "Explicit ratings (sign assumption)",
        ["Positive (+1)", "Negative (-1)"],
        [explicit["ratings"]["positive_assumed"], explicit["ratings"]["negative_assumed"]],
        "Ratings (events)",
    )
    for group in ("explicit", "implicit"):
        missing = summary[group]["missing"]
        bars(
            f"missing_{group}",
            f"Empty values: {group}",
            list(missing),
            [x["empty"] for x in missing.values()],
            "Empty values (rows)",
        )
        cold = [x for x in summary[group]["cold_start"] if x["measure"] == "unique_papers"]
        bars(
            f"cold_start_{group}",
            f"Low activity: {group}",
            [str(x["threshold"]) for x in cold],
            [x["users"] for x in cold],
            "Users at or below threshold",
        )
        monthly = summary[group]["temporal"]["monthly"]
        for field, title in (
            ("events", "Interactions"),
            ("users", "Active users"),
            ("papers", "Active papers"),
        ):
            bars(
                f"monthly_{field}_{group}",
                f"Monthly {title.lower()}: {group}",
                [x["month"] for x in monthly],
                [x[field] for x in monthly],
                title,
            )
    data = explicit["onboarding"]
    for hold in (1, 5):
        rows = [x for x in data if x["hold"] == hold]
        bars(
            f"onboarding_{hold}",
            f"Onboarding eligibility, hold {hold}",
            [str(x["budget"]) for x in rows],
            [x["eligible_users"] for x in rows],
            "Eligible users",
        )
    for name in ("users", "papers"):
        group = summary["overlap"][name]
        bars(
            f"overlap_{name}",
            f"Explicit and implicit {name}",
            ["Explicit only", "Shared", "Implicit only"],
            [group["explicit_only"], group["shared"], group["implicit_only"]],
            name.title(),
        )
    created.extend(add_summary_figures(summary, out_dir, dpi, fmt, minimum))
    created.extend(add_readable_monthly_figures(summary, out_dir, dpi, fmt, minimum))
    return created


def add_summary_figures(summary, out_dir, dpi=150, fmt="png", minimum=10):
    """Render additional plots from existing aggregate summaries, not identifiers."""
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []

    def save(name, title, labels, values, xlabel, ylabel, total=None):
        path = out_dir / f"{name}.{fmt}"
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite existing figure: {path}")
        if not values or any(v is None for v in values):
            return
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.bar(labels, values, color="#437f97")
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        if total is not None:
            ax.set_ylim(0, total)
        fig.tight_layout()
        fig.savefig(path, dpi=dpi)
        plt.close(fig)
        created.append(path.name)

    info = summary["explicit"]
    cold = [row for row in info["cold_start"] if row["measure"] == "unique_papers"]
    if cold and [row["threshold"] for row in cold] == [1, 3, 5, 10, 20]:
        cumulative = [row["users"] for row in cold]
        bins = np.diff([0, *cumulative, cold[0]["denominator"]]).tolist()
        if all(v == 0 or v >= minimum for v in bins):
            save(
                "user_activity_histogram",
                "Distribution of distinct rated papers per user",
                ["1", "2–3", "4–5", "6–10", "11–20", ">20"],
                bins,
                "Distinct papers (count range)",
                "Users (count)",
            )
        if all(v == 0 or v >= minimum for v in cumulative) and all(
            cold[0]["denominator"] - v == 0 or cold[0]["denominator"] - v >= minimum
            for v in cumulative
        ):
            save(
                "user_activity_cdf",
                "User activity cumulative distribution at selected thresholds",
                [str(row["threshold"]) for row in cold],
                [100 * row["proportion"] for row in cold],
                "Distinct papers (upper threshold)",
                "Users at or below threshold (%)",
                total=100,
            )
    classes = info["ratings"]
    values = [
        classes[k] for k in ("only_positive_users", "only_negative_users", "both_class_users")
    ]
    if all(v == 0 or v >= minimum for v in values):
        save(
            "feedback_class_availability",
            "Users by observed feedback classes (sign assumption)",
            ["Only positive", "Only negative", "Both"],
            values,
            "Observed classes",
            "Users (count)",
        )
    pop = info["popularity"]
    if pop["papers"] >= 100 * minimum:
        save(
            "popularity_concentration",
            "Share of explicit events by top papers",
            ["Top 1%", "Top 5%", "Top 10%"],
            [100 * pop["concentration"][str(i)] for i in (1, 5, 10)],
            "Most-interacted papers (fraction of observed papers)",
            "Explicit interactions (%)",
            total=100,
        )
        dist = pop["events"]
        save(
            "item_popularity_quantiles",
            "Distribution of explicit paper popularity (quantiles)",
            ["25th", "50th", "75th", "90th", "95th", "99th"],
            [dist[k] for k in ("q25", "median", "q75", "q90", "q95", "q99")],
            "Percentile of observed papers",
            "Interactions per paper (count)",
        )
    return created


def add_readable_monthly_figures(summary, out_dir, dpi=150, fmt="png", minimum=10):
    """Create time charts with reduced tick density; preserve existing outputs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for group in ("explicit", "implicit"):
        rows = summary[group]["temporal"]["monthly"]
        for field, label in (("events", "Interactions"), ("users", "Users"), ("papers", "Papers")):
            values = [row[field] for row in rows]
            if not values or any(0 < value < minimum for value in values):
                continue
            path = out_dir / f"monthly_{field}_{group}_readable.{fmt}"
            if path.exists():
                raise FileExistsError(f"Refusing to overwrite existing figure: {path}")
            fig, ax = plt.subplots(figsize=(11, 5))
            positions = np.arange(len(rows))
            ax.plot(positions, values, color="#437f97", linewidth=2)
            step = max(1, int(np.ceil(len(rows) / 9)))
            ticks = positions[::step]
            ax.set_xticks(ticks, [rows[i]["month"] for i in ticks], rotation=35, ha="right")
            ax.set(
                title=f"Monthly {label.lower()}: {group}",
                xlabel="Month (assumed UTC)",
                ylabel=f"{label} (count)",
            )
            fig.tight_layout()
            fig.savefig(path, dpi=dpi)
            plt.close(fig)
            created.append(path.name)
    return created
