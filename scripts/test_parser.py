import sys
sys.stdout.reconfigure(encoding='utf-8')
from backend.character_builder import parse_user_intent


def run_tests():
    cases = [
        (
            "Build a level 19 Leshy Druid with the Herbalist background and taking Green Tongue, Timber Transformation, and Cloud Jump feats",
            {"level": 19, "class": "Druid", "ancestry": "Leshy", "background": "Herbalist", "feats": {"Green Tongue", "Timber Transformation", "Cloud Jump"}},
        ),
        (
            "make a level 19 orc barbarian with gladiator background and greataxe with sudden charge and scare to death",
            {"level": 19, "class": "Barbarian", "ancestry": "Orc", "background": "Gladiator", "weapon": "Greataxe", "feats": {"Sudden Charge", "Scare to Death"}},
        ),
        (
            "Level: 19\nClass: Rogue\nAncestry: Catfolk\nBackground: Street Urchin\nFeats: Nimble Dodge, Mobility, Cloud Jump",
            {"level": 19, "class": "Rogue", "ancestry": "Catfolk", "background": "Street Urchin", "feats": {"Nimble Dodge", "Mobility", "Cloud Jump"}},
        ),
        (
            "create a level 19 dwarf champion with blacksmith background and shield block, quick shield block",
            {"level": 19, "class": "Champion", "ancestry": "Dwarf", "background": "Artisan", "weapon": "Shield", "feats": {"Shield Block", "Quick Shield Block"}},
        ),
        (
            "build a level 10 human fighter with field medic background and battle medicine, sudden charge",
            {"level": 10, "class": "Fighter", "ancestry": "Human", "background": "Field Medic", "feats": {"Battle Medicine", "Sudden Charge"}},
        ),
    ]

    for prompt, expected in cases:
        res = parse_user_intent(prompt)
        print(f"L{res['level']} {res['ancestry']} ({res['heritage']}) {res['class']} -- Bg: {res['background']} -- Wpn: {res['weapon']} -- Feats: {res['feats']}")
        assert res["level"] == expected["level"], f"Expected level {expected['level']}, got {res['level']}"
        assert res["class"] == expected["class"], f"Expected class {expected['class']}, got {res['class']}"
        assert res["ancestry"] == expected["ancestry"], f"Expected ancestry {expected['ancestry']}, got {res['ancestry']}"
        assert res["background"] == expected["background"], f"Expected bg {expected['background']}, got {res['background']}"
        if "weapon" in expected:
            assert res["weapon"] == expected["weapon"], f"Expected weapon {expected['weapon']}, got {res['weapon']}"
        parsed_feats_lower = {f.lower() for f in res["feats"]}
        for req_feat in expected["feats"]:
            assert req_feat.lower() in parsed_feats_lower, f"Missing feat '{req_feat}' in {res['feats']}"

    print("[+] All parser assertions PASSED!")


if __name__ == "__main__":
    run_tests()
