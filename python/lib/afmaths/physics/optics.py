import math

from afmaths.operation import divide_by


def refractive_index(angle_of_incidence_1: float, angle_of_incedence_2: float):
    """Find the refractive index of a material by rearranging Snell's law and measuring the change of angle in and out of the material."""
    return divide_by(math.sin(angle_of_incedence_2))(math.sin(angle_of_incidence_1))


def magnification(scope_focal_length: int, eyepiece_focal_length: int) -> float:
    """Calculate the magnification by dividing the scope focal length by the eyepiece focal length."""

    return divide_by(eyepiece_focal_length)(scope_focal_length)
