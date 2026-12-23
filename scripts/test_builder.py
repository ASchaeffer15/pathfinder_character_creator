import sys
sys.stdout.reconfigure(encoding='utf-8')
from backend.character_builder import parse_user_intent, build_character


def run_tests():
    prompts = [
        'Build a level 19 Leshy Druid with the Herbalist background and taking Green Tongue, Timber Transformation, and Cloud Jump feats',
        'make a level 19 orc barbarian with gladiator background and greataxe with sudden charge and scare to death',
        'create a level 19 dwarf champion with blacksmith background and shield block, quick shield block',
        'Level: 19, Class: Rogue, Ancestry: Catfolk, Background: Street Urchin, Feats: Nimble Dodge, Mobility, Cloud Jump',
        'Build a level 1 Elf Wizard with Scholar background'
    ]

    for p in prompts:
        intent = parse_user_intent(p)
        char = build_character(
            level=intent['level'],
            class_name=intent['class'],
            ancestry_name=intent['ancestry'],
            heritage_name=intent['heritage'],
            background_name=intent['background'],
            requested_feats=intent['feats'],
            weapon_preference=intent['weapon'],
            hero_name=intent['hero_name']
        )
        print("PROMPT:", p[:65])
        print(f"  -> Forged: Level {char['level']} {char['ancestry']} ({char['heritage']}) {char['class']}")
        print(f"  -> Background: {char['background']}, HP: {char['currentHp']}, AC: {char['ac']}")
        print(f"  -> Primary Weapon: {char['strikes'][0]['name']}")

        # Verify requested feats were injected
        feat_names = {f['name'].lower() for f in char['feats']}
        for rf in intent['feats']:
            assert rf.lower() in feat_names, f"Requested feat '{rf}' not injected into {char['class']}"

        # Verify no duplicate free boosts
        assert len(char['freeBoosts']) == len(set(char['freeBoosts'])), f"Duplicate freeBoosts: {char['freeBoosts']}"
        assert len(char['freeBoosts']) == 4, f"Expected 4 freeBoosts, got {char['freeBoosts']}"

        # Verify non-Humans do not receive Human-only Clever Improviser / Heroic Presence
        if char['ancestry'].lower() != 'human':
            assert 'clever improviser' not in feat_names, f"Human feat leaked onto {char['ancestry']}"
            assert 'heroic presence' not in feat_names, f"Human feat leaked onto {char['ancestry']}"

        # Verify Level 1 rules (no Resilient armor rune, legal 9-boost ability sum)
        if char['level'] == 1:
            assert 'Resilient' not in char['armorName'], f"Level 1 character should not have Resilient rune: {char['armorName']}"
            score_sum = sum(v['score'] for v in char['abilities'].values())
            assert score_sum == 78, f"Expected 9 boosts at Level 1 (sum 78), got {score_sum}: {char['abilities']}"

        print("-------------------------------------------------------------")

    print("[+] All character builder assertions PASSED!")


if __name__ == "__main__":
    run_tests()
