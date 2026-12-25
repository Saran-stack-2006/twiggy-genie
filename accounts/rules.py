DIETS = ("veg", "jain", "eggetarian", "nonveg")
ALLERGENS = ("dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut")

CITY_CENTRES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}

_SYNONYMS = {
    "peanuts": "peanut", "groundnut": "peanut", "groundnuts": "peanut",
    "milk": "dairy", "lactose": "dairy", "eggs": "egg",
    "nuts": "tree_nut", "tree_nuts": "tree_nut", "treenut": "tree_nut",
    "prawn": "shellfish", "prawns": "shellfish", "seafood": "shellfish",
    "wheat": "gluten", "soya": "soy",
}


def normalize_allergen(value):
    a = str(value).strip().lower().replace(" ", "_").replace("-", "_")
    return _SYNONYMS.get(a, a)


def normalize_city(value):
    v = str(value).strip().lower()
    return next((c for c in CITY_CENTRES if c.lower() == v), None)