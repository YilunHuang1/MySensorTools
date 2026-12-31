"""Circular measurements in degrees, also usable on the serial bench without NumPy."""
import cmath
import math


def circular_stats(angles):
    """Signed mean and circular standard deviation. Opposing directions have no mean."""
    n = len(angles)
    if not n:
        return math.nan, math.nan
    direction = sum(cmath.rect(1, math.radians(value)) for value in angles) / n
    magnitude = abs(direction)
    if magnitude < 1e-12:
        return math.nan, math.nan
    return (math.degrees(cmath.phase(direction)),
            math.degrees(math.sqrt(-2 * math.log(min(magnitude, 1.0)))))


def circular_span(angles):
    """Length of the shortest arc covering all samples, excluding the largest empty gap."""
    values = sorted(value % 360 for value in angles)
    if not values:
        return math.nan
    gaps = (b - a for a, b in zip(values, values[1:] + [values[0] + 360]))
    return 360 - max(gaps)
