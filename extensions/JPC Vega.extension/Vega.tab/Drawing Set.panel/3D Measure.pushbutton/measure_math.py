"""Coordinate-only math used by the 3D Measure tool."""

from math import atan, pi, sqrt


def calculate_distances(point1, point2):
    """Return absolute axis deltas, distance, and slope for 3D coordinate tuples.

    Coordinates and the returned distances use the same unit. The slope is in
    radians. A vertical or coincident pair retains the upstream 90-degree
    slope behavior.
    """
    dx = abs(point2[0] - point1[0])
    dy = abs(point2[1] - point1[1])
    dz = abs(point2[2] - point1[2])
    horizontal = sqrt(dx ** 2 + dy ** 2)
    diagonal = sqrt(dx ** 2 + dy ** 2 + dz ** 2)
    slope = pi / 2.0 if horizontal == 0 else atan(dz / horizontal)
    return dx, dy, dz, diagonal, slope
