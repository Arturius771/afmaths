import datetime
import math

from astronomy_types import (
    Date,
    Day,
    DaysOfWeek,
    DecimalTime,
    Epoch,
    FullDate,
    Hour,
    JulianDate,
    Longitude,
    Minute,
    Month,
    Obliquity,
    Radians,
    Scalar,
    Second,
    Time,
    Year,
)

from afmaths.constants import (
    HOURS_PER_DAY,
    MINUTES_PER_DAY,
    SECONDS_PER_DAY,
    SECONDS_PER_HOUR,
    SECONDS_PER_MINUTE,
)
from afmaths.geometry.geometry import normalise_angle
from afmaths.operation import (
    CUBE,
    DOUBLE,
    SQUARE,
    add,
    divide_by,
    is_divisible,
    multiply,
    negate,
    subtract,
)
from afmaths.physics.space.type_conversion_helpers import (
    decimal_time_from_time,
    fulldate_from_python_datetime,
    radians_from_degrees,
    time_from_decimal_time,
)


def date_of_easter(year: Year) -> Date:
    year_int = int(year)

    a = year_int % 19
    b = math.floor(year_int / 100)
    c = year_int % 100
    d = math.floor(b / 4)
    e = b % 4
    f = math.floor((b + 8) / 25)
    g = math.floor((b - f - 1) / 3)
    h = ((19 * a) + b - d - g + 15) % 30
    i = math.floor(c / 4)
    k = c % 4
    l = (32 + (2 * e) + (2 * i) - h - k) % 7
    m = math.floor((a + (11 * h) + (22 * l)) / 451)

    month = math.floor((h + l - (7 * m) + 114) / 31)
    day = ((h + l - (7 * m) + 114) % 31) + 1

    return Date(
        year=year,
        month=Month(month),
        day=Day(Scalar(day)),
    )


def day_number_from_date(date: Date) -> int:
    """Converts a date to the day number of the year."""
    year = date.year
    month = int(date.month)
    day = float(date.day)

    if month > 2:
        j = math.floor((month + 1) * 30.6)
        k = j - 62 if year_is_leap(year) else j - 63

        return int(k + day)

    d = (month - 1) * 62 if year_is_leap(year) else (month - 1) * 63
    f = math.floor(d / 2)

    return int(f + day)


def year_is_leap(year: Year) -> bool:
    """Determines if a given year is a leap year."""
    year_int = int(year)

    return is_divisible(year_int, 4) and (
        not is_divisible(year_int, 100) or is_divisible(year_int, 400)
    )


def julian_date_from_greenwich(date: Date) -> JulianDate:
    # TODO: update to take h:m:s
    year = int(date.year)
    month = int(date.month)
    day = float(date.day)

    if month in (1, 2):
        y = year - 1
        m = month + 12
    else:
        y = year
        m = month

    if (
        year > 1582
        or (year == 1582 and month > 10)
        or (year == 1582 and month == 10 and day > 15)
    ):
        a = math.floor(y / 100)
        b = 2 - a + math.floor(a / 4)
    else:
        b = 0

    c = math.floor((365.25 * y) - 0.75) if y < 0 else math.floor(365.25 * y)
    d = math.floor(30.6001 * (m + 1))

    return JulianDate(Scalar(b + c + d + day + 1720994.5))


def julian_date_from_full_Date(full_date: FullDate) -> JulianDate:
    """Calculates the Julian Date from a given FullDate."""
    # ISG Lecture no.2
    fd = (
        full_date.time.hour / HOURS_PER_DAY
        + full_date.time.minute / MINUTES_PER_DAY
        + full_date.time.second / SECONDS_PER_DAY
    )
    my = int((full_date.date.month - 14) / 12)
    return JulianDate(
        Scalar(
            math.floor(1461 * (full_date.date.year + 4800 + my) / 4)
            + math.floor(367 * ((full_date.date.month - 2) - (12 * my)) / 12)
            - math.floor(3 * math.floor((full_date.date.year + 4900 + my) / 100) / 4)
            + full_date.date.day
            - 32075.5
            + fd
        )
    )


def julian_date_ut1_from_julian_date_utc(
    julian_date_utc: JulianDate, delta_ut1: Second
) -> JulianDate:
    """Calculates the Julian Date in UT1 from the Julian Date in UTC and the delta UT1."""
    # MSE SFM E03
    return JulianDate(
        Scalar(float(julian_date_utc) + (float(delta_ut1) / SECONDS_PER_DAY))
    )


def julian_centuries_from_julian_date(julian_date: JulianDate) -> Scalar:
    """Calculates the number of Julian centuries that have elapsed since J2000.0. This is also known as T, the time argument."""
    # MSE SFM E03
    return Scalar(j2000_from_julian_Date(julian_date) / 36525.0)


def greenwich_date_from_julian(julian_date: JulianDate) -> Date:
    """The day part is fractional."""
    jd = float(julian_date) + 0.5
    i = math.floor(jd)
    f = jd - i

    if i > 2299160:
        a = math.floor((i - 1867216.25) / 36524.25)
        b = i + a - math.floor(a / 4) + 1
    else:
        b = i

    c = b + 1524
    d = math.floor((c - 122.1) / 365.25)
    e = math.floor(365.25 * d)
    g = math.floor((c - e) / 30.6001)

    day = c - e + f - math.floor(30.6001 * g)
    month = g - 1 if g < 13.5 else g - 13
    year = d - 4716 if month > 2.5 else d - 4715

    return Date(
        year=Year(year),
        month=Month(month),
        day=Day(Scalar(day)),
    )


def j2000_from_julian_Date(julian_date: JulianDate) -> Epoch:
    """Calculates the number of days that have elapsed since the J2000.0 epoch from a given Julian Date."""
    return epoch_from_julian_date(julian_date, negate(2451545.0))


def epoch_from_julian_date(julian_date: JulianDate, adjustment: float) -> Epoch:
    """Calculates the epoch from a given Julian Date and an adjustment value."""
    return Epoch(JulianDate(Scalar(julian_date + adjustment)))


def finding_day_of_week(julian_date: JulianDate) -> DaysOfWeek:
    """Calculates the day of the week for a given Julian Date."""
    julian_day = (float(julian_date) + 1.5) % 7
    day_number = math.floor(julian_day)

    days = [
        DaysOfWeek.Sunday,
        DaysOfWeek.Monday,
        DaysOfWeek.Tuesday,
        DaysOfWeek.Wednesday,
        DaysOfWeek.Thursday,
        DaysOfWeek.Friday,
        DaysOfWeek.Saturday,
    ]

    return days[day_number]


def decimal_time_from_hms(
    time: Time,
    twenty_four_hour_clock: bool = True,
) -> DecimalTime:
    """Converts a time value in hours, minutes, and seconds to decimal time."""
    decimal_time = decimal_time_from_time(time)

    if twenty_four_hour_clock or decimal_time <= 12:
        return DecimalTime(decimal_time)

    return DecimalTime(Scalar(decimal_time - 12))


def hms_from_decimal(decimal_time: DecimalTime) -> Time:
    """Converts a decimal time value to hours, minutes, and seconds."""
    hours, minutes, seconds = (
        time_from_decimal_time(decimal_time).hour,
        time_from_decimal_time(decimal_time).minute,
        time_from_decimal_time(decimal_time).second,
    )

    if float(decimal_time) < 0:
        hours = -hours

    return Time(
        hour=Hour(hours),
        minute=Minute(minutes),
        second=Second(seconds),
    )


def universal_time_from_local_civil(
    local_time_and_date: FullDate,
    daylight_savings_correction: Hour = Hour(0),
    timezone_offset_correction: Hour = Hour(0),
) -> FullDate:
    """Calculates the Universal Time (UT) from a given local civil time and date, considering daylight savings and timezone corrections.

    Daylight savings and timezone corrections are in hours."""
    local_date = local_time_and_date.date
    local_time = local_time_and_date.time

    zone_hour = int(local_time.hour) - daylight_savings_correction

    decimal_zone_time = decimal_time_from_hms(
        Time(
            hour=Hour(zone_hour),
            minute=local_time.minute,
            second=local_time.second,
        )
    )

    universal_time = float(decimal_zone_time) - timezone_offset_correction
    greenwich_calendar_day = float(local_date.day) + (universal_time / HOURS_PER_DAY)

    julian_date = julian_date_from_greenwich(
        Date(
            local_date.year,
            local_date.month,
            Day(Scalar(greenwich_calendar_day)),
        )
    )

    greenwich_date = greenwich_date_from_julian(julian_date)

    utc = hms_from_decimal(
        DecimalTime(
            Scalar(
                HOURS_PER_DAY
                * (greenwich_calendar_day - math.floor(greenwich_calendar_day))
            )
        )
    )

    return FullDate(
        date=Date(
            greenwich_date.year,
            greenwich_date.month,
            Day(Scalar(math.floor(greenwich_date.day))),
        ),
        time=utc,
    )


def universal_to_local_civil_time(
    universal_time_and_date: FullDate,
    timezone_offset_correction: Hour = Hour(0),
    daylight_savings_correction: Hour = Hour(0),
) -> FullDate:
    """Calculates the local civil time from a given Universal Time (UT) and date, considering timezone and daylight savings corrections."""
    greenwich_date = universal_time_and_date.date
    utc = universal_time_and_date.time

    decimal_hours = decimal_time_from_hms(utc)
    local_civil_time = (
        float(decimal_hours) + timezone_offset_correction + daylight_savings_correction
    )

    julian_date = julian_date_from_greenwich(greenwich_date)
    local_julian_date = JulianDate(
        Scalar(julian_date + (local_civil_time / HOURS_PER_DAY))
    )

    local_date = greenwich_date_from_julian(local_julian_date)
    integer_day = math.floor(local_date.day)

    local_time = hms_from_decimal(
        DecimalTime(Scalar((local_date.day - integer_day) * HOURS_PER_DAY))
    )

    return FullDate(
        date=Date(
            year=local_date.year,
            month=local_date.month,
            day=Day(Scalar(integer_day)),
        ),
        time=local_time,
    )


def greenwich_sidereal_time_from_universal(universal_time_and_date: FullDate) -> Time:
    date = universal_time_and_date.date
    time = universal_time_and_date.time

    julian_date = julian_date_from_greenwich(date)
    s = j2000_from_julian_Date(julian_date)
    t = float(s) / 36525.0

    t0 = 6.697374558 + (2400.051336 * t) + (0.000025862 * t**2)
    t1 = t0 % HOURS_PER_DAY

    universal_time = decimal_time_from_hms(time)
    gst = (float(universal_time) * 1.002737909 + t1) % HOURS_PER_DAY

    return hms_from_decimal(DecimalTime(Scalar(gst)))


def universal_time_from_greenwich(
    greenwich_date_and_sidereal_time: FullDate,
) -> FullDate:
    greenwich_date = greenwich_date_and_sidereal_time.date
    greenwich_sidereal_time = greenwich_date_and_sidereal_time.time

    julian_date = julian_date_from_greenwich(greenwich_date)
    s = j2000_from_julian_Date(julian_date)
    t = s / 36525.0

    t0 = 6.697374558 + (2400.051336 * t) + (0.000025862 * t**2)
    t1 = t0 % HOURS_PER_DAY

    gst_decimal = decimal_time_from_hms(greenwich_sidereal_time)
    universal_time = ((gst_decimal - t1) % HOURS_PER_DAY) * 0.9972695663

    utc = hms_from_decimal(DecimalTime(Scalar(universal_time)))

    return FullDate(
        date=greenwich_date,
        time=utc,
    )


def local_sidereal_time_from_greenwich_sidereal(
    greenwich_sidereal_time: Time,
    longitude: Longitude,
) -> Time:
    gst_decimal = decimal_time_from_hms(greenwich_sidereal_time)

    longitude_degrees = math.degrees(float(longitude))
    offset_hours = longitude_degrees / 15

    local_sidereal_time = (float(gst_decimal) + offset_hours) % HOURS_PER_DAY

    return hms_from_decimal(DecimalTime(Scalar(local_sidereal_time)))


def greenwich_sidereal_time_from_local_sidereal(
    local_sidereal_time: Time,
    longitude: Longitude,
) -> Time:
    lst_decimal = decimal_time_from_hms(local_sidereal_time)

    longitude_degrees = math.degrees(float(longitude))
    offset_hours = longitude_degrees / 15

    greenwich_sidereal_time = (float(lst_decimal) - offset_hours) % HOURS_PER_DAY

    return hms_from_decimal(DecimalTime(Scalar(greenwich_sidereal_time)))


def modified_julian_Date(jd: JulianDate) -> JulianDate:
    return JulianDate(Scalar(jd - 2400000.5))


def hours_from_seconds(seconds: Second) -> Hour:
    return Hour(int(seconds / 3600))


def minutes_from_seconds(seconds: Second) -> Minute:
    return Minute(int(seconds / SECONDS_PER_MINUTE))


def time_from_seconds(total_seconds: Second) -> Time:
    hours = hours_from_seconds(total_seconds)

    seconds_after_hours = Second(Scalar(float(total_seconds - hours * 3600)))
    minutes = minutes_from_seconds(seconds_after_hours)

    remaining_seconds = Second(Scalar(float(seconds_after_hours - minutes * 60)))

    return Time(hours, minutes, remaining_seconds)


def time_from_day_fraction(fraction: float) -> Time:
    """Calculates the time based on what fraction of the day has elapsed."""
    if not 0 <= fraction < 1:
        raise ValueError(f"Day fraction must be between 0 and 1, received {fraction}")

    return time_from_seconds(Second(Scalar(SECONDS_PER_DAY * fraction)))


def date_from_day_number(day_number: int, year: Year) -> Date:
    month = 1
    day = 1
    month_days = [
        31,
        29 if year_is_leap(year) else 28,
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ]
    sum = 0
    for index in range(len(month_days)):
        sum += month_days[index]
        if sum >= day_number:
            month = index + 1
            day = day_number - sum + month_days[index]
            break

    return Date(year, Month(int(month)), Day(Scalar(day)))


def greenwich_mean_sidereal_time_seconds_from_julian_date(jd: JulianDate) -> Second:
    """Calculates the Greenwich Mean Sidereal Time (GMST) in seconds from a given Julian Date."""
    # SFM E03
    T = julian_centuries_from_julian_date(jd)

    return Second(
        Scalar(
            67310.54841
            + (876600 * 3600 + 8640184.812866) * T
            + 0.093104 * T**2
            - 6.2e-6 * T**3
        )
    )


def greenwich_apparent_sidereal_time_from_julian_date(
    jd: JulianDate,
    delta_precession_vernal_equinox: float,
    obliquity_ecliptic: Obliquity,
) -> Second:
    """Calculates the Greenwich Apparent Sidereal Time (GAST) in seconds from a given Julian Date."""
    # SFM E03
    gmst = greenwich_mean_sidereal_time_seconds_from_julian_date(jd)

    return add(gmst)(
        multiply(delta_precession_vernal_equinox)(math.cos(float(obliquity_ecliptic)))
    )


def greenwich_mean_sidereal_time_radians_from_julian_date(jd: JulianDate) -> Radians:
    """Calculates the Greenwich Mean Sidereal Time (GMST) in radians from a given Julian Date."""
    j200 = j2000_from_julian_Date(jd)
    jd_centuries = j200 / 36525
    gmstDegrees = add(280.46061837)(
        add(multiply(360.98564736629)(j200))(
            subtract(divide_by(38710000)(CUBE(jd_centuries)))(
                multiply(0.000387933)(SQUARE(jd_centuries))
            )
        )
    )

    return radians_from_degrees(gmstDegrees % 360)


def earth_rotation_angle_from_greenwich_apparent_sidereal_time(gast: Second) -> Radians:
    """Calculates the Earth Rotation Angle (ERA) in radians from a given Greenwich Apparent Sidereal Time (GAST)."""
    gast_seconds = gast % SECONDS_PER_DAY

    return Radians(Scalar(math.radians(gast_seconds * 1 / 240)))


def earth_rotation_angle(jd: JulianDate) -> Radians:
    # ISG lecture no. 2
    return Radians(
        Scalar(
            normalise_angle(
                DOUBLE(
                    multiply(math.pi)(
                        add(0.7790572732640)(
                            multiply(1.00273781191135448)(j2000_from_julian_Date(jd))
                        )
                    )
                )
            )
        )
    )


def seconds_from_minutes(min: Minute) -> Second:
    """Calculates the number of seconds that have elapsed in a given number of minutes."""
    return multiply(min)(SECONDS_PER_MINUTE)


def seconds_from_hours(hours: Hour) -> Second:
    """Calculates the number of seconds that have elapsed in a given number of hours."""
    return multiply(hours)(SECONDS_PER_HOUR)


def epoch_offset(epoch: Epoch, offset: Second) -> Epoch:
    """Assumes an average Earth day."""
    return Epoch(JulianDate(Scalar(add(epoch)(divide_by(SECONDS_PER_DAY)(offset)))))


def time_from_julian_date(julian_date: JulianDate) -> Time:
    """Calculates the time based on the fractional part of a Julian Date."""
    date = greenwich_date_from_julian(julian_date)
    day_fraction = float(date.day) - math.floor(float(date.day))

    return time_from_day_fraction(day_fraction)


def seconds_from_julian_date_delta(delta: JulianDate) -> Second:
    """Calculates the number of seconds that have elapsed in a Julian Date delta"""
    return Second(Scalar(float(delta) * SECONDS_PER_DAY))


def julian_date_now(timesystem: datetime.timezone = datetime.UTC) -> JulianDate:
    """Expressed in UTC by default."""
    return julian_date_from_full_Date(
        fulldate_from_python_datetime(datetime.datetime.now(timesystem))
    )


def julian_date_delta(
    epoch: JulianDate, to_time: JulianDate = julian_date_now()
) -> JulianDate:
    """Calculates the difference between two Julian Dates."""
    return JulianDate(Scalar(to_time - epoch))


def greenwich_full_date_from_julian_date(jd: JulianDate) -> FullDate:
    date = greenwich_date_from_julian(jd)
    time = time_from_julian_date(jd)
    return FullDate(date, time)


def pretty_print_time(time: Time) -> str:
    """Returns a human-readable string representation of a Time."""
    return f"{time.hour}:{time.minute}:{time.second:.2f}"


def pretty_print_date(date: Date) -> str:
    """Returns a human-readable string representation of a Date."""
    return f"{date.year}-{date.month}-{math.floor(float(date.day))}"


def pretty_print_full_date(
    fd: FullDate,
    timesystem: str = "UTC",
    show_timesystem: bool = False,
) -> str:
    """Returns a human-readable string representation of a FullDate."""
    suffix = f" {timesystem}" if show_timesystem else ""

    return f"{pretty_print_date(fd.date)} " f"{pretty_print_time(fd.time)}" f"{suffix}"


def countdown(current_time: FullDate, target_time: FullDate) -> str:
    """Calculates the countdown from the current time to a target time."""
    current_jd = julian_date_from_full_Date(current_time)
    target_jd = julian_date_from_full_Date(target_time)

    delta_seconds = float(
        seconds_from_julian_date_delta(julian_date_delta(current_jd, target_jd))
    )

    if delta_seconds < 0:
        return "Target time has already passed."

    hours = int(delta_seconds // SECONDS_PER_HOUR)
    minutes = int((delta_seconds % SECONDS_PER_HOUR) // SECONDS_PER_MINUTE)
    seconds = int(delta_seconds % SECONDS_PER_MINUTE)

    return f"{hours}h {minutes}m {seconds}s"
