import srdData from '../data/srdRemasterData.json';

// Build a fast lookup map for all SRD feats to populate rich descriptions and action costs
const SRD_FEATS_LOOKUP = (() => {
  const map = new Map();
  const categories = ['class_feats', 'ancestry_feats', 'skill_feats', 'general_feats', 'archetype_feats'];
  
  for (const cat of categories) {
    const data = srdData[cat] || {};
    if (Array.isArray(data)) {
      for (const f of data) {
        if (f?.name) map.set(f.name.toLowerCase(), f);
      }
    } else if (typeof data === 'object') {
      for (const sub of Object.values(data)) {
        if (Array.isArray(sub)) {
          for (const f of sub) {
            if (f?.name) map.set(f.name.toLowerCase(), f);
          }
        } else if (typeof sub === 'object' && sub !== null) {
          for (const list of Object.values(sub)) {
            if (Array.isArray(list)) {
              for (const f of list) {
                if (f?.name) map.set(f.name.toLowerCase(), f);
              }
            }
          }
        }
      }
    }
  }
  return map;
})();

const SRD_SPELLS_LOOKUP = (() => {
  const map = new Map();
  const list = srdData.spells || [];
  for (const s of list) {
    if (s?.name) map.set(s.name.toLowerCase(), s);
  }
  return map;
})();

export const calcMod = (score) => Math.floor(((parseInt(score, 10) || 10) - 10) / 2);

export const numToRankLetter = (num) => {
  const n = parseInt(num, 10) || 0;
  if (n >= 8) return 'L';
  if (n >= 6) return 'M';
  if (n >= 4) return 'E';
  if (n >= 2) return 'T';
  return 'U';
};

export const numToRankName = (num) => {
  const n = parseInt(num, 10) || 0;
  if (n >= 8) return 'Legendary';
  if (n >= 6) return 'Master';
  if (n >= 4) return 'Expert';
  if (n >= 2) return 'Trained';
  return 'Untrained';
};

export const rankLetterToBonus = (rank) => {
  switch (rank) {
    case 'T': return 2;
    case 'E': return 4;
    case 'M': return 6;
    case 'L': return 8;
    default: return 0;
  }
};

/**
 * Parses a Pathbuilder 2e JSON object (or string) into the application's character state.
 */
export function parsePathbuilderJson(rawInput) {
  let parsed = rawInput;
  if (typeof rawInput === 'string') {
    try {
      parsed = JSON.parse(rawInput);
    } catch {
      throw new Error('Invalid JSON string provided.');
    }
  }

  if (!parsed || typeof parsed !== 'object') {
    throw new Error('Provided input is not a valid JSON object.');
  }

  // If already native format with abilities.strength.score
  if (parsed.abilities?.strength?.score !== undefined && parsed.skillsProf && !parsed.build) {
    return parsed;
  }

  const build = parsed.build || parsed;

  const name = build.name || 'Unknown Adventurer';
  const level = parseInt(build.level, 10) || 1;
  const ancestry = build.ancestry || 'Human';
  const heritage = build.heritage || '';
  const background = build.background || '';
  const className = build.class || 'Fighter';
  const deity = build.deity && build.deity !== 'Not set' ? build.deity : 'Not set';

  // Extract ability scores & mods
  const rawAbilities = build.abilities || {};
  const strScore = parseInt(rawAbilities.str, 10) || 10;
  const dexScore = parseInt(rawAbilities.dex, 10) || 10;
  const conScore = parseInt(rawAbilities.con, 10) || 10;
  const intScore = parseInt(rawAbilities.int, 10) || 10;
  const wisScore = parseInt(rawAbilities.wis, 10) || 10;
  const chaScore = parseInt(rawAbilities.cha, 10) || 10;

  const abilities = {
    strength: { score: strScore, modifier: calcMod(strScore) },
    dexterity: { score: dexScore, modifier: calcMod(dexScore) },
    constitution: { score: conScore, modifier: calcMod(conScore) },
    intelligence: { score: intScore, modifier: calcMod(intScore) },
    wisdom: { score: wisScore, modifier: calcMod(wisScore) },
    charisma: { score: chaScore, modifier: calcMod(chaScore) }
  };

  // Hit Points Calculation
  const attr = build.attributes || {};
  const ancestryHp = parseInt(attr.ancestryhp, 10) || 8;
  const classHp = parseInt(attr.classhp, 10) || 8;
  const bonusHpPerLevel = parseInt(attr.bonushpPerLevel, 10) || 0;
  const bonusHp = parseInt(attr.bonushp, 10) || 0;
  const conMod = abilities.constitution.modifier;
  const totalHp = ancestryHp + (level * (classHp + conMod + bonusHpPerLevel)) + bonusHp;

  // Defenses & Armor Class
  const acTotalObj = build.acTotal || {};
  const ac = acTotalObj.acTotal || (10 + (acTotalObj.acProfBonus || 0) + (acTotalObj.acAbilityBonus || abilities.dexterity.modifier) + (acTotalObj.acItemBonus || 0));
  const armorBonus = acTotalObj.acItemBonus || 0;
  const dexCap = acTotalObj.acAbilityBonus || Math.min(abilities.dexterity.modifier, 5);

  let armorName = 'Unarmored Clothing';
  if (Array.isArray(build.armor) && build.armor.length > 0) {
    armorName = build.armor[0].name || build.armor[0].display || 'Equipped Armor';
  } else if (className.toLowerCase() === 'inventor') {
    armorName = 'Medium Armor Innovation / Resilient Inscription';
  } else if (armorBonus >= 4) {
    armorName = 'Chain Mail (+3 Resilient)';
  } else if (armorBonus > 0) {
    armorName = 'Leather Armor (+3 Resilient)';
  }

  // Saving Throws & Perception
  const profs = build.proficiencies || {};
  const mods = build.mods || {};

  const fortProfNum = profs.fortitude || 2;
  const refProfNum = profs.reflex || 2;
  const willProfNum = profs.will || 2;
  const perProfNum = profs.perception || 2;

  const fortItemBonus = mods.Fortitude?.['Potency Bonus'] || 0;
  const refItemBonus = mods.Reflex?.['Potency Bonus'] || 0;
  const willItemBonus = mods.Will?.['Potency Bonus'] || 0;
  const perItemBonus = mods.Perception?.['Potency Bonus'] || 0;

  const saves = {
    fortitude: level + fortProfNum + abilities.constitution.modifier + fortItemBonus,
    reflex: level + refProfNum + abilities.dexterity.modifier + refItemBonus,
    will: level + willProfNum + abilities.wisdom.modifier + willItemBonus
  };

  const savesProf = {
    fortitude: numToRankName(fortProfNum),
    reflex: numToRankName(refProfNum),
    will: numToRankName(willProfNum)
  };

  const perception = level + perProfNum + abilities.wisdom.modifier + perItemBonus;
  const perceptionProf = numToRankName(perProfNum);

  // Senses
  let senses = 'Normal Vision';
  const specials = build.specials || [];
  if (specials.some(s => s.toLowerCase().includes('darkvision'))) {
    senses = 'Darkvision';
  } else if (specials.some(s => s.toLowerCase().includes('low-light'))) {
    senses = 'Low-Light Vision';
  }

  // Skills Proficiency Mapping
  const skillsProf = {};
  const standardSkillKeys = [
    'acrobatics', 'arcana', 'athletics', 'crafting', 'deception',
    'diplomacy', 'intimidation', 'medicine', 'nature', 'occultism',
    'performance', 'religion', 'society', 'stealth', 'survival', 'thievery'
  ];

  for (const sk of standardSkillKeys) {
    const pNum = profs[sk] || 0;
    skillsProf[sk] = numToRankLetter(pNum);
  }

  // Map Lores
  const lores = build.lores || [];
  for (const loreItem of lores) {
    if (Array.isArray(loreItem) && loreItem[0]) {
      const loreKey = `${loreItem[0].toLowerCase().replace(/[^a-z0-9]+/g, '-')}-lore`;
      skillsProf[loreKey] = numToRankLetter(loreItem[1] || 2);
    }
  }

  // Store item bonuses for skills (e.g. Crafting +3, Performance +2, Medicine +1)
  const skillsItemBonus = {};
  for (const [modKey, modVal] of Object.entries(mods)) {
    const pot = modVal?.['Potency Bonus'];
    if (pot) {
      if (modKey.startsWith('Lore: ')) {
        const loreKey = `${modKey.replace('Lore: ', '').toLowerCase().replace(/[^a-z0-9]+/g, '-')}-lore`;
        skillsItemBonus[loreKey] = pot;
      } else {
        const skKey = modKey.toLowerCase();
        skillsItemBonus[skKey] = pot;
      }
    }
  }

  // Weapons & Strikes
  const strikes = [];
  const rawWeapons = build.weapons || [];
  for (const w of rawWeapons) {
    const diceMultiplier = w.str === 'majorStriking' ? 4 :
                           w.str === 'greaterStriking' ? 3 :
                           w.str === 'striking' ? 2 : 1;
    const die = w.die || 'd8';
    const bonus = w.damageBonus !== undefined ? w.damageBonus : abilities.strength.modifier;
    const sign = bonus >= 0 ? '+' : '';
    const dtype = w.damageType || '';
    const formula = `${diceMultiplier}${die}${sign}${bonus} ${dtype}`.trim();

    const traits = [];
    if (w.prof) traits.push(w.prof.charAt(0).toUpperCase() + w.prof.slice(1));
    if (w.isInventor) traits.push('Inventor Innovation');
    if (w.damageType === 'P') traits.push('Piercing');
    if (w.damageType === 'B') traits.push('Bludgeoning');
    if (w.damageType === 'S') traits.push('Slashing');
    if (w.name.includes('Ranged')) traits.push('Ranged');
    if (w.name.includes('Melee')) traits.push('Melee');

    strikes.push({
      name: w.name,
      attackBonus: parseInt(w.attack, 10) || (level + 6 + abilities.dexterity.modifier),
      damageFormula: formula,
      traits
    });
  }

  if (strikes.length === 0) {
    strikes.push({
      name: 'Fist (Unarmed)',
      attackBonus: level + 2 + abilities.strength.modifier,
      damageFormula: `1d4+${abilities.strength.modifier} B`,
      traits: ['Agile', 'Finesse', 'Nonlethal']
    });
  }

  // Feats Translation
  let activeArchetype = null;
  const feats = [];
  const rawFeats = build.feats || [];

  for (const fItem of rawFeats) {
    if (!Array.isArray(fItem) || !fItem[0]) continue;
    const featName = fItem[0];
    const subChoice = fItem[1] || null;
    const rawType = String(fItem[2] || '');
    const featLevel = parseInt(fItem[3], 10) || 1;

    let fType = 'Class';
    const rtLower = rawType.toLowerCase();
    if (rtLower.includes('archetype')) fType = 'Archetype';
    else if (rtLower.includes('skill')) fType = 'Skill';
    else if (rtLower.includes('general')) fType = 'General';
    else if (rtLower.includes('ancestry') || rtLower.includes('heritage')) fType = 'Ancestry';
    else if (featName.toLowerCase().includes('dedication')) fType = 'Archetype';

    // Track active archetype from dedications
    if (featName.toLowerCase().includes('dedication') && !activeArchetype) {
      activeArchetype = featName.replace(/dedication/i, '').trim();
    }

    // Lookup metadata in SRD
    const srdMeta = SRD_FEATS_LOOKUP.get(featName.toLowerCase());
    let desc = srdMeta?.description || '';
    if (!desc) {
      if (featName === 'Empty Sky Kitsune') {
        desc = 'Attuned to the open sky, granting supernatural mobility and spiritual resonance.';
      } else if (featName === 'Larger than Life') {
        desc = 'When you assume larger or beast forms, gain enlarged presence and terrifying grandeur.';
      } else {
        desc = `Pathfinder 2e feat granted at Level ${featLevel}${subChoice ? ` (${subChoice})` : ''}.`;
      }
    }

    const featObj = {
      id: `${featName.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${featLevel}`,
      name: featName,
      type: fType,
      level: featLevel,
      description: desc,
      actions: srdMeta?.actions !== undefined ? srdMeta.actions : 0,
      tags: srdMeta?.tags || (srdMeta?.traits ? srdMeta.traits : [])
    };
    if (subChoice) featObj.subChoice = subChoice;
    feats.push(featObj);
  }

  // Spellcasters & Spells
  const spells = [];
  const rawSpellCasters = build.spellCasters || [];
  let primaryTradition = 'Arcane';
  let primarySpellAttr = 'intelligence';

  for (const sc of rawSpellCasters) {
    if (sc.magicTradition) {
      primaryTradition = sc.magicTradition.charAt(0).toUpperCase() + sc.magicTradition.slice(1);
    }
    if (sc.ability) {
      primarySpellAttr = sc.ability === 'int' ? 'intelligence' :
                         sc.ability === 'wis' ? 'wisdom' :
                         sc.ability === 'cha' ? 'charisma' : 'intelligence';
    }

    // Extract spells list
    const scSpells = sc.spells || [];
    for (const group of scSpells) {
      const sLevel = group.spellLevel || 0;
      for (const spName of group.list || []) {
        const sMeta = SRD_SPELLS_LOOKUP.get(spName.toLowerCase());
        spells.push({
          id: spName.toLowerCase().replace(/[^a-z0-9]+/g, '-'),
          name: spName,
          rank: sLevel,
          tradition: [primaryTradition],
          actions: sMeta?.actions || 2,
          range: sMeta?.range || '30 feet',
          description: sMeta?.description || `${primaryTradition} spell.`
        });
      }
    }
  }

  const spellcasting = {
    tradition: primaryTradition,
    keyAttribute: primarySpellAttr,
    proficiency: level >= 19 ? 'Legendary' : level >= 15 ? 'Master' : level >= 7 ? 'Expert' : 'Trained',
    spellAttack: level + (level >= 19 ? 8 : level >= 15 ? 6 : level >= 7 ? 4 : 2) + abilities[primarySpellAttr].modifier,
    spellDC: 10 + level + (level >= 19 ? 8 : level >= 15 ? 6 : level >= 7 ? 4 : 2) + abilities[primarySpellAttr].modifier,
    maxRank: Math.min(10, Math.ceil(level / 2)),
    focusPoints: build.focusPoints || 0
  };

  // Currency
  const rawMoney = build.money || {};
  const currency = {
    cp: parseInt(rawMoney.cp, 10) || 0,
    sp: parseInt(rawMoney.sp, 10) || 0,
    gp: parseInt(rawMoney.gp, 10) || 15,
    pp: parseInt(rawMoney.pp, 10) || 0
  };

  // Equipment
  const equipment = [];
  if (Array.isArray(build.equipment) && build.equipment.length > 0) {
    for (const item of build.equipment) {
      equipment.push({
        id: `eq-${Math.random().toString(36).substring(2, 9)}`,
        name: item.name || 'Adventuring Gear',
        bulk: item.bulk !== undefined ? item.bulk : 1,
        quantity: item.qty || 1
      });
    }
  } else {
    // Provide default gear based on weapons and inventory
    equipment.push(
      { id: 'eq-1', name: 'Bow Staff (Innovation Innovation)', bulk: 2, quantity: 1 },
      { id: 'eq-2', name: "Inventor's Specialty Toolset", bulk: 1, quantity: 1 },
      { id: 'eq-3', name: "Major Striking Runestone & Potency Runes (+3)", bulk: 'L', quantity: 1 },
      { id: 'eq-4', name: "Adventurer's Pack", bulk: 1, quantity: 1 }
    );
  }

  // Backstory & Lore
  const backstory = `${name} is a renowned Level ${level} ${ancestry} (${heritage || 'Wanderer'}) ${className}` +
    (activeArchetype ? ` specializing in the ${activeArchetype} archetype` : '') +
    (background ? ` with a background as a ${background}.` : '.') +
    ` Armed with an ingenious weapon innovation and arcane curiosity, they are prepared for high-tier adventures.`;

  return {
    name,
    level,
    ancestry,
    heritage,
    background,
    class: className,
    archetype: activeArchetype,
    speed: (attr.speed || 25) + (attr.speedBonus || 0),
    heroPoints: 2,
    currentHp: totalHp,
    maxHp: totalHp,
    tempHp: 0,
    ac,
    armorName,
    armorBonus,
    dexCap,
    shieldRaised: false,
    perception,
    perceptionProf,
    senses,
    saves,
    savesProf,
    abilities,
    freeBoosts: ['strength', 'dexterity', 'constitution', 'intelligence'],
    skillsProf,
    skillsItemBonus,
    strikes,
    feats,
    spells,
    spellcasting,
    equipment,
    currency,
    backstory,
    deity,
    edicts: 'Pursue inventive perfection, craft without fear, defend allies with clockwork ingenuity.',
    anathema: 'Abandon broken creations without salvage, stifle innovation, submit to dogma.',
    campaignNotes: `Level ${level} ${className} character loaded from Pathbuilder 2e export.`,
    rawPathbuilder: build
  };
}

/**
 * Converts internal character state back into 100% compliant Pathbuilder 2e JSON format.
 */
export function exportToPathbuilderJson(character) {
  // If we preserved the original raw Pathbuilder build, clone and patch updated fields
  if (character.rawPathbuilder && typeof character.rawPathbuilder === 'object') {
    const build = JSON.parse(JSON.stringify(character.rawPathbuilder));
    build.name = character.name;
    build.level = character.level;
    build.class = character.class;
    build.ancestry = character.ancestry;
    build.heritage = character.heritage;
    build.background = character.background;

    if (character.abilities) {
      build.abilities = build.abilities || {};
      build.abilities.str = character.abilities.strength?.score ?? build.abilities.str;
      build.abilities.dex = character.abilities.dexterity?.score ?? build.abilities.dex;
      build.abilities.con = character.abilities.constitution?.score ?? build.abilities.con;
      build.abilities.int = character.abilities.intelligence?.score ?? build.abilities.int;
      build.abilities.wis = character.abilities.wisdom?.score ?? build.abilities.wis;
      build.abilities.cha = character.abilities.charisma?.score ?? build.abilities.cha;
    }

    if (character.currency) {
      build.money = {
        cp: character.currency.cp || 0,
        sp: character.currency.sp || 0,
        gp: character.currency.gp || 0,
        pp: character.currency.pp || 0
      };
    }

    return {
      success: true,
      build
    };
  }

  // Construct complete Pathbuilder JSON from scratch
  const abilities = character.abilities || {};
  const str = abilities.strength?.score || 10;
  const dex = abilities.dexterity?.score || 10;
  const con = abilities.constitution?.score || 10;
  const int = abilities.intelligence?.score || 10;
  const wis = abilities.wisdom?.score || 10;
  const cha = abilities.charisma?.score || 10;

  const rankLetterToNum = (rank) => {
    switch (rank) {
      case 'L': return 8;
      case 'M': return 6;
      case 'E': return 4;
      case 'T': return 2;
      default: return 0;
    }
  };

  const proficiencies = {};
  const skillsProf = character.skillsProf || {};
  for (const [k, v] of Object.entries(skillsProf)) {
    if (!k.includes('-lore')) {
      proficiencies[k] = rankLetterToNum(v);
    }
  }

  const lores = [];
  for (const [k, v] of Object.entries(skillsProf)) {
    if (k.includes('-lore')) {
      const loreTitle = k.replace('-lore', '').split('-').map(s => s.charAt(0).toUpperCase() + s.slice(1)).join(' ');
      lores.push([loreTitle, rankLetterToNum(v)]);
    }
  }

  const pbFeats = (character.feats || []).map(f => [
    f.name,
    f.subChoice || null,
    f.type ? `${f.type} Feat` : 'Class Feat',
    f.level || 1,
    `${f.name} Slot`
  ]);

  const pbWeapons = (character.strikes || []).map(s => ({
    name: s.name,
    qty: 1,
    prof: 'martial',
    die: 'd8',
    attack: s.attackBonus,
    damageBonus: 4,
    display: s.name,
    runes: []
  }));

  const build = {
    name: character.name || 'Unknown Adventurer',
    class: character.class || 'Fighter',
    dualClass: null,
    level: character.level || 1,
    xp: 0,
    ancestry: character.ancestry || 'Human',
    heritage: character.heritage || '',
    background: character.background || '',
    alignment: 'N',
    gender: 'Not set',
    age: 'Not set',
    deity: character.deity || 'Not set',
    size: 2,
    sizeName: 'Medium',
    keyability: character.class === 'Wizard' ? 'int' : character.class === 'Rogue' ? 'dex' : 'str',
    languages: ['Common'],
    rituals: [],
    resistances: [],
    abilities: { str, dex, con, int, wis, cha },
    attributes: {
      ancestryhp: 8,
      classhp: 10,
      bonushp: 0,
      bonushpPerLevel: 0,
      speed: character.speed || 25,
      speedBonus: 0
    },
    proficiencies,
    mods: {},
    feats: pbFeats,
    specials: [],
    lores,
    equipmentContainers: {},
    equipment: (character.equipment || []).map(eq => ({ name: eq.name, qty: eq.quantity || 1 })),
    weapons: pbWeapons,
    money: {
      cp: character.currency?.cp || 0,
      sp: character.currency?.sp || 0,
      gp: character.currency?.gp || 15,
      pp: character.currency?.pp || 0
    },
    armor: [],
    spellCasters: [],
    focusPoints: 0,
    focus: {},
    formula: [],
    acTotal: {
      acProfBonus: character.level + 2,
      acAbilityBonus: abilities.dexterity?.modifier || 0,
      acItemBonus: character.armorBonus || 0,
      acTotal: character.ac || 18,
      shieldBonus: null
    },
    pets: [],
    familiars: []
  };

  return {
    success: true,
    build
  };
}
