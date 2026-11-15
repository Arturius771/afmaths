from __future__ import annotations

import base64
import mimetypes
from dataclasses import replace
from pathlib import Path

import plotly.graph_objects as go
from astronomy_types import (
    Coordinate2D,
    Distance,
    Epoch,
    GravitationalParameter,
    OrbitalElements,
    Scalar,
    Second,
)

from afmaths.constants import EARTH_MU, ZERO_SECONDS
from afmaths.geometry.geometry import circle_bounding_box
from afmaths.physics.space.astronomy.time_functions import (
    julian_date_delta,
    julian_date_now,
    seconds_from_julian_date_delta,
)
from afmaths.physics.space.celestial_mechanics.celestial_mechanics import EARTH_MU
from afmaths.physics.space.celestial_mechanics.orbital_elements import (
    orbital_elements_from_state_vectors,
)
from afmaths.physics.space.celestial_mechanics.state_vector import state_vector_at_time
from afmaths.physics.space.celestial_mechanics.time import orbital_period
from afmaths.physics.space.engineering.two_line_elements import (
    orbital_elements_from_tle,
)
from afmaths.visualisations.visualisation_types import (
    Orbit,
    PlotNode,
)


def orbit_elements(orbit: Orbit) -> OrbitalElements:
    if isinstance(orbit.description, OrbitalElements):
        return orbit.description

    return orbital_elements_from_tle(orbit.description)


def orbit_at_current_epoch(
    orbit: Orbit,
    gravitational_parameter: GravitationalParameter = EARTH_MU,
) -> Orbit:
    return replace(
        orbit,
        epoch=Epoch(julian_date_now()),
        description=orbital_elements_from_state_vectors(
            state_vector_at_time(
                orbit_elements(orbit),
                seconds_from_julian_date_delta(julian_date_delta(orbit.epoch)),
                gravitational_parameter,
            ),
            mu=gravitational_parameter,
        ),
    )


EARTH_IMAGE_PATH = Path(__file__).with_name("Earth-hires.jpg")


def image_file_to_data_uri(image_path: str | Path) -> str:
    image_path = Path(image_path).expanduser().resolve()

    if not image_path.exists():
        raise FileNotFoundError(f"Background image not found: {image_path}")

    mime_type, _ = mimetypes.guess_type(image_path)

    if mime_type is None:
        mime_type = "image/png"

    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")

    return f"data:{mime_type};base64,{encoded}"


def with_data_background_image(
    fig: go.Figure | None = None,
    image_source: str | Path = EARTH_IMAGE_PATH,
    x_min: float = -180,
    x_max: float = 180,
    y_min: float = -90,
    y_max: float = 90,
    opacity: float = 0.8,
    set_axis_ranges: bool = True,
    lock_aspect_ratio: bool = False,
) -> go.Figure:
    """
    Add a background image in data coordinates.

    The image pans and zooms with the axes because it uses x/y references.
    """
    if fig is None:
        fig = go.Figure()

    if image_source is None:
        return fig

    source = str(image_source)

    if not source.startswith(("http://", "https://", "data:")):
        source = image_file_to_data_uri(image_source)

    fig.add_layout_image(
        {
            "source": source,
            "xref": "x",
            "yref": "y",
            "x": x_min,
            "y": y_max,
            "sizex": x_max - x_min,
            "sizey": y_max - y_min,
            "xanchor": "left",
            "yanchor": "top",
            "sizing": "stretch",
            "opacity": opacity,
            "layer": "below",
        }
    )

    if set_axis_ranges:
        fig.update_xaxes(range=[x_min, x_max])
        fig.update_yaxes(range=[y_min, y_max])

    if lock_aspect_ratio:
        fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1,
        )

    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )

    return fig


def figure_circle(
    figure: go.Figure,
    coordinates: Coordinate2D,
    radius: Distance,
    fill_colour: str | None = "blue",
    line_colour: str = "blue",
) -> go.Figure:
    bounding_box = circle_bounding_box(coordinates, radius)

    return figure.add_shape(
        type="circle",
        x0=bounding_box[0].x,
        y0=bounding_box[0].y,
        x1=bounding_box[1].x,
        y1=bounding_box[1].y,
        fillcolor=fill_colour,
        line_color=line_colour,
    )


def add_plot_node(fig: go.Figure, node: PlotNode) -> go.Figure:
    text = node.text or node.name

    fig.add_trace(
        go.Scatter(
            x=[node.coordinate.x],
            y=[node.coordinate.y],
            mode="markers+text" if not node.marker_only else "markers",
            name=node.name,
            text=[text],
            textposition="top center",
            marker={
                "size": node.size,
                "color": node.colour,
                "symbol": node.symbol,
                "line": {"color": node.colour, "width": 2},
            },
            hovertext=[text],
            hoverinfo="text",
        )
    )

    return fig


def add_plot_nodes(fig: go.Figure, nodes: list[PlotNode]) -> go.Figure:
    for node in nodes:
        fig = add_plot_node(fig, node)

    return fig


from pathlib import Path

from astronomy_types import (
    Degrees,
)

from afmaths.afmath_types import GroundStation
from afmaths.constants import EARTH_MU
from afmaths.physics.space.astronomy.time_functions import (
    epoch_offset,
    greenwich_full_date_from_julian_date,
    pretty_print_full_date,
)
from afmaths.physics.space.celestial_mechanics.celestial_mechanics import (
    orbital_radius_from_position_vector,
    vis_viva,
)
from afmaths.physics.space.celestial_mechanics.time import (
    time_since_periapsis_from_true_anomaly,
)
from afmaths.physics.space.engineering.astrodynamics.ground_track import (
    apogee_coordinates,
    earth_start_of_orbit_coordinates,
    geographic_coordinates_for_orbit,
    orbit_epoch_of_pass_full_date,
    perigee_coordinates,
)
from afmaths.physics.space.engineering.astrodynamics.utils import (
    orbit_description_from_elements,
)
from afmaths.physics.space.transformations import (
    geographic_coordinates_from_itrf,
    itrf_position_from_gcrf_position,
)
from afmaths.physics.space.type_conversion_helpers import (
    geographic_coordinates_from_coordinate2d,
)

EARTH_IMAGE_PATH = Path(__file__).with_name("Earth-hires.jpg")
GROUND_TRACK_POINTS = 2000


def _validate_ground_track_settings(orbit_count: float, number_of_points: int) -> None:
    if orbit_count <= 0:
        raise ValueError("orbit_count must be greater than 0.")
    if number_of_points < 2:
        raise ValueError("number_of_points must be at least 2.")


def visualisation_2d_ground_track(
    orbit: Orbit,
    orbit_count: float = 3,
    show_orbit_markers: bool = False,
    background_image_path: Path = EARTH_IMAGE_PATH,
    time_interval: Second | None = None,
    lines: bool = False,
    number_of_points: int = GROUND_TRACK_POINTS,
) -> go.Figure:
    _validate_ground_track_settings(orbit_count, number_of_points)
    elements = orbit_elements(orbit)
    coordinates = geographic_coordinates_for_orbit(
        elements,
        orbit.epoch,
        orbit_count,
        number_of_points,
        time_interval,
    )

    fig = (
        go.Figure()
        .add_trace(
            go.Scatter(
                x=[float(coordinate.longitude) for coordinate in coordinates],
                y=[float(coordinate.latitude) for coordinate in coordinates],
                mode="markers+lines" if lines else "markers",
                name=f"{orbit.name} ground track",
                marker={
                    "color": list(range(len(coordinates))),
                    "colorscale": "greys",
                    "reversescale": True,
                    "showscale": False,
                },
            )
        )
        .update_layout(
            title=(
                f"{orbit.name} ground track | "
                f"Orbits: {orbit_count}"
                f"<br>{orbit_description_from_elements(elements)} @ Epoch"
            ),
            xaxis_title="Longitude [deg]",
            yaxis_title="Latitude [deg]",
        )
    )

    plot_nodes: list[PlotNode] = []

    if show_orbit_markers:
        period = orbital_period(elements.semi_major_axis)
        marker_coordinates = earth_start_of_orbit_coordinates(
            elements,
            orbit.epoch,
            int(orbit_count),
        )

        marker_epochs = [
            greenwich_full_date_from_julian_date(
                epoch_offset(
                    orbit.epoch,
                    Second(Scalar(period * orbit_number)),
                )
            )
            for orbit_number in range(len(marker_coordinates))
        ]

        plot_nodes.extend(
            PlotNode(
                name=(
                    f"orbit {orbit_number}: "
                    f"{pretty_print_full_date(marker_epoch, show_timesystem=True)}"
                ),
                coordinate=Coordinate2D(
                    Scalar(coordinate.longitude),
                    Scalar(coordinate.latitude),
                ),
                text=(
                    f"Orbit {orbit_number} @ "
                    f"{pretty_print_full_date(marker_epoch, show_timesystem=True)}"
                ),
                size=10,
                symbol="circle",
                marker_only=True,
            )
            for (orbit_number, coordinate), marker_epoch in zip(
                enumerate(marker_coordinates, start=1),
                marker_epochs,
            )
        )

    return add_plot_nodes(
        with_data_background_image(
            fig,
            image_source=background_image_path,
            x_min=-180,
            x_max=180,
            y_min=-90,
            y_max=90,
            opacity=0.5,
            set_axis_ranges=True,
            lock_aspect_ratio=False,
        ),
        plot_nodes,
    )


def visualisation_2d_ground_track_current_position(
    orbit: Orbit,
    ground_station: GroundStation,
    background_image_path: Path = EARTH_IMAGE_PATH,
    lines: bool = False,
    number_of_points: int = GROUND_TRACK_POINTS,
    orbit_count: float = 1,
) -> go.Figure:
    _validate_ground_track_settings(orbit_count, number_of_points)
    current_orbit = orbit_at_current_epoch(orbit)
    elements = orbit_elements(current_orbit)

    coordinates = geographic_coordinates_for_orbit(
        elements,
        current_orbit.epoch,
        orbit_count,
        number_of_points,
    )

    current_state = state_vector_at_time(
        elements,
        ZERO_SECONDS,
        EARTH_MU,
    )

    perigee = perigee_coordinates(
        current_orbit.epoch,
        elements,
        EARTH_MU,
    )

    apogee = apogee_coordinates(
        current_orbit.epoch,
        elements,
        EARTH_MU,
    )

    current_radius = orbital_radius_from_position_vector(current_state.position)

    current_position = geographic_coordinates_from_itrf(
        itrf_position_from_gcrf_position(
            current_orbit.epoch,
            current_state.position,
        )
    )

    ground_station_coordinate = Coordinate2D(
        Scalar(ground_station.coordinates.longitude),
        Scalar(ground_station.coordinates.latitude),
    )

    predicted_pass = orbit_epoch_of_pass_full_date(
        geographic_coordinates_from_coordinate2d(
            Coordinate2D(
                x=Scalar(ground_station.coordinates.latitude),
                y=Scalar(ground_station.coordinates.longitude),
            )
        ),
        elements,
        current_orbit.epoch,
        tolerance=Degrees(Scalar(1)),
        max_orbit_iterations=1000,
    )

    if predicted_pass is None:
        pass_date = "N/A"
    else:
        pass_date = pretty_print_full_date(predicted_pass)

    return with_data_background_image(
        figure_circle(
            add_plot_nodes(
                go.Figure()
                .add_trace(
                    go.Scatter(
                        x=[float(coordinate.longitude) for coordinate in coordinates],
                        y=[float(coordinate.latitude) for coordinate in coordinates],
                        mode="markers+lines" if lines else "markers",
                        name=f"{current_orbit.name} ground track",
                        marker={"color": "black"},
                    )
                )
                .update_layout(
                    title=(
                        f"{current_orbit.name} current ground track | "
                        f"Orbits: {orbit_count}"
                        f"<br>{orbit_description_from_elements(elements)}"
                    ),
                    xaxis_title="Longitude [deg]",
                    yaxis_title="Latitude [deg]",
                ),
                [
                    PlotNode(
                        name=f"Ground Station: {ground_station.name or 'Unnamed'}",
                        coordinate=ground_station_coordinate,
                        text=(
                            f"Ground Station: {ground_station.name or 'Unnamed'} | Predicted pass: {pass_date}"
                        ),
                        size=5,
                        symbol="circle",
                        colour="Blue",
                        marker_only=True,
                    ),
                    PlotNode(
                        name="Apogee",
                        coordinate=Coordinate2D(
                            Scalar(apogee.longitude),
                            Scalar(apogee.latitude),
                        ),
                        text="Apogee",
                        size=20,
                        symbol="circle",
                        colour="Orange",
                        marker_only=True,
                    ),
                    PlotNode(
                        name="Perigee",
                        coordinate=Coordinate2D(
                            Scalar(perigee.longitude),
                            Scalar(perigee.latitude),
                        ),
                        text="Perigee",
                        size=20,
                        symbol="circle",
                        colour="Orange",
                        marker_only=True,
                    ),
                    PlotNode(
                        name=("Position: " f"{pretty_print_full_date(
                                greenwich_full_date_from_julian_date(
                                    current_orbit.epoch
                                ),
                                show_timesystem=True,
                            )}"),
                        coordinate=Coordinate2D(
                            Scalar(current_position.longitude),
                            Scalar(current_position.latitude),
                        ),
                        text=(
                            f"Lon: {current_position.longitude:.1f}, "
                            f"Lat: {current_position.latitude:.1f} "
                            f"v={vis_viva(
                                EARTH_MU,
                                current_radius,
                                elements.semi_major_axis,
                            ):.2f}m/s "
                            f"r={current_radius:.2f}m "
                            f"t={time_since_periapsis_from_true_anomaly(elements.semi_major_axis, EARTH_MU, elements.true_anomaly, elements.eccentricity):.2f}s "
                            f"θ={elements.true_anomaly:.2f}"
                        ),
                        size=20,
                        symbol="diamond",
                        colour="Red",
                        marker_only=True,
                    ),
                ],
            ),
            ground_station_coordinate,
            ground_station.range,
            fill_colour=None,
        ),
        image_source=background_image_path,
        x_min=-180,
        x_max=180,
        y_min=-90,
        y_max=90,
        opacity=0.5,
        set_axis_ranges=True,
        lock_aspect_ratio=False,
    )
