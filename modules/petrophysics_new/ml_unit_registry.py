# ml_unit_registry.py

ML_UNIT_REGISTRY = {

    "GR": {
        "standard_unit": "gAPI",

        "aliases": [
            "GR",
            "GAMMA",
            "GAMMA RAY"
        ],

        "units": {
            "gAPI": 1.0,
            "API": 1.0,
            "GAPI": 1.0,
        }
    },

    "NPHI": {
        "standard_unit": "v/v",

        "aliases": [
            "NPHI",
            "PHI",
            "NEUT"
        ],

        "units": {
            "v/v": 1.0,
            "pu": 0.01,
            "%": 0.01
        }
    },

    "RHOB": {
        "standard_unit": "g/cc",

        "aliases": [
            "RHOB",
            "DEN",
            "DENS"
        ],

        "units": {
            "g/cc": 1.0,
            "kg/m3": 0.001
        }
    },

    "DT": {
        "standard_unit": "us/ft",

        "aliases": [
            "DT",
            "DTC",
            "SONIC"
        ],

        "units": {
            "us/ft": 1.0,
            "us/m": 1 / 3.28084
        }
    },

    "RT": {
        "standard_unit": "ohm.m",

        "aliases": [
            "RT",
            "RES",
            "ILD",
            "LLD"
        ],

        "units": {
            "ohm.m": 1.0
        }
    },

    "CALI": {
        "standard_unit": "inch",

        "aliases": [
            "CALI",
            "CAL"
        ],

        "units": {
            "inch": 1.0,
            "mm": 1 / 25.4
        }
    }
}