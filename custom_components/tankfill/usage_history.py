"""Rolling-window usage history for oil consumption tracking."""

from __future__ import annotations

from datetime import datetime, timedelta


REFILL_THRESHOLD = 100  # litres – volume increase above this = refill


class UsageHistory:
    """Tracks volume readings and calculates consumption over rolling windows.

    Consumption is the sum of volume decreases between consecutive readings.
    Volume increases (refills) are ignored.

    A start point is a reading that is not compared with the reading before it.
    Use it when the source of the readings changes, for example a new depth
    sensor, so that the change does not show as usage or as a refill.
    """

    MAX_AGE_DAYS = 400  # buffer beyond 365

    def __init__(
        self,
        readings: list[tuple[str, float]] | None = None,
        start_points: set[str] | None = None,
    ) -> None:
        """Initialise with optional existing readings.

        Args:
            readings: list of (iso_timestamp_str, volume_float) tuples,
                      ordered oldest-first.
            start_points: timestamps of the readings that are start points.
        """
        self._readings: list[tuple[str, float]] = readings or []
        self._start_points: set[str] = start_points or set()

    def add_reading(
        self, timestamp: datetime, volume: float, start_point: bool = False
    ) -> dict | None:
        """Append a reading and prune entries older than MAX_AGE_DAYS.

        Returns a refill dict if the volume increased by more than
        REFILL_THRESHOLD since the previous reading, otherwise None.
        A start point never returns a refill.
        """
        prev_vol: float | None = self._readings[-1][1] if self._readings else None

        ts_iso = timestamp.isoformat()
        self._readings.append((ts_iso, volume))
        if start_point:
            self._start_points.add(ts_iso)
        cutoff = (timestamp - timedelta(days=self.MAX_AGE_DAYS)).isoformat()
        self._readings = [
            (ts, vol) for ts, vol in self._readings if ts >= cutoff
        ]
        self._start_points = {ts for ts in self._start_points if ts >= cutoff}

        if prev_vol is not None and not start_point:
            delta = volume - prev_vol
            if delta > REFILL_THRESHOLD:
                return {
                    "timestamp": timestamp.isoformat(),
                    "volume_before": prev_vol,
                    "volume_after": volume,
                    "litres_added": delta,
                }

        return None

    def usage_since(self, since: datetime) -> float:
        """Calculate total consumption within the window starting at *since*.

        Includes the last reading before the window to capture consumption
        that straddles the boundary.
        """
        since_iso = since.isoformat()

        # Find readings in window, plus the last one before it
        before_window: tuple[str, float] | None = None
        in_window: list[tuple[str, float]] = []

        for ts, vol in self._readings:
            if ts < since_iso:
                before_window = (ts, vol)
            else:
                in_window.append((ts, vol))

        # Build the sequence to walk: [last-before-window] + [in-window]
        sequence: list[tuple[str, float]] = []
        if before_window is not None:
            sequence.append(before_window)
        sequence.extend(in_window)

        if len(sequence) < 2:
            return 0.0

        usage = 0.0
        for i in range(1, len(sequence)):
            if sequence[i][0] in self._start_points:
                continue
            prev_vol = sequence[i - 1][1]
            curr_vol = sequence[i][1]
            if curr_vol < prev_vol:
                usage += prev_vol - curr_vol

        return usage

    def as_list(self) -> list[dict[str, str | float]]:
        """Serialise readings for persistence."""
        out: list[dict[str, str | float]] = []
        for ts, vol in self._readings:
            item: dict[str, str | float] = {"t": ts, "v": vol}
            if ts in self._start_points:
                item["s"] = True
            out.append(item)
        return out

    @classmethod
    def from_list(cls, data: list[dict[str, str | float]]) -> UsageHistory:
        """Restore from serialised data."""
        readings = [(d["t"], float(d["v"])) for d in data]
        start_points = {str(d["t"]) for d in data if d.get("s")}
        return cls(readings, start_points)
