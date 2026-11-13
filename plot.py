"""Draw the best-feasible curve. This file does not run the search."""
# Draw existing search records as SVG vector graphics without running a search.
# Best feasible means the best feasible solution found so far; tardiness measures lateness.

from __future__ import annotations
# Defer evaluation of type annotations; this file currently has no type annotations.


class BestFeasiblePlot:
    """SVG of best feasible tardiness against iteration.

    A dashed series is drawn first and thicker. The solid line then sits on
    top, so a curve that copies another one does not hide it.
    """
    # Build SVG tags directly without a plotting library such as matplotlib.
    # SVG draws elements in order, so later elements can cover earlier ones.

    def __init__(self):
        # Canvas dimensions are in pixels; margins reserve space for ticks, titles and the legend.
        self.width = 880
        self.height = 544
        self.left = 68
        self.right = 24
        self.top = 22
        # Leave extra space below the plot for a possible note about overlapping curves.
        self.bottom = 142
        self.font = "Arial, sans-serif"
        # Assign colours and line styles in series order; these settings support up to four curves.
        self.colours = ["#222222", "#c45c26", "#1d6a8a", "#9b2fae"]
        # An empty string gives a solid line; "7 4" repeats a 7-pixel dash and a 4-pixel gap.
        self.dashes = ["", "", "", "7 4"]

    def write(self, series, path):
        """series is (name, costs). A missing cost is a gap, not a zero."""
        # series is a list of (name, values) pairs, for example:
        # [("rejection", [None, 120, 100]), ("penalty lambda=1000", [None, 120, 100])]
        # values[i] is the record at iteration i; None means no feasible value yet, rather than zero.
        # path is the output SVG path; its parent directory must already exist.
        # The implementation requires nonempty series with at least one valid numeric value.

        # 1. Subtract the margins to obtain the actual plotting width and height.
        plot_w = self.width - self.left - self.right
        plot_h = self.height - self.top - self.bottom
        # Use the longest run to give all curves the same iteration scale, including shorter runs.
        longest = max(len(values) for _, values in series)
        # The nested loops collect all values; only None is excluded, so other values must be finite.
        finite = [value for _, values in series for value in values if value is not None]
        y_min = min(finite)
        y_max = max(finite)
        # Add 8% padding at each end; use 1 for constant data to avoid a zero vertical range.
        pad = (y_max - y_min) * 0.08 or 1
        y_lo, y_hi = y_min - pad, y_max + pad
        # 2. Collect SVG fragments in a list, starting with the canvas and a white background.
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}">',
            '<rect width="100%" height="100%" fill="#ffffff"/>',
        ]
        # extend adds each tag separately; append adds one tag string.
        parts.extend(self._grid(longest, plot_w, plot_h, y_lo, y_hi))
        # dashed underneath, then the solid series
        # 3. zip pairs colours, line styles and data, stopping at the shortest input.
        # Draw width-6 dashed lines first, then width-2.4 solid lines so overlapping dashes remain visible.
        styled = list(zip(self.colours, self.dashes, series))
        for colour, dash, (_, values) in styled:
            if dash:
                parts.append(self._polyline(colour, dash, values, 6, longest, plot_w, plot_h, y_lo, y_hi))
        for colour, dash, (_, values) in styled:
            if not dash:
                parts.append(self._polyline(colour, dash, values, 2.4, longest, plot_w, plot_h, y_lo, y_hi))
        # 4. Join the top-left, top-right, bottom-right and bottom-left corners to draw the border.
        box = (
            f"{self.left},{self.top} {self.left + plot_w},{self.top} "
            f"{self.left + plot_w},{self.top + plot_h} {self.left},{self.top + plot_h}"
        )
        parts.append(f'<polygon fill="none" stroke="#333" points="{box}"/>')
        # Centre the horizontal title; text-anchor="middle" centres text on its x coordinate.
        parts.append(
            f'<text x="{self.left + plot_w / 2}" y="{self.top + plot_h + 36}" text-anchor="middle" '
            f'font-size="13" fill="#222" font-family="{self.font}">iteration</text>'
        )
        # Rotate the vertical title by -90 degrees around the specified centre.
        parts.append(
            f'<text x="16" y="{self.top + plot_h / 2}" text-anchor="middle" font-size="13" fill="#222" '
            f'font-family="{self.font}" transform="rotate(-90 16 {self.top + plot_h / 2})">'
            f"best feasible total tardiness</text>"
        )
        # 5. Add the legend, close the SVG element and write all fragments to the file.
        parts.extend(self._legend(series, plot_w, plot_h))
        parts.append("</svg>")
        # Mode "w" overwrites an existing file; with closes the file after writing.
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(parts))

    def _x_of(self, index, longest, plot_w):
        # one iteration scale for every curve, including a run that stops early
        # Map record indices to x coordinates: 0 is at the left and longest - 1 is at the right.
        # Place a single point at the left to avoid division by zero.
        if longest <= 1:
            return self.left
        return self.left + plot_w * index / (longest - 1)

    def _y_of(self, value, plot_h, y_lo, y_hi):
        # SVG starts at the top-left and y increases downwards; larger values should appear higher.
        # Use y_hi - value to map y_hi to the top and y_lo to the bottom.
        return self.top + plot_h * (y_hi - value) / (y_hi - y_lo)

    def _ticks(self, lo, hi):
        # Choose readable vertical ticks, aiming for roughly four intervals across the range.
        span = hi - lo
        raw = span / 4
        # Extract a scale from scientific notation: raw=240 gives "2e+02", hence mag=100.
        mag = 10 ** int(f"{raw:.0e}".split("e")[1])
        # Choose the closest step from 1, 2, 5 or 10 times the scale.
        # Give candidates below raw * 0.6 a large score to avoid overly dense ticks.
        step = min((1, 2, 5, 10), key=lambda s: abs(s * mag - raw) if s * mag >= raw * 0.6 else 1e9)
        step *= mag
        # Start at the first multiple of the step that is not below lo.
        start = int(lo / step) * step
        if start < lo:
            start += step
        values = []
        value = start
        # Allow a 1e-6 tolerance so floating-point accumulation does not omit an upper-bound tick.
        while value <= hi + 1e-6:
            values.append(value)
            value += step
        return values

    def _grid(self, longest, plot_w, plot_h, y_lo, y_hi):
        # Return SVG fragments for the grid and tick labels; write() handles the output file.
        lines = []
        for value in self._ticks(y_lo, y_hi):
            y = self._y_of(value, plot_h, y_lo, y_hi)
            # Draw a light grey horizontal grid line at each vertical tick.
            lines.append(
                f'<line x1="{self.left}" y1="{y:.1f}" x2="{self.left + plot_w}" y2="{y:.1f}" stroke="#eeeeee"/>'
            )
            # Right-align each label; y + 4 visually centres the text against its grid line.
            # :.1f keeps one decimal place for coordinates; :.0f displays tick values as integers.
            lines.append(
                f'<text x="{self.left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="12" '
                f'fill="#333" font-family="{self.font}">{value:.0f}</text>'
            )
        # Use six horizontal tick positions, including both ends; round converts them to record indices.
        # Short runs may produce the same index at more than one tick position.
        for step in range(6):
            index = round((longest - 1) * step / 5)
            x = self._x_of(index, longest, plot_w)
            lines.append(
                f'<text x="{x:.1f}" y="{self.top + plot_h + 20}" text-anchor="middle" font-size="12" '
                f'fill="#333" font-family="{self.font}">{index}</text>'
            )
        return lines

    def _polyline(self, colour, dash, values, stroke, longest, plot_w, plot_h, y_lo, y_hi):
        # colour, dash and stroke control appearance; the remaining arguments define coordinate mapping.
        # points will contain coordinate strings such as ["68.0,100.0", "120.0,90.0", ...].
        points = []
        for index, value in enumerate(values):
            # enumerate supplies each index and value; skipping None preserves the other original indices.
            # This does not split the polyline: valid points on either side of a missing value are connected.
            if value is None:
                continue
            points.append(
                f"{self._x_of(index, longest, plot_w):.1f},{self._y_of(value, plot_h, y_lo, y_hi):.1f}"
            )
        # Add stroke-dasharray only for a dashed line; solid lines need no such attribute.
        style = f' stroke-dasharray="{dash}"' if dash else ""
        # polyline joins the coordinates in order; fill="none" prevents filling the enclosed area.
        # join separates coordinate pairs with spaces; round and butt set corner and endpoint shapes.
        return (
            f'<polyline fill="none" stroke="{colour}" stroke-width="{stroke}" '
            f'stroke-linejoin="round" stroke-linecap="butt"{style} '
            f'points="{" ".join(points)}"/>'
        )

    def _legend(self, series, plot_w, plot_h):
        # Shorten legend labels, for example from penalty lambda=1000 to lambda = 1000.
        labels = []
        for name, _ in series:
            if name.startswith("penalty lambda="):
                labels.append("lambda = " + name.split("=", 1)[1])
            else:
                labels.append(name)
        # Estimate each item width: 22 for the line, 8 for spacing and 6.4 pixels per character.
        gap = 28
        widths = [22 + 8 + len(label) * 6.4 for label in labels]
        # Subtract the total legend width and halve the remaining space to centre the group approximately.
        legend_x = self.left + (plot_w - sum(widths) - gap * (len(labels) - 1)) / 2
        legend_y = self.top + plot_h + 58
        lines = []
        for colour, dash, label, item_w in zip(self.colours, self.dashes, labels, widths):
            # Draw a sample line followed by its label, using the same colour and style as the main curve.
            style = f' stroke-dasharray="{dash}"' if dash else ""
            lines.append(
                f'<line x1="{legend_x:.1f}" y1="{legend_y}" x2="{legend_x + 22:.1f}" y2="{legend_y}" '
                f'stroke="{colour}" stroke-width="2"{style}/>'
            )
            lines.append(
                f'<text x="{legend_x + 28:.1f}" y="{legend_y + 4}" font-size="12" fill="#222" '
                f'font-family="{self.font}">{label}</text>'
            )
            # Advance to the next legend item's starting position.
            legend_x += item_w + gap
        # only claim the overlap when this run's curves actually match
        # Map names to value sequences and compare the two records for exact element-wise equality.
        # Both names are expected; if both are absent, get returns None for each and equality is also true.
        by_name = {name: values for name, values in series}
        same_curve = by_name.get("rejection") == by_name.get("penalty lambda=1000")
        if same_curve:
            # When the equality check passes, centre an explanatory note below the legend.
            # The second sentence uses this experiment's assumptions; equal curves alone do not prove causation.
            note_x = self.left + plot_w / 2
            note_y = legend_y + 28
            lines.append(
                f'<text x="{note_x}" y="{note_y}" text-anchor="middle" font-size="12" fill="#333" '
                f'font-family="{self.font}">rejection and lambda = 1000 are identical at every iteration.</text>'
            )
            lines.append(
                f'<text x="{note_x}" y="{note_y + 16}" text-anchor="middle" font-size="12" fill="#333" '
                f'font-family="{self.font}">An infeasible swap adds 1000 and is never accepted, so the penalty search copies rejection.</text>'
            )
        return lines
