"""Reviewed model scope, page anchors, and synthetic maintenance event taxonomy."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Manual:
    name: str
    version: str
    pages: int
    digest: str
    safety: int
    warnings: tuple[tuple[str, str], ...]
    faults: tuple[int, ...]
    specs: tuple[int, ...]


LATHE, SAW, DUST = "G0844", "G0919", "G1029Z2"
BOOKS = {
    LATHE: Manual(
        "Wood lathe",
        "2.12.19 + update",
        50,
        "401b872d8f1dfe1b6429f77f6b5957f1fae8ecaa4e67a4ce61808b0c2240d712",
        35,
        (("To reduce risk of shock", "or service."),),
        (36, 37),
        (10, 11),
    ),
    SAW: Manual(
        "Resaw bandsaw",
        "2.02.26",
        140,
        "b93655c01197f71bf880b5d6cfd32e60b4ecfe1d83e0b54be16da0fbb0223a99",
        60,
        (("These instructions are", "procedure!"),),
        tuple(range(71, 80)),
        (16, 17, 18),
    ),
    DUST: Manual(
        "Dust collector",
        "2.08.18",
        56,
        "07d1478e502394d6457b3ef2760b19b46f745f8aa5f5d864fb16f8cf9b7746ef",
        38,
        (("Always disconnect power", "al injury."), ("Always wear a respirator", "problems.")),
        (40, 41),
        (7, 8),
    ),
}
ASSETS = {
    "L-01": (LATHE, "Turning · Bay 1"),
    "L-02": (LATHE, "Turning · Bay 2"),
    "B-07": (SAW, "Resaw · Line 1"),
    "B-08": (SAW, "Resaw · Line 2"),
    "D-12": (DUST, "Extraction · West"),
    "D-14": (DUST, "Extraction · East"),
}

# Topic keys on troubleshooting tables are PDF page and zero-based detected row.
# Aliases describe symptoms. They never supply technical answer text.
ALIASES = {
    LATHE: {
        "36.2": r"won.t start|not start|no start|breaker|fuse|fails? to start",
        "36.3": r"stall|underpower|los(es|ing) power",
        "37.2": r"(startup|start.up|workpiece|start).*(vibrat|shak)|(shak|vibrat).*(start|workpiece)",
        "36.4": r"vibrat|shak|grind|nois|rattl|loud|wobbl",
        "37.1": r"finish|rough surface",
        "37.3": r"chisel|tool grabs",
        "37.4": r"tailstock.*(slip|loose|move|shift|slide|drift|load)",
        "37.5": r"spindle.*(slow|power|weak)|slipping belt|belt slip|weak spindle",
        "37.6": r"quill.*(stuck|move|jam|forward)|stuck quill|handwheel",
        "37.7": r"\bdro\b|readout",
        "bearings": r"bearings?.*(grease|oil|lubric)|(?:grease|oil|lubricat\w*) .*bearing",
        "daily": r"daily|each day",
        "monthly": r"monthly|belt (check|inspection)|how often.*belt",
        "quill": r"(lubricat|grease).*quill|quill.*(lubricat|grease)",
        "tach": r"p0844075v3|tachometer.*(number|part)|part.*tachometer",
    },
    SAW: {
        "dro": r"hyphen|minus|negative|dro error",
        "73.2": r"(blade )?motors?.*(hot|overheat|heat up)|(hot|overheat\w*).*motor",
        "74.2": r"(hydraulic|oil).*(hot|overheat|heat up)|(hot|overheat\w*).*(hydraulic|oil)",
        "74.3": r"pump.*(nois|loud|cavitat|erratic|whin)|noisy pump|hydraulic.*erratic",
        "71.1": r"dead.*panel|panel.*dead|hydraulic motor.*start",
        "72.1": r"elevation.*(fail|work|stuck)",
        "73.1": r"blade motor.*start",
        "74.1": r"underpower|blade.*(stall|stops|weak)",
        "75.2": r"vibrat|rattl|shak",
        "75.3": r"thump",
        "76.1": r"squeal",
        "77.1": r"snapp?|break(ing|s|age)?|broken blade",
        "78.1": r"one side|uneven wear",
        "78.2": r"dull",
        "78.3": r"crooked|uneven cut",
        "78.4": r"scoring|rough cut",
        "79.1": r"slip.*conveyor|conveyor.*slip|workpiece slips",
        "daily": r"daily|each day",
        "weekly": r"weekly|each week",
        "monthly": r"monthly|each month",
        "conveyor": r"clean.*conveyor|conveyor.*clean",
    },
    DUST: {
        "40.1": r"won.t start|not start|no start|breaker|fuse|fails? to start",
        "40.2": r"vibrat|shak|grind|nois|rattl|loud|wobbl",
        "41.3": r"blow|escap|airborne|into the air|leaking dust",
        "41.2": r"(poor|low|weak|lost|losing|no|bad|reduced|little).*(suction|flow|collection|pickup|performance)|suction.*(poor|weak|drop|low|loss)|not (collect|pick)|barely.*(pick|collect)|clog|blockage",
        "daily": r"daily|each day",
        "bearings": r"bearing.*(grease|oil|lubric)|(?:grease|oil|lubricat\w*) .*bearing",
        "bags": r"empty.*bag|bag.*empty|respirator|protective equipment",
    },
}
for aliases in ALIASES.values():
    aliases["safety"] = r"safety|precautions|disconnect|warnings?"

# symptom, root cause, completed action, part (if used)
EVENTS = {
    LATHE: {
        "37.4": (
            "Tailstock shifts under load",
            "Loose mounting nut",
            "Tightened the tailstock mounting nut",
            "",
        ),
        "37.5": ("Slow spindle startup", "Belt slipping", "Adjusted belt tension", ""),
        "36.4": (
            "Noisy operation",
            "Worn V-belt",
            "Replaced V-belt and checked alignment",
            "V-belt",
        ),
        "37.1": ("Poor surface finish", "Dull tool", "Sharpened tooling", ""),
        "36.3": ("Lathe stalls", "Worn motor brushes", "Replaced brushes", "Brush set"),
        "37.2": ("Startup vibration", "Off-center workpiece", "Remounted workpiece on center", ""),
        "37.6": ("Stuck quill", "Keyway misaligned", "Aligned quill keyway", ""),
        "36.2": ("Will not start", "Worn brushes", "Replaced motor brushes", "Brush set"),
    },
    SAW: {
        "dro": ("Minus sign on DRO", "Incorrect zero reference", "Recalibrated DRO", ""),
        "73.2": (
            "Blade motor overheating",
            "Excessive feed rate",
            "Reduced feed rate and workload",
            "",
        ),
        "74.2": (
            "Hydraulic oil overheating",
            "Dirty cooler fins",
            "Cleaned cooler fins and fan",
            "",
        ),
        "74.3": (
            "Noisy hydraulic pump",
            "Restricted suction screen",
            "Serviced suction screen",
            "",
        ),
        "78.2": ("Premature blade dulling", "Excessive feed rate", "Reduced feed rate", ""),
        "79.1": ("Workpiece slipping on conveyor", "Oily rollers", "Cleaned conveyor rollers", ""),
        "78.1": ("Blade wears on one side", "Pitch on wheels", "Cleaned wheels", ""),
    },
    DUST: {
        "41.2": ("Weak suction", "Duct obstruction", "Cleared duct restriction", ""),
        "41.3": ("Sawdust escaping into air", "Loose bag clamp", "Secured bag clamp", ""),
        "40.1": ("Will not start", "Faulty switch", "Replaced switch", "Switch"),
        "40.2": ("Loud vibration", "Damaged fan cover", "Replaced fan cover", "Fan cover"),
    },
}
