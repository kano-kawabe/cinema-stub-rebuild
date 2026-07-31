"""Stamp Book display definitions.

Add collection-count achievements here. Their unlock thresholds and Stamp
Book cards are derived from the same data, so routes and services stay in
sync.
"""

DOUBLE_FEATURE_ACHIEVEMENT = "double_feature"
FIVE_STAR_CLUB_ACHIEVEMENT = "five_star_club"
FAN_FAVORITE_ACHIEVEMENT = "fan_favorite"


ACHIEVEMENT_CATALOG = (
    {
        "key": DOUBLE_FEATURE_ACHIEVEMENT,
        "name": "DOUBLE FEATURE",
        "description": "Watched the same movie twice.",
        "seal_type": "double-ticket",
        "seal_label": "2×",
        "unlock_type": "special",
        "unlock_value": DOUBLE_FEATURE_ACHIEVEMENT,
    },
    {
        "key": FIVE_STAR_CLUB_ACHIEVEMENT,
        "name": "FIVE STAR CLUB",
        "description": "Gave 10 movies a five-star rating.",
        "seal_type": "star",
        "seal_label": "5",
        "unlock_type": "special",
        "unlock_value": FIVE_STAR_CLUB_ACHIEVEMENT,
    },
    {
        "key": FAN_FAVORITE_ACHIEVEMENT,
        "name": "FAN FAVORITE",
        "description": "Saved 50 favorite movie memories.",
        "seal_type": "heart",
        "seal_label": "50",
        "unlock_type": "special",
        "unlock_value": FAN_FAVORITE_ACHIEVEMENT,
    },
    {
        "key": "first_reel",
        "name": "FIRST REEL",
        "description": "Collected 10 ticket stubs.",
        "seal_type": "reel",
        "seal_label": "10",
        "unlock_type": "milestone",
        "unlock_value": 10,
    },
    {
        "key": "feature_presentation",
        "name": "FEATURE PRESENTATION",
        "description": "Collected 30 ticket stubs.",
        "seal_type": "reel",
        "seal_label": "30",
        "unlock_type": "milestone",
        "unlock_value": 30,
    },
    {
        "key": "silver_screen",
        "name": "SILVER SCREEN",
        "description": "Collected 50 ticket stubs.",
        "seal_type": "reel",
        "seal_label": "50",
        "unlock_type": "milestone",
        "unlock_value": 50,
    },
    {
        "key": "grand_finale",
        "name": "GRAND FINALE",
        "description": "Collected 100 ticket stubs.",
        "seal_type": "reel",
        "seal_label": "100",
        "unlock_type": "milestone",
        "unlock_value": 100,
    },
)


ACHIEVEMENT_MILESTONES = tuple(
    definition["unlock_value"]
    for definition in ACHIEVEMENT_CATALOG
    if definition["unlock_type"] == "milestone"
)


def build_achievement_stamps(
    unlocked_milestones,
    unlocked_special,
):
    """Build Stamp Book cards from the shared catalog."""

    stamps = []

    for definition in ACHIEVEMENT_CATALOG:
        stamp = {
            key: value
            for key, value in definition.items()
            if key not in {"unlock_type", "unlock_value"}
        }

        if definition["unlock_type"] == "milestone":
            stamp["unlocked"] = (
                definition["unlock_value"]
                in unlocked_milestones
            )
        else:
            stamp["unlocked"] = (
                definition["unlock_value"]
                in unlocked_special
            )

        stamps.append(stamp)

    return stamps
