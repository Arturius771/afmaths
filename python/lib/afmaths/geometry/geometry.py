import math

from astronomy_types import (
    Coordinate2D,
    Coordinate3D,
    Degrees,
    Distance,
    Eccentricity,
    Radians,
    Ratio,
    Scalar,
    SemiLatusRectum,
    SemiMajorAxis,
    SemiMinorAxis,
    Vector3D,
)

from afmaths.afmath_types import Area
from afmaths.constants import TWO_PI
from afmaths.geometry.transformations import translate_coordinate
from afmaths.operation import (
    HALF,
    SQUARE,
    add,
    divide_by,
    interval_points,
    multiply,
    negate,
    square_root,
    subtract,
)
from afmaths.physics.space.type_conversion_helpers import (
    make_radians,
    make_vector2d,
)
from afmaths.tensors import dot_product_3d, vector_magnitude_3d


def euclid(m: int, n: int) -> int:
    """Given two positive integers, m and n, find their greatest common divisor which is the largest positive integer that divides both evenly."""
    remainder = m % n
    if remainder == 0:
        return n
    return euclid(n, remainder)


def euclidian_distance(a: Coordinate2D, b: Coordinate2D) -> Distance:
    """Calculates the Euclidean distance between two points in 2D space (Euclidian)."""
    # return Distance(
    #         Scalar(
    #             abs(
    #                 vector_magnitude(
    #                     vector_subtract(
    #                         vector2d_from_coordinate2d(coord1),
    #                         vector2d_from_coordinate2d(coord2),
    #                     )
    #                 )
    #             )
    #         )
    #     )
    return Distance(
        Scalar(square_root(add(SQUARE(subtract(b.x)(a.x)))(SQUARE(subtract(b.y)(a.y)))))
    )


def euclidian_distance_3d(a: Coordinate3D, b: Coordinate3D) -> Distance:
    """Calculates the Euclidean distance between two points in 3D space (Euclidian)."""
    #     return Distance(
    #         Scalar(
    #             abs(
    #                 vector_magnitude_3d(
    #                     vector_subtract_3d(
    #                         vector3d_from_coordinate3d(coord1),
    #                         vector3d_from_coordinate3d(coord2),
    #                     )
    #                 )
    #             )
    #         )
    #     )
    return Distance(
        Scalar(
            square_root(
                add(SQUARE(subtract(b.x)(a.x)))(
                    add(SQUARE(subtract(b.y)(a.y)))(SQUARE(subtract(b.z)(a.z)))
                )
            )
        )
    )


def euclidian_heading(a: Coordinate2D, b: Coordinate2D) -> Degrees:
    """Calculates the heading from point a to point b in degrees."""
    return Degrees(
        Scalar(
            (
                add(
                    multiply(divide_by(math.pi)(180))(
                        math.atan2(subtract(a.x)(b.x), subtract(a.y)(b.y))
                    )
                )(360)
            )
            % 360
        )
    )


def signed_rotation_offset(
    current_heading: Degrees, target_heading: Degrees
) -> Degrees:
    """Calculate how much to turn from the current heading to the target heading, in degrees. Positive values indicate a clockwise turn, negative values indicate a counter-clockwise turn."""
    offset = (target_heading - current_heading + 180) % 360 - 180
    return Degrees(Scalar(offset))


def sieve_of_eratosthenes(n: int) -> list[int]:
    """Finds prime numbers up to n"""
    # https://www.youtube.com/watch?v=fwxjMKBMR7s
    numbers = [True] * n
    primes = []

    for index in range(2, n):
        if numbers[index]:
            primes.append(index)
            for multiple in range(index * index, n, index):
                numbers[multiple] = False

    return primes


def normalise_angle(angle: Radians) -> Radians:
    """Normalises an angle in radians to the range [0, 2π)."""
    return make_radians(float(angle) % TWO_PI)


def geometric_mean_distance(x: Distance, y: Distance) -> Distance:
    """Calculates the geometric mean of two distances."""
    return Distance(Scalar(square_root(multiply(x)(y))))


# region Ellipses


def semi_latus_rectum(a: SemiMajorAxis, e: Eccentricity) -> SemiLatusRectum:
    """Calculates the semi-latus rectum of an ellipse given the semi-major axis and eccentricity."""
    return multiply(a)(eccentricity_factor_minus(SQUARE(e)))


def semi_minor_axis_from_semi_latus_rectum(
    l: SemiLatusRectum,
    a: SemiMajorAxis,
) -> SemiMinorAxis:
    """Calculates the semi-minor axis of an ellipse given the semi-latus rectum and semi-major axis."""
    return SemiMinorAxis(geometric_mean_distance(l, a))


def semi_minor_axis_from_vertex_distances(
    nearest_vertex_distance: Distance,
    farthest_vertex_distance: Distance,
) -> SemiMinorAxis:
    """Calculates the semi-minor axis of an ellipse given the distances from the center to the nearest and farthest vertices."""
    return SemiMinorAxis(
        geometric_mean_distance(nearest_vertex_distance, farthest_vertex_distance)
    )


def eccentricity_factor_minus(e: Eccentricity) -> Scalar:
    """1 - e"""
    return subtract(e)(1)  # 1 - e


def eccentricity_factor_plus(e: Eccentricity) -> Scalar:
    """1 + e"""
    return add(e)(1)  # 1 + e


def calculate_foci(
    a: SemiMajorAxis, e: Eccentricity, ellipse_centre: Coordinate2D = Coordinate2D(0, 0)
) -> tuple[Coordinate2D, Coordinate2D]:
    """
    Calculate the coordinates of the foci of an ellipse given its semi-major axis and eccentricity.

    Parameters:
    a (float): The semi-major axis of the ellipse.
    e (float): The eccentricity of the ellipse (0 <= eccentricity < 1).

    Returns:
    tuple: A tuple containing the coordinates of the two foci in the format ((x1, y1), (x2, y2)).
    """
    if e < 0 or e >= 1:
        raise ValueError("Eccentricity must be in the range [0, 1).")

    c = a * e
    # [X1, Y1] = (-c, 0) and [X2, Y2] = (c, 0) for an ellipse centered at the origin
    return (
        translate_coordinate(
            Coordinate2D(-c, 0), make_vector2d(ellipse_centre.x, ellipse_centre.y)
        ),
        translate_coordinate(
            Coordinate2D(c, 0), make_vector2d(ellipse_centre.x, ellipse_centre.y)
        ),
    )


def semi_major_axis_from_nearest_vertex_distance(
    nearest_vertex_distance: Distance,
    e: Eccentricity,
) -> SemiMajorAxis:
    """
    Calculate the semi-major axis of an ellipse given the distance from the center to a point on the ellipse and the eccentricity.

    Parameters:
    r (float): The distance from the center of the ellipse to a point on the ellipse.
    e (float): The eccentricity of the ellipse (0 <= eccentricity < 1).

    Returns:
    float: The semi-major axis of the ellipse.
    """
    return SemiMajorAxis(
        Distance(
            Scalar(divide_by(eccentricity_factor_minus(e))(nearest_vertex_distance))
        )
    )


def semi_major_axis_hyperbola(l: SemiLatusRectum, e: Eccentricity) -> SemiMajorAxis:
    """
    Calculate the semi-major axis of a hyperbola given the semi-latus rectum and eccentric
    """
    if e <= 1:
        raise ValueError("Hyperbola eccentricity must be > 1.")
    return divide_by(subtract(1)(SQUARE(e)))(l)


def eccentricity(a: SemiMajorAxis, b: SemiMinorAxis) -> Eccentricity:
    """
    Calculate the eccentricity of an ellipse given its semi-major axis and semi-minor axis.
    """
    return Eccentricity(
        Ratio(Scalar(square_root(subtract(divide_by(SQUARE(a))(SQUARE(b)))(1))))
    )


def semi_minor_axis(a: SemiMajorAxis, e: Eccentricity) -> SemiMinorAxis:
    """Calculates the semi-minor axis of an ellipse given the semi-major axis and eccentricity."""
    # a * sqrt(1 - e**2)
    return multiply(a)(square_root(eccentricity_factor_minus(SQUARE(e))))


def semi_major_axis_from_vertex_distances(
    min_vertex_distance: Distance,
    max_vertex_distance: Distance,
) -> SemiMajorAxis:
    """Calculate the semi-major axis of an ellipse given the distances from the center to the nearest and farthest vertices."""
    return SemiMajorAxis(HALF(add(min_vertex_distance)(max_vertex_distance)))


def circle_bounding_box(
    coordinates: Coordinate2D, radius: Distance
) -> tuple[Coordinate2D, Coordinate2D]:
    """
    Calculate the bounding box of a circle given its center coordinates and radius.

    Parameters:
    x (float): The x-coordinate of the circle's center.
    y (float): The y-coordinate of the circle's center.
    radius (float): The radius of the circle.

    Returns:
    tuple: A tuple containing the coordinates of the bounding box in the format (x0, y0, x1, y1).
    """
    return ellipse_bounding_box(
        coordinates, SemiMajorAxis(radius), Eccentricity(Ratio(Scalar(0)))
    )


def ellipse_bounding_box(
    coordinates: Coordinate2D, a: SemiMajorAxis, e: Eccentricity
) -> tuple[Coordinate2D, Coordinate2D]:
    """
    Returns:
    tuple: A tuple containing the coordinates of the bounding box in the format (x0, y0, x1, y1).
    """
    if e < 0 or e >= 1:
        raise ValueError("Eccentricity must be in the range [0, 1).")

    b = semi_minor_axis(a, e)

    return (
        Coordinate2D(coordinates.x - a, coordinates.y - b),
        Coordinate2D(coordinates.x + a, coordinates.y + b),
    )


def generate_angles_on_circle(resolution: int) -> list[Radians]:
    """Generate a list of angles evenly spaced around a circle.

    Parameters:
    resolution (int): The number of angles to generate.

    Returns:
    list[Radians]: A list of angles in radians.
    """
    angles = []
    for val in interval_points(0, TWO_PI, resolution):
        angles.append(Radians(Scalar(val)))
    return angles


# endregion

# region Angles


def angle_between_vectors(v1: Vector3D, v2: Vector3D) -> Radians:
    """Calculate the angle between two 3D vectors."""
    dot = dot_product_3d(v1, v2)
    mag_v1 = vector_magnitude_3d(v1)
    mag_v2 = vector_magnitude_3d(v2)
    return Radians(Scalar(math.acos(divide_by(multiply(mag_v1)(mag_v2))(dot))))


# endregion

# region Areas


def area_rectangle(length: float, height: float) -> Area:
    """Area = length * height"""
    return multiply(length)(height)


# TODO: Check naming, this may be valid for more than just right triangles
def area_of_right_triangle(base_length: float, height_length: float) -> Area:
    """Area = base * height / 2"""
    return HALF(multiply(base_length)(height_length))


def area_of_quarter_circle(side_length: float, radius: float) -> Area:
    """Area = s^2 - ((1/4)*pi*r^2)"""
    return subtract((divide_by(4)(1)) * math.pi * SQUARE(radius))(SQUARE(side_length))


def area_of_sphere(radius: Distance) -> Area:
    return multiply(4)(multiply(math.pi)(SQUARE(radius)))


# endregion

# region Triangles

#        /B|
#   c  /   |
#    /     | a
#  /       |
# _A______C|
#     b


def pythagoras_theorem(a: float):
    """Given the lengths of two sides of a right triangle, returns a function that calculates the length of the hypotenuse (c).

    a = |, b = _, c = /"""
    return lambda b: square_root(add(SQUARE(a))(SQUARE(b)))


def length_of_a_side_of_right_triangle(b: float, c: float) -> float:
    """a = |, b = _, c = /"""
    return square_root(subtract(SQUARE(b))(SQUARE(c)))


def length_of_b_side_of_right_triangle(a: float, c: float) -> float:
    """a = |, b = _, c = /"""
    return square_root(subtract(SQUARE(a))(SQUARE(c)))


def angle_of_alpha(beta: Degrees) -> Degrees:
    """Alpha is the angle opposite side a."""
    return Degrees(Scalar(90 - float(beta)))


def angle_of_beta(alpha: Degrees) -> Degrees:
    """Beta is the angle opposite side b."""
    return Degrees(Scalar(90 - float(alpha)))


def angle_of_alpha_from_a_c(a: float, c: float) -> Degrees:
    """Alpha is the angle opposite side a."""
    return Degrees(Scalar(math.degrees(math.asin(a / c))))


def angle_of_alpha_from_b_c(b: float, c: float) -> Degrees:
    """Alpha is the angle opposite side a."""
    return Degrees(Scalar(math.degrees(math.acos(b / c))))


def angle_of_alpha_from_a_b(a: float, b: float) -> Degrees:
    """Alpha is the angle opposite side a."""
    return Degrees(Scalar(math.degrees(math.atan(a / b))))


def angle_of_beta_from_a_c(a: float, c: float) -> Degrees:
    """Beta is the angle opposite side b."""
    return Degrees(Scalar(math.degrees(math.acos(a / c))))


def angle_of_beta_from_b_c(b: float, c: float) -> Degrees:
    """Beta is the angle opposite side b."""
    return Degrees(Scalar(math.degrees(math.asin(b / c))))


def angle_of_beta_from_a_b(a: float, b: float) -> Degrees:
    """Beta is the angle opposite side a."""
    return Degrees(Scalar(math.degrees(math.atan(b / a))))


# endregion

# region Rotation Rules


def coordinate_90(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate 90 degrees counter-clockwise around the origin."""
    return Coordinate2D(negate(coord.y), coord.x)


def coordinate_180(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate 180 degrees counter-clockwise around the origin."""
    return Coordinate2D(negate(coord.x), negate(coord.y))


def coordinate_270(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate 270 degrees counter-clockwise around the origin."""
    return Coordinate2D(coord.y, negate(coord.x))


def coordinate_minus_90(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate -90 degrees (or 270 degrees clockwise) around the origin."""
    return coordinate_270(coord)


def coordinate_minus_180(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate -180 degrees (or 180 degrees clockwise) around the origin."""
    return coordinate_180(coord)


def coordinate_minus_270(coord: Coordinate2D) -> Coordinate2D:
    """Rotates a coordinate -270 degrees (or 90 degrees clockwise) around the origin."""
    return coordinate_90(coord)


# endregion
