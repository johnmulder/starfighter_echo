"""The playable dialogue script. Each key names its performance in assets/voices."""

SCRIPT = {
    "kit_porch": (
        "KIT",
        "Dad used to flash the porch light like that\nwhen it was time to come home.",
    ),
    "kit_promise": ("KIT", "Give me that minute. I’ll have a squadron."),
    "kit_memory": ("KIT", "Mara, the Echo drive rewinds time.\nOnly I remember the other flights."),
    "kit_recording": (
        "KIT",
        "One’s a recording. Every turn, every shot.\nIt ends exactly where I did.",
    ),
    "kit_together": ("KIT", "I’ll take the other. Half a second together\nand the armor opens."),
    "kit_formation": ("KIT", "Four of me. Let’s make this one count."),
    "kit_opening": ("KIT", "Mara, we’ve got an opening!"),
    "kit_beam": ("KIT", "I saved him from the beam. He faded anyway."),
    "kit_rewound": ("KIT", "That’s where I chose to rewind."),
    "kit_death": ("KIT", "That’s where I died on that flight."),
    "kit_fade": ("KIT", "That’s as far as that echo goes."),
    "kit_unarmed": ("KIT", "No shots on that pass. My echo won’t fire."),
    "kit_ready": ("KIT", "I know when the armor opens. I can be ready."),
    "kit_keep": ("KIT", "If I keep that pass, I can take the other wing."),
    "kit_alone": ("KIT", "Mara won’t remember that pass. I will."),
    "kit_alive": ("KIT", "I felt that. How am I still here?"),
    "mara_light": ("MARA", "Kit? Watch my bow light. Two short, one long."),
    "mara_ferry": (
        "MARA",
        "We’re the last ferry out of Lumen. Eighty-six aboard.\nThat carrier’s main gun is locked on us.",
    ),
    "mara_squadron": (
        "MARA",
        "By the time you’re in range, we’ll have a minute.\nKit, where’s your squadron?",
    ),
    "mara_double": ("MARA", "Kit, I’m reading two fighters.\nBoth transmitting your call sign."),
    "mara_plan": ("MARA", "Then leave an echo firing at one relay."),
    "mara_brother": ("MARA", "There’s your squadron, little brother."),
    "mara_clear": ("MARA", "Kit? The carrier’s gone. We’re clear."),
    "mara_copy": ("MARA", "Kit, do you copy?"),
    "mara_plead": ("MARA", "Come on, little brother. Give me a light."),
    "mara_relief": ("MARA", "There you are."),
    "mara_home": ("MARA", "Come on home, kid."),
    "mara_left": ("MARA", "Then leave an echo firing at the left relay."),
    "mara_right": ("MARA", "Then leave an echo firing at the right relay."),
    "mara_unarmed": (
        "MARA",
        "This one never fired. Next pass, record yourself\nholding one relay.",
    ),
    "mara_longer": (
        "MARA",
        "We need a longer recording. Keep firing\nat one wing past sixteen seconds.",
    ),
    "mara_missed": (
        "MARA",
        "That pass missed the relays. Next time,\nleave an echo firing at one.",
    ),
    "mara_timeout": ("MARA", "Kit, the main gun’s firing—"),
    "mara_sweep": ("MARA", "The sweep caught you. Kit, do you read me?"),
    "mara_lost": ("MARA", "The core’s open. Kit? I’ve lost your signal."),
    "mara_dark": ("MARA", "I saw your light go out. Kit, come in."),
}

VOICES = {line: stem for stem, line in SCRIPT.items()}
