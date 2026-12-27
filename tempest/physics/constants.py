"""One set of physical constants (SI) for the V4 modules. Older modules keep their own values until a test supports a change."""
CP = 1004.68            # J kg-1 K-1, dry air at constant pressure
R_D = 287.058           # J kg-1 K-1, dry air
R_V = 461.5             # J kg-1 K-1, water vapour
G0 = 9.80665            # m s-2, standard gravity
P0 = 100000.0           # Pa, reference pressure
R_EARTH = 6371000.0     # m, mean radius
OMEGA = 7.2921159e-5    # rad s-1, rotation rate
KAPPA = R_D / CP
GAMMA_D = G0 / CP       # K m-1, dry adiabatic lapse rate
