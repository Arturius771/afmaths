import math

from astronomy_types import (
    GravitationalParameter,
    Latitude,
    OrbitalElements,
    PositionVector,
    Second,
)

from afmaths.constants import EARTH_MU
from afmaths.geometry.geometry import angle_between_vectors
from afmaths.numerical_analysis import root_solver
from afmaths.operation import HALF, multiply, secant_iteration, square_root
from afmaths.physics.space.type_conversion_helpers import vector3d_from_position
from afmaths.tensors import dot_product_3d, vector_magnitude_3d


def orbit_determination_from_two_positions(
    position1: PositionVector,
    position2: PositionVector,
    time_interval: Second,
    gravitational_parameter: GravitationalParameter = EARTH_MU,
) -> OrbitalElements:
    """Determines the orbital elements from two position vectors and the time interval between them."""
    # From Satellite Orbits by Oliver Montenbruck and Eberhard Gill - Chapter 2: Orbit Determination
    position_angle = angle_between_vectors(
        vector3d_from_position(position1), vector3d_from_position(position2)
    )

    distance1 = vector_magnitude_3d(vector3d_from_position(position1))
    distance2 = vector_magnitude_3d(vector3d_from_position(position2))

    area_sector_triangle = HALF(
        multiply(distance1)(distance2)(math.sin(float(position_angle)))
    )

    normalised_time_interval = multiply(square_root(gravitational_parameter))(
        time_interval
    )

    denominator = square_root(
        2
        * (
            distance1 * distance2
            + dot_product_3d(
                vector3d_from_position(position1), vector3d_from_position(position2)
            )
        )
    )

    m = normalised_time_interval**2 / denominator**3

    l = (distance1 + distance2) / (2 * denominator) - 1 / 2

    def W(w):
        """Auxiliary function used in the root function for orbit determination. It represents a series expansion used to approximate the solution."""
        return (4 / 3) + (4 + 6) / (3 + 5) * w + (4 + 6 + 8) / (3 + 5 + 7) * w**2

    def root_function(x):
        """Root function used in the orbit determination process."""
        return 1 - x + (m / x**2) * W(m / x**2 - l)

    n_0 = 12 / 22 + 10 / 22 * square_root(1 + (44 / 9) * (m / (l + 5 / 6)))

    n_1 = n_0 + 0.1

    estimates, _ = root_solver(
        iteration_function=lambda estimates: secant_iteration(
            estimates=estimates,
            root_function=root_function,
        ),
        initial_guess=(n_0, n_1),
        difference_function=lambda next_state, current_state: (
            next_state[1] - current_state[1]
        ),
    )

    ratio = estimates[1]

    # TODO finish


def orbit_determination_from_three_angles(
    angle1: Latitude,
    angle2: Latitude,
    angle3: Latitude,
    time_interval1: Second,
    time_interval2: Second,
    time_interval3: Second,
    gravitational_parameter: GravitationalParameter,
) -> OrbitalElements:
    """Determines the orbit of a satellite from three observed angles and corresponding time intervals using the method described in 'Satellite Orbits' by Montenbruck and Gill."""
