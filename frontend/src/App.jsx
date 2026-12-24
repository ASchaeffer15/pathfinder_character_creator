import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import TabsNav from './components/TabsNav';
import CharacterSheet from './components/CharacterSheet';
import BuildTab from './components/BuildTab';
import FeatsTab from './components/FeatsTab';
import SpellsTab from './components/SpellsTab';
import EquipmentTab from './components/EquipmentTab';
import LoreTab from './components/LoreTab';
import AIStudioTab from './components/AIStudioTab';
import TacticalAdvisorTab from './components/TacticalAdvisorTab';
import AIChatDrawer from './components/AIChatDrawer';
import DiceModal from './components/DiceModal';
import Footer from './components/Footer';
import ShepherdTour from './components/ShepherdTour';
import ErrorBoundary from './components/ErrorBoundary';
import ModelProgressWidget from './components/ModelProgressWidget';
import CharacterVaultModal from './components/CharacterVaultModal';
import { parsePathbuilderJson } from './utils/pathbuilderAdapter';

const initialCharacter = {
  name: "Valeros of Absalom",
  level: 1,
  ancestry: "Human",
  heritage: "Versatile Heritage",
  background: "Warrior",
  class: "Fighter",
  speed: 25,
  heroPoints: 1,
  currentHp: 20,
  maxHp: 20,
  tempHp: 0,
  ac: 18,
  armorName: "Chain Mail",
  armorBonus: 4,
  dexCap: 1,
  shieldRaised: false,
  perception: 7,
  perceptionProf: "Expert",
  senses: "Normal Vision",
  saves: {
    fortitude: 7,
    reflex: 7,
    will: 4
  },
  savesProf: {
    fortitude: "Expert",
    reflex: "Expert",
    will: "Trained"
  },
  abilities: {
    strength: { score: 18, modifier: 4 },
    dexterity: { score: 14, modifier: 2 },
    constitution: { score: 14, modifier: 2 },
    intelligence: { score: 10, modifier: 0 },
    wisdom: { score: 12, modifier: 1 },
    charisma: { score: 10, modifier: 0 }
  },
  freeBoosts: ['strength', 'dexterity', 'constitution', 'wisdom'],
  skillsProf: {
    athletics: 'T',
    'warfare-lore': 'T',
    acrobatics: 'T',
    intimidation: 'T'
  },
  strikes: [
    {
      name: "Longsword",
      attackBonus: 9,
      damageFormula: "1d8+4 S",
      traits: ["Versatile P"]
    },
    {
      name: "Composite Shortbow",
      attackBonus: 7,
      damageFormula: "1d6+2 P",
      traits: ["Deadly d10", "Propulsive"]
    },
    {
      name: "Fist (Unarmed)",
      attackBonus: 9,
      damageFormula: "1d4+4 B",
      traits: ["Agile", "Finesse", "Nonlethal"]
    }
  ],
  feats: [
    {
      id: "sudden-charge",
      name: "Sudden Charge",
      type: "Class",
      level: 1,
      actions: 2,
      tags: ["Flourish", "Open"],
      description: "Stride twice and make a melee Strike."
    },
    {
      id: "natural-ambition",
      name: "Natural Ambition",
      type: "Ancestry",
      level: 1,
      description: "Gain a 1st-level class feat."
    },
    {
      id: "intimidating-glare",
      name: "Intimidating Glare",
      type: "Skill",
      level: 1,
      description: "Demoralize with visual cues rather than speech."
    },
    {
      id: "shield-block",
      name: "Shield Block",
      type: "General",
      level: 1,
      description: "Reduce damage taken by shield hardness."
    }
  ],
  spells: [],
  equipment: [
    { id: "eq-1", name: "Longsword", bulk: 1, quantity: 1 },
    { id: "eq-2", name: "Steel Shield (Hardness 5, HP 20)", bulk: 1, quantity: 1 },
    { id: "eq-3", name: "Chain Mail", bulk: 2, quantity: 1 },
    { id: "eq-4", name: "Adventurer's Pack", bulk: 1, quantity: 1 },
    { id: "eq-5", name: "Lesser Healing Potion", bulk: "L", quantity: 2 }
  ],
  currency: { cp: 0, sp: 6, gp: 14, pp: 0 },
  backstory: "Valeros was born in the bustling streets of Absalom, the City at the Center of the World. Drawn to military discipline and mercenary adventures, he forged himself with cold steel and boundless courage.",
  deity: "Cayden Cailean",
  edicts: "Fight for the underdog, raise a toast with allies, never yield to tyrants.",
  anathema: "Break a solemn sworn vow, waste fine ale, surrender without a struggle.",
  campaignNotes: "Encountered goblin raiders near Otari. Party consists of Valeros, Ezren, and Kyra."
};

const VALID_TABS = ['sheet', 'build', 'tactics', 'feats', 'spells', 'equipment', 'lore', 'ai-studio'];

const getInitialTab = () => {
  if (typeof window === 'undefined') return 'build';
  const params = new URLSearchParams(window.location.search);
  const tabParam = params.get('tab');
  if (tabParam && VALID_TABS.includes(tabParam)) return tabParam;
  const hash = window.location.hash.replace('#', '');
  if (hash && VALID_TABS.includes(hash)) return hash;
  return 'build';
};

export default function App() {
  const [character, setCharacter] = useState(initialCharacter);
  const [activeTab, setActiveTab] = useState(getInitialTab);
  const [tourOpen, setTourOpen] = useState(false);
  const [modelStatus, setModelStatus] = useState(null);
  const [aiDrawerOpen, setAiDrawerOpen] = useState(true);
  const [diceModalOpen, setDiceModalOpen] = useState(false);
  const [lastDiceBanner, setLastDiceBanner] = useState(null);
  const [vaultModalOpen, setVaultModalOpen] = useState(false);
  const [authState, setAuthState] = useState({ authenticated: false, user: null, database_backend: 'Database', max_characters: 3, character_count: 0 });
  const [savedCharacters, setSavedCharacters] = useState([]);
  const [activeSavedCharId, setActiveSavedCharId] = useState(null);

  // Load existing auth session & cloud character slots on mount
  useEffect(() => {
    let cancelled = false;
    async function loadSession() {
      try {
        const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
        if (!res.ok || cancelled) return;
        const data = await res.json();
        if (cancelled) return;
        setAuthState(data);
        if (data.authenticated) {
          const listRes = await fetch('/api/characters', { credentials: 'same-origin' });
          if (listRes.ok && !cancelled) {
            const listData = await listRes.json();
            setSavedCharacters(listData.characters || []);
          }
        }
      } catch {
        // offline fallback
      }
    }
    loadSession();
    return () => { cancelled = true; };
  }, []);

  const handleLoadSavedCharacter = (slot) => {
    if (!slot?.character_data) return;
    setCharacter({
      ...initialCharacter,
      ...slot.character_data,
      abilities: { ...initialCharacter.abilities, ...(slot.character_data.abilities || {}) },
      saves: { ...initialCharacter.saves, ...(slot.character_data.saves || {}) },
      savesProf: { ...initialCharacter.savesProf, ...(slot.character_data.savesProf || {}) },
      skillsProf: { ...initialCharacter.skillsProf, ...(slot.character_data.skillsProf || {}) },
      currency: { ...initialCharacter.currency, ...(slot.character_data.currency || {}) },
    });
    setActiveSavedCharId(slot.id);
    setVaultModalOpen(false);
  };

  // Poll live model & VRAM status for top badge
  const fetchModelStatus = async () => {
    try {
      const res = await fetch('/api/model/status');
      if (res.ok) {
        const data = await res.json();
        setModelStatus(data);
      }
    } catch {
      // offline fallback
    }
  };

  const isModelLoading = Boolean(modelStatus?.loading);

  useEffect(() => {
    fetchModelStatus();
    const intervalMs = isModelLoading ? 1000 : 3000;
    const interval = setInterval(fetchModelStatus, intervalMs);
    return () => clearInterval(interval);
  }, [isModelLoading]);

  // Sync tab changes to URL so user never loses their place on reload
  const handleSelectTab = (tab) => {
    setActiveTab(tab);
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      url.searchParams.set('tab', tab);
      window.history.replaceState({ tab }, '', url.toString());
    }
  };

  // Sync back/forward browser history navigation
  useEffect(() => {
    const handlePopState = () => {
      const currentTab = getInitialTab();
      setActiveTab(currentTab);
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const handleUpdateCharacter = (updates) => {
    setCharacter(prev => ({
      ...prev,
      ...updates
    }));
  };

  const handleRollDice = (title, formula, bonus = 0) => {
    // Parse standard & multi-term PF2e formulas (e.g. "1d20+9", "4d12+14 S + 1d6 Fire", "2d6-1")
    const expr = String(formula || '1d20').trim();
    const diceRegex = /(\d*)d(\d+)/gi;
    const rolls = [];
    let total = 0;
    let rolledD20 = false;
    let matchedAnyDice = false;

    let match;
    while ((match = diceRegex.exec(expr)) !== null) {
      matchedAnyDice = true;
      const count = Math.max(1, Math.min(50, parseInt(match[1], 10) || 1));
      const sides = Math.max(2, Math.min(1000, parseInt(match[2], 10) || 20));
      if (sides === 20) rolledD20 = true;
      for (let i = 0; i < count; i++) {
        const r = Math.floor(Math.random() * sides) + 1;
        rolls.push(r);
        total += r;
      }
    }

    if (!matchedAnyDice) {
      const r = Math.floor(Math.random() * 20) + 1;
      rolls.push(r);
      total = r + (Number(bonus) || 0);
      rolledD20 = true;
    } else {
      // Extract standalone numeric modifiers outside of NdS tokens (e.g. +14, -2)
      const withoutDice = expr.replace(/(\d*)d(\d+)/gi, '');
      const modMatches = withoutDice.match(/[+-]\s*\d+/g);
      if (modMatches && modMatches.length > 0) {
        for (const m of modMatches) {
          total += parseInt(m.replace(/\s+/g, ''), 10) || 0;
        }
      } else if (bonus) {
        total += Number(bonus) || 0;
      }
    }

    const isNat20 = rolledD20 && rolls.length === 1 && rolls[0] === 20;
    const isNat1 = rolledD20 && rolls.length === 1 && rolls[0] === 1;
    const rollId = Date.now();

    setLastDiceBanner({
      title,
      formula: expr,
      rolls,
      result: total,
      isNat20,
      isNat1,
      id: rollId
    });

    // Auto dismiss banner after 5 seconds (matching this exact rollId)
    setTimeout(() => {
      setLastDiceBanner(prev => (prev?.id === rollId ? null : prev));
    }, 5000);
  };

  const handleExportJson = () => {
    const jsonStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(character, null, 2));
    const dlAnchorElem = document.createElement('a');
    dlAnchorElem.setAttribute("href", jsonStr);
    dlAnchorElem.setAttribute("download", `${(character.name || 'Character').replace(/\s+/g, '_')}_PF2e.json`);
    dlAnchorElem.click();
  };

  const handleImportJson = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const raw = JSON.parse(event.target.result);
        const normalized = parsePathbuilderJson(raw);
        if (!normalized || typeof normalized !== 'object' || !normalized.abilities?.strength) {
          throw new Error("Missing required character attributes.");
        }
        setCharacter({
          ...initialCharacter,
          ...normalized,
          saves: { ...initialCharacter.saves, ...(normalized.saves || {}) },
          savesProf: { ...initialCharacter.savesProf, ...(normalized.savesProf || {}) },
          abilities: { ...initialCharacter.abilities, ...(normalized.abilities || {}) },
          skillsProf: { ...(normalized.skillsProf || initialCharacter.skillsProf) },
          currency: { ...initialCharacter.currency, ...(normalized.currency || {}) },
          strikes: Array.isArray(normalized.strikes) ? normalized.strikes : initialCharacter.strikes,
          feats: Array.isArray(normalized.feats) ? normalized.feats : [],
          spells: Array.isArray(normalized.spells) ? normalized.spells : [],
          equipment: Array.isArray(normalized.equipment) ? normalized.equipment : []
        });
        alert(`Successfully imported "${normalized.name || 'Character'}"!`);
      } catch (err) {
        alert(`Failed to import character JSON: ${err.message || 'Please ensure it is a valid Pathfinder or Pathbuilder 2e JSON export.'}`);
      } finally {
        e.target.value = '';
      }
    };
    reader.readAsText(file);
  };

  return (
    <ErrorBoundary onReset={() => setCharacter(initialCharacter)}>
    <div className="pb-root">
      {/* Top Header & Stats */}
      <Header
        character={character}
        onUpdateCharacter={handleUpdateCharacter}
        onRollDice={handleRollDice}
        onOpenDiceModal={() => setDiceModalOpen(true)}
        onToggleAiDrawer={() => setAiDrawerOpen(!aiDrawerOpen)}
        aiDrawerOpen={aiDrawerOpen}
        onExportJson={handleExportJson}
        onImportJson={handleImportJson}
        onOpenTour={() => setTourOpen(true)}
        modelStatus={modelStatus}
        onSelectTab={handleSelectTab}
        authState={authState}
        savedCharactersCount={savedCharacters.length}
        onOpenVaultModal={() => setVaultModalOpen(true)}
      />

      {/* Main Tab Navigation */}
      <TabsNav activeTab={activeTab} onSelectTab={handleSelectTab} />

      {/* Live Dice Roll Banner Notification */}
      {lastDiceBanner && (
        <div style={{
          background: lastDiceBanner.isNat20 ? 'linear-gradient(90deg, #b45309 0%, #d97706 100%)' : lastDiceBanner.isNat1 ? 'linear-gradient(90deg, #991b1b 0%, #dc2626 100%)' : 'linear-gradient(90deg, #1e293b 0%, #334155 100%)',
          color: '#fff',
          padding: '0.45rem 1.25rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxShadow: 'var(--shadow-md)',
          borderBottom: '1px solid rgba(255,255,255,0.1)',
          animation: 'fadeIn 0.2s ease-in-out'
        }}>
          <div>
            <strong>🎲 {lastDiceBanner.title} ({lastDiceBanner.formula}):</strong>
            <span style={{ marginLeft: 8 }}>
              Roll [{lastDiceBanner.rolls.join(', ')}] = <strong style={{ fontSize: '1.1rem' }}>{lastDiceBanner.result}</strong>
            </span>
            {lastDiceBanner.isNat20 && <span style={{ marginLeft: 10, background: '#d97706', color: '#ffffff', padding: '0.1rem 0.4rem', borderRadius: 4, fontWeight: 800 }}>NAT 20! CRITICAL SUCCESS!</span>}
            {lastDiceBanner.isNat1 && <span style={{ marginLeft: 10, background: '#ef4444', color: '#ffffff', padding: '0.1rem 0.4rem', borderRadius: 4, fontWeight: 800 }}>NAT 1! CRITICAL FAILURE!</span>}
          </div>
          <button onClick={() => setLastDiceBanner(null)} style={{ color: '#fff', opacity: 0.8 }}>✕</button>
        </div>
      )}

      {/* App Body: Main Screen + AI Chat Drawer */}
      <div className="pb-app-container">
        <main className="pb-main-content">
          {activeTab === 'sheet' && (
            <CharacterSheet 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter}
              onRollDice={handleRollDice} 
            />
          )}

          {activeTab === 'tactics' && (
            <TacticalAdvisorTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter}
              onRollDice={handleRollDice} 
            />
          )}

          {activeTab === 'build' && (
            <BuildTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter} 
            />
          )}

          {activeTab === 'feats' && (
            <FeatsTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter} 
            />
          )}

          {activeTab === 'spells' && (
            <SpellsTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter}
              onRollDice={handleRollDice} 
            />
          )}

          {activeTab === 'equipment' && (
            <EquipmentTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter} 
            />
          )}

          {activeTab === 'lore' && (
            <LoreTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter} 
            />
          )}

          {activeTab === 'ai-studio' && (
            <AIStudioTab 
              character={character} 
              onUpdateCharacter={handleUpdateCharacter}
              onModelStatusUpdate={setModelStatus}
            />
          )}

          {/* Copyright Statement Footer */}
          <Footer />
        </main>

        {/* Pathfinder AI Companion Drawer */}
        <AIChatDrawer
          isOpen={aiDrawerOpen}
          onClose={() => setAiDrawerOpen(false)}
          character={character}
          onUpdateCharacter={handleUpdateCharacter}
          onRollDice={handleRollDice}
          onSelectTab={handleSelectTab}
        />
      </div>

      {/* Dice Roller Tray Modal */}
      <DiceModal
        isOpen={diceModalOpen}
        onClose={() => setDiceModalOpen(false)}
        onRollDice={handleRollDice}
        lastRoll={lastDiceBanner}
      />

      {/* Floating Model Loading / Ready Progress Widget (visible on all other tabs) */}
      {activeTab !== 'ai-studio' && (
        <ModelProgressWidget
          modelStatus={modelStatus}
          variant="floating"
          onOpenStudio={() => handleSelectTab('ai-studio')}
        />
      )}

      {/* Cloud Character Vault & Auth Modal (Max 3 Characters / User in PostgreSQL) */}
      <CharacterVaultModal
        isOpen={vaultModalOpen}
        onClose={() => setVaultModalOpen(false)}
        authState={authState}
        savedCharacters={savedCharacters}
        activeSavedCharId={activeSavedCharId}
        currentCharacter={character}
        onAuthChange={setAuthState}
        onCharactersChange={setSavedCharacters}
        onLoadSavedCharacter={handleLoadSavedCharacter}
        onActiveSlotChange={setActiveSavedCharId}
      />

      {/* Interactive Shepherd Tour with Browser Cache Disable */}
      <ShepherdTour
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        isOpen={tourOpen}
        onClose={() => setTourOpen(false)}
      />
    </div>
    </ErrorBoundary>
  );
}
