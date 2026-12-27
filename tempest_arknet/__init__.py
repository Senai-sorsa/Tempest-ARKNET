"""Python API for Tempest-ARKNET: weather and its distributions above a launch site.

Same interface as dynamics/tools/weather/earthgram. See api.py for usage and README.md for setup.
"""
from .api import (LaunchSite, MonteCarlo, Profile, TempestNotFound, check_install, global_atmosphere,
                  global_atmosphere_places, is_installed, launch_window, monte_carlo, profile, set_speed_of_sound)
from .corridor import Corridor
from .export import openrocket_wind_csv, summary_table

# Model release label (not the pip version, which PEP 440 would normalise "1.001" -> "1.1"). 1.001 = the regional models + the
# 0-18 km global generator models/global/bundle_v3 as compared with Earth-GRAM 2016; the 0-80 km rebuild will be 2.
MODEL_VERSION = "1.001"
MODEL_NAME = "Initial Tempest"

__all__ = [
    "LaunchSite", "Profile", "MonteCarlo", "profile", "monte_carlo", "launch_window", "global_atmosphere",
    "global_atmosphere_places",
    "TempestNotFound", "check_install", "is_installed", "set_speed_of_sound",
    "openrocket_wind_csv", "summary_table", "Corridor",
]
