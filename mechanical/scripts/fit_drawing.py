"""Fit drawings (`fit_side.svg` and `fit_top.svg`) verifying all 3 boards (`main`, `crown`, `probe`),
ultrasonic transducers, piezo rain disc, PMSA003I PM module, and 4 airfoil struts inside the cylindrical
AeroMet roof weather station enclosure."""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import enclosure_features as ef
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "mechanical/build" / ef.VARIANT
COLOURS = {"main": "#2e7d32", "crown": "#1565c0", "dome": "#6a1b9a", "probe": "#ef6c00", "power": "#b71c1c"}
LABELLED = {
    "main": {"J1", "J2", "J3", "J4", "J5", "C1", "U3", "U7", "L2", "SW1", "PM_MODULE"},
    "crown": {"J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "U2", "U5", "U6",
              "XD_0", "XD_90", "XD_180", "XD_270", "PIEZO_NE", "PIEZO_SW"},
    "dome": {"J1", "U1", "U2", "U3"},
    "probe": {"J1", "J2", "U1", "U2", "U3", "U5", "R1", "R2"},
    "power": {"J1", "U1", "U2", "L1", "L2"},
}


def rect(ax, x, y, w, h, **kw):
    ax.add_patch(Rectangle((x, y), w, h, **kw))


def side_view():
    """Vertical cross-section (x vs y) through the full height of the station (parts above the base lifted by RAISE)."""
    up = ef.RAISE
    fig, ax = plt.subplots(figsize=(8, 12))
    r = ef.OUTER_R
    mr = ef.MAST_OD / 2.0
    mir = ef.MAST_ID / 2.0

    # Mast socket + lower electronics bay outline
    rect(ax, -mr, 0, 2 * mr, 32, fill=True, fc="#eceff1", ec="black", lw=1.5)
    rect(ax, -mir, 0, 2 * mir, 30, fill=True, fc="white", ec="grey", ls="--", lw=1.0)
    rect(ax, -r, 34, 2 * r, 34 + up, fill=True, fc="#f5f5f5", ec="black", lw=1.8)

    # 5-plate passive Stevenson pagoda outline
    for py in ef.SPEC["envelope"]["pagoda_shield"]["plate_ys"]:
        py += up
        pts = [(-r, py - 3.5), (-18, py + 2.5), (18, py + 2.5), (r, py - 3.5)]
        ax.add_patch(Polygon(pts, closed=True, fc="#eeeeee", ec="black", lw=1.2, alpha=0.7))

    # 15-deg convex wind-tunnel dome + 4 RIBBON-BLADE v5 universal legs (M14 studs, r = 33.2 mm)
    dome_pts = [(-r, 126.0 + up), (0, 135.4 + up), (r, 126.0 + up)]
    ax.add_patch(Polygon(dome_pts, closed=True, fc="#cfd8dc", ec="black", lw=1.5))
    for st in ef.strut_centres():
        rect(ax, st["x"] - 8.0, 126.0 + up, 16.0, 48.0, fc="#e0e0e0", ec="black", lw=1.0, alpha=0.5)
        # horizontal Ø 14 x 9 mm transducer can in the leg bore (r = 27.5..36.5 mm at y = 151.0 mm);
        # legs at 90/270 deg point along z -> foreshortened to the Ø 14 mm face disc in the x-y view
        ux = math.cos(math.radians(st["deg"]))
        if abs(ux) > 0.5:
            x0 = (27.5 if ux > 0 else -36.5)
            rect(ax, x0, 151.0 + up - 7.0, 9.0, 14.0, fc="#90a4ae", ec="#455a64", lw=0.8)
        else:
            ax.add_patch(Rectangle((-7.0, 151.0 + up - 7.0), 14.0, 14.0, fill=False, ec="#455a64", lw=0.8))

    # Top ultrasonic shroud & sloped rain/UV crown dome
    crown_pts = [(-r, 174.0 + up), (-r, 190.0 + up), (-4, 198.0 + up), (4, 198.0 + up), (r, 190.0 + up), (r, 174.0 + up)]
    ax.add_patch(Polygon(crown_pts, closed=True, fc="#f5f5f5", ec="black", lw=1.8))

    # Board slabs and part bounding boxes
    boxes = ef.part_boxes()
    for board in ("main", "power", "probe", "crown", "dome"):
        c = COLOURS[board]
        for slab in ef.board_slabs(board):
            rect(ax, slab["x0"], slab["y0"], slab["x1"] - slab["x0"], slab["y1"] - slab["y0"],
                 fc=c, ec=c, alpha=0.85)
        for b in [p for p in boxes if p["board"] == board]:
            ref = b["ref"]
            x, y, bw, bh = b["x0"], b["y0"], b["x1"] - b["x0"], b["y1"] - b["y0"]
            rect(ax, x, y, bw, bh, fc=c, ec=c, alpha=0.22, lw=0.7)
            if ref in LABELLED[board]:
                ax.text(x + bw / 2, y + bh / 2, f"{board}:{ref}", fontsize=5.5,
                        ha="center", va="center", color=c, weight="bold")

    ax.set_xlim(-r - 8, r + 8)
    ax.set_ylim(-5, ef.TOTAL_H + 8)
    ax.set_aspect("equal")
    ax.set_title("AeroMet V1 Vertical Cross-Section (x vs y): Mast Clamp, Main Bay,\n"
                 "5-Plate Stevenson Pagoda (`probe`), Wind-Tunnel Dome & RIBBON-BLADE v5 Legs, Top Crown (`crown`)", fontsize=9)
    ax.set_xlabel("x [mm] (West -> East)")
    ax.set_ylabel("y [mm] (Height above mast clamp base)")
    ax.grid(alpha=0.25)
    return fig


def top_view():
    """Plan view (x vs z) showing concentric cylinders, 4 RIBBON-BLADE v5 universal legs at 0/90/180/270 deg
    (M14 studs at r = 33.2 mm), 4 horizontal cardinal ultrasonic transducers, UV window, and PCB footprints."""
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.add_patch(Circle((0, 0), ef.OUTER_R, fill=True, fc="#fafafa", ec="black", lw=2.0))
    ax.add_patch(Circle((0, 0), ef.OUTER_R - ef.WALL, fill=False, ec="grey", ls="--", lw=1.0))

    # 4 RIBBON-BLADE v5 universal legs (cardinal directions, M14 studs at r = 33.2 mm)
    for st in ef.strut_centres():
        ax.add_patch(Circle((st["x"], st["z"]), 5.92, fc="#b0bec5", ec="black", lw=1.2))
        ax.add_patch(Circle((st["x"], st["z"]), 4.0, fill=False, ec="#455a64", ls="--", lw=0.8))
        ax.text(st["x"], st["z"], f"Leg\n{st['deg']}°", fontsize=6, ha="center", va="center")

    # 4 horizontal 40 kHz ultrasonic transducers (radial cans, faces on the D = 55.0 mm plane)
    for tp in ef.transducer_pockets():
        ax.add_patch(Circle((tp["x"], tp["z"]), 7.0, fc="#ff7043", alpha=0.55, ec="#d84315", lw=1.5))
        ax.text(tp["x"], tp["z"], f"40kHz\n{tp['name']}", fontsize=6.5, ha="center", va="center", weight="bold")

    # Board outlines and parts in XZ plane
    boxes = ef.part_boxes()
    for board in ("main", "power", "crown", "dome", "probe"):
        c = COLOURS[board]
        for slab in ef.board_slabs(board):
            rect(ax, slab["x0"], slab["z0"], slab["x1"] - slab["x0"], slab["z1"] - slab["z0"],
                 fill=False, ec=c, ls="--", lw=1.4)
        for b in [p for p in boxes if p["board"] == board and p["ref"] in LABELLED[board]]:
            x, z, bw, bz = b["x0"], b["z0"], b["x1"] - b["x0"], b["z1"] - b["z0"]
            rect(ax, x, z, bw, bz, fill=False, ec=c, lw=0.8)

    win = ef.uv_window()
    ax.add_patch(Circle((win["x"], win["z"]), win["diameter"] / 2, fc="#ffee58", alpha=0.6, ec="#f57f17", lw=1.5))
    ax.text(win["x"], win["z"], "UV/ALS", fontsize=6, ha="center", va="center")

    ax.set_xlim(-ef.OUTER_R - 6, ef.OUTER_R + 6)
    ax.set_ylim(ef.OUTER_R + 6, -ef.OUTER_R - 6)   # z grows to the South: seen from above, not from below
    ax.set_aspect("equal")
    ax.set_title("AeroMet V1 Plan View (x vs z): 4x Diagonal Airfoil Struts,\n"
                 "4x Cardinal N/E/S/W Ultrasonic Transducers, UV Window & PCB Envelopes", fontsize=9)
    ax.set_xlabel("x [mm] (West -> East)")
    ax.set_ylabel("z [mm] (South at the bottom, North at the top)")
    ax.grid(alpha=0.25)
    return fig


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fig in (("fit_side", side_view()), ("fit_front", top_view())):
        fig.savefig(OUT / f"{name}.svg", bbox_inches="tight")
        plt.close(fig)
        print(f"{name}.svg written")


if __name__ == "__main__":
    main()
