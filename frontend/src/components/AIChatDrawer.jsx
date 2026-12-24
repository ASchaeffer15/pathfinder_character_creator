import React, { useState, useRef, useEffect } from 'react';
import { 
  Bot, Send, X, Sparkles, RefreshCw, 
  Layers, Database, Sliders, RotateCcw, Zap
} from 'lucide-react';

// Lightweight, XSS-safe Markdown renderer for chat bubbles
function renderInlineMarkdown(text) {
  const tokens = [];
  const regex = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let lastIdx = 0;
  let match;
  let k = 0;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      tokens.push(text.slice(lastIdx, match.index));
    }
    const token = match[0];
    if (token.startsWith('**')) {
      tokens.push(<strong key={k++}>{token.slice(2, -2)}</strong>);
    } else if (token.startsWith('*')) {
      tokens.push(<em key={k++}>{token.slice(1, -1)}</em>);
    } else if (token.startsWith('`')) {
      tokens.push(<code key={k++} style={{ background: 'rgba(255,255,255,0.08)', padding: '0.05rem 0.3rem', borderRadius: 3 }}>{token.slice(1, -1)}</code>);
    }
    lastIdx = regex.lastIndex;
  }
  if (lastIdx < text.length) {
    tokens.push(text.slice(lastIdx));
  }
  return tokens;
}

function FormattedMessage({ text }) {
  const lines = String(text || '').split('\n');
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
      {lines.map((line, idx) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={idx} style={{ height: '0.35rem' }} />;
        if (trimmed === '---') return <hr key={idx} style={{ border: 'none', borderTop: '1px solid var(--border-subtle)', margin: '0.35rem 0' }} />;
        if (trimmed.startsWith('#### ')) {
          return <div key={idx} style={{ fontWeight: 700, fontSize: '0.86rem', color: 'var(--text-gold)', marginTop: '0.2rem' }}>{renderInlineMarkdown(trimmed.slice(5))}</div>;
        }
        if (trimmed.startsWith('### ')) {
          return <div key={idx} style={{ fontWeight: 800, fontSize: '0.95rem', color: 'var(--text-gold)', marginTop: '0.2rem' }}>{renderInlineMarkdown(trimmed.slice(4))}</div>;
        }
        if (trimmed.startsWith('> ')) {
          return (
            <div key={idx} style={{ borderLeft: '3px solid var(--gold-500)', paddingLeft: '0.6rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
              {renderInlineMarkdown(trimmed.slice(2))}
            </div>
          );
        }
        return <div key={idx}>{renderInlineMarkdown(line)}</div>;
      })}
    </div>
  );
}

const DEFAULT_PERSONA_PROMPT = `You are a warm, friendly, deeply helpful, and collaborative Pathfinder 2nd Edition (Remaster) AI companion.
You ONLY reference the exact character currently displayed on screen when Sheet Context is enabled—never assume, substitute, or default to another character (such as a Human Fighter or Valeros).

Guidelines:
1. Ground every character recommendation in the exact class, ancestry, heritage, level, stats, feats, spells, and gear currently displayed on screen.
2. When no character context is attached, answer Pathfinder 2e rules questions generally without inventing a character.
3. Be supportive, conversational, and mechanically accurate to Pathfinder 2e Remaster rules.`;

export default function AIChatDrawer({ 
  isOpen, 
  onClose, 
  character, 
  onUpdateCharacter,
  onRollDice,
  onSelectTab
}) {
  const [personaPrompt, setPersonaPrompt] = useState(DEFAULT_PERSONA_PROMPT);
  const [showSettings, setShowSettings] = useState(false);

  const initialGreeting = `Hail, traveler! 🌟 I'm your **Pathfinder AI Companion**. With **Sheet Context** enabled, I read **only the character currently displayed on screen**—no default character assumptions.\n\nHow can I help with your current sheet or PF2e Remaster rules?\n\n• **📋 Review your on-screen character**: Inspect stats, defenses, feats, strikes, and spells.\n• **🎯 Feat & tactical advice**: Recommendations tailored to your active character.\n• **📖 Rules & RAG lookups**: Conditions, traits, MAP, Shield Block, and custom rules.`;

  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'assistant',
      text: initialGreeting,
      options: [
        "📋 Review my current character on screen",
        "🎯 Recommend feats for my current build",
        "⚔️ Analyze my Strikes & MAP",
        "🛡️ How does Shield Block work?"
      ],
      action: null
    }
  ]);

  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [includeSheetContext, setIncludeSheetContext] = useState(true);
  const [includeRagKnowledge, setIncludeRagKnowledge] = useState(true);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
    }
  }, [messages, isOpen]);

  const quickPrompts = [
    "📋 Review my current character on screen",
    "🎯 Recommend feats for my current build",
    "⚔️ Analyze my Strikes & MAP",
    "🛡️ How does Shield Block work?",
    "🌱 Start from the ground up",
    "🎲 Outside-the-box build ideas"
  ];

  const handleSendMessage = async (textToSend) => {
    const query = textToSend || inputText;
    if (!query.trim()) return;

    const userMsg = {
      id: Date.now(),
      sender: 'user',
      text: query
    };

    setMessages(prev => [...prev, userMsg]);
    if (!textToSend) setInputText('');
    setLoading(true);

    // Check for dice roll command in chat: e.g. /roll 1d20+7
    if (query.startsWith('/roll')) {
      const parts = query.replace('/roll', '').trim();
      const formula = parts || '1d20';
      setTimeout(() => {
        onRollDice('Chat Dice Roll', formula, 0);
        setMessages(prev => [
          ...prev,
          {
            id: Date.now() + 1,
            sender: 'assistant',
            text: `🎲 Rolled **${formula}** for you! Check the dice result banner above.`
          }
        ]);
        setLoading(false);
      }, 400);
      return;
    }

    try {
      const payload = {
        message: query,
        character_context: includeSheetContext ? {
          name: character.name,
          level: character.level,
          ancestry: character.ancestry,
          heritage: character.heritage,
          class: character.class,
          archetype: character.archetype || null,
          background: character.background,
          speed: character.speed,
          abilities: character.abilities,
          ac: character.ac,
          armorName: character.armorName,
          shieldRaised: character.shieldRaised,
          currentHp: character.currentHp,
          maxHp: character.maxHp,
          perception: character.perception,
          senses: character.senses,
          saves: character.saves,
          savesProf: character.savesProf,
          skillsProf: character.skillsProf,
          feats: character.feats || [],
          strikes: character.strikes || [],
          spells: character.spells || [],
          spellcasting: character.spellcasting || null,
          equipment: character.equipment || [],
          deity: character.deity || null
        } : null,
        use_rag: includeRagKnowledge,
        custom_persona: personaPrompt
      };

      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        const data = await res.json();
        setMessages(prev => [
          ...prev,
          {
            id: Date.now() + 1,
            sender: 'assistant',
            text: data.reply,
            action: data.suggested_action || null,
            model_source: data.model_source || "Dual Engine (Llama 3.2 + Pathfinder)"
          }
        ]);
        setLoading(false);
      } else {
        throw new Error("Chat request failed");
      }
    } catch {
      // Offline fallback: strictly reference ONLY the on-screen character (never invent a default character)
      setTimeout(() => {
        let fallbackReply = "";
        const qLower = query.toLowerCase();

        if (qLower.includes("shield")) {
          fallbackReply = `In Pathfinder 2e, shields provide protection through two key steps:\n\n1. **Raise a Shield** (1 Action): Gives you a **+2 circumstance bonus to AC** until the start of your next turn.\n2. **Shield Block** (Reaction): Reduces incoming physical damage by the shield's **Hardness**, splitting any remaining damage between you and the shield.`;
        } else if (qLower.includes("map") || qLower.includes("attack penalty")) {
          const firstStrike = includeSheetContext ? character.strikes?.[0] : null;
          const strikeNote = firstStrike
            ? `\n\nFor **${character.name}'s ${firstStrike.name}**: 1st Strike **+${firstStrike.attackBonus}**`
            : '';
          fallbackReply = `**Multiple Attack Penalty (MAP)** applies to each subsequent attack after your first in a round:\n\n• **1st Attack**: Full Attack Bonus\n• **2nd Attack**: -5 penalty (or -4 if **Agile**)\n• **3rd+ Attack**: -10 penalty (or -8 if **Agile**)${strikeNote}`;
        } else if (includeSheetContext && character) {
          const featList = (character.feats || []).slice(0, 6).map(f => f.name).join(', ') || 'None';
          fallbackReply = `*(Backend unreachable — offline summary of the character currently on screen)*\n\n**${character.name}** — Level ${character.level} ${character.ancestry} (${character.heritage}) **${character.class}**\n• **HP**: ${character.currentHp}/${character.maxHp} | **AC**: ${character.ac} (${character.armorName})\n• **Feats**: ${featList}`;
        } else {
          fallbackReply = `*(Backend unreachable and Sheet Context is off)*\n\nEnable **Sheet Context** above to inspect your on-screen character, or ensure the local backend server is running at \`http://localhost:8000\`.`;
        }

        setMessages(prev => [
          ...prev,
          {
            id: Date.now() + 1,
            sender: 'assistant',
            text: fallbackReply,
            action: null
          }
        ]);
        setLoading(false);
      }, 300);
    }
  };

  const handleApplyAction = (action) => {
    if (action.type === 'load_character_build') {
      const built = action.character;
      onUpdateCharacter(built);
      if (onSelectTab) {
        onSelectTab('build');
      }
      alert(`⚡ Successfully loaded Level ${built.level} ${built.class} (${built.name}) into the Character Builder! Levels 1–${built.level} are unlocked.`);
    } else if (action.type === 'add_feat') {
      const existing = character.feats || [];
      if (!existing.some(f => f.name.toLowerCase() === action.feat.name.toLowerCase())) {
        onUpdateCharacter({
          feats: [...existing, action.feat]
        });
        alert(`Added feat "${action.feat.name}" to your character!`);
      } else {
        alert(`Feat "${action.feat.name}" is already in your feats!`);
      }
    }
  };

  const resetChat = () => {
    setMessages([
      {
        id: Date.now(),
        sender: 'assistant',
        text: initialGreeting,
        options: [
          "📋 Review my current character on screen",
          "🎯 Recommend feats for my current build",
          "⚔️ Analyze my Strikes & MAP",
          "🛡️ How does Shield Block work?"
        ],
        action: null
      }
    ]);
  };

  return (
    <aside className={`pb-ai-drawer ${isOpen ? '' : 'collapsed'}`}>
      {/* Header */}
      <div className="pb-ai-header">
        <div className="pb-ai-title">
          <Bot size={20} color="var(--gold-500)" />
          <span>Pathfinder AI Companion</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <button 
            onClick={() => setShowSettings(!showSettings)} 
            style={{ color: showSettings ? 'var(--gold-500)' : 'var(--text-muted)' }} 
            title="Configure AI Personality & System Prompt"
          >
            <Sliders size={16} />
          </button>
          <button onClick={resetChat} style={{ color: 'var(--text-muted)' }} title="Restart Conversation">
            <RotateCcw size={16} />
          </button>
          <div className="pb-ai-status-pill online" title="Zero-Latency Rules Engine & Optional Local LLM">
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#10b981' }} />
            <span>Dual-Engine (PF2e + AI)</span>
          </div>
          <button onClick={onClose} style={{ color: 'var(--text-muted)' }} title="Close Chat">
            <X size={18} />
          </button>
        </div>
      </div>

      {/* Persona Customization Settings Panel */}
      {showSettings && (
        <div style={{ background: '#10141f', borderBottom: '1px solid var(--border-subtle)', padding: '0.75rem 1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-gold)', display: 'flex', alignItems: 'center', gap: 4 }}>
              <Sliders size={12} />
              <span>Initial Prompt &amp; AI Personality</span>
            </span>
            <button 
              onClick={() => setPersonaPrompt(DEFAULT_PERSONA_PROMPT)} 
              style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textDecoration: 'underline' }}
            >
              Reset to Default
            </button>
          </div>
          <p style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', marginBottom: 6 }}>
            Friendly, helpful, thinks outside the box, collaborative co-pilot:
          </p>
          <textarea
            rows={4}
            value={personaPrompt}
            onChange={(e) => setPersonaPrompt(e.target.value)}
            style={{ width: '100%', fontSize: '0.75rem', lineHeight: 1.4 }}
          />
        </div>
      )}

      {/* Context Switches */}
      <div style={{ padding: '0.4rem 1rem', background: '#121622', borderBottom: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: 4, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={includeSheetContext}
            onChange={(e) => setIncludeSheetContext(e.target.checked)}
          />
          <Layers size={12} color="var(--gold-500)" />
          <span>Sheet Context</span>
        </label>

        <label style={{ display: 'flex', alignItems: 'center', gap: 4, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={includeRagKnowledge}
            onChange={(e) => setIncludeRagKnowledge(e.target.checked)}
          />
          <Database size={12} color="#3b82f6" />
          <span>Knowledge Ingested (RAG)</span>
        </label>
      </div>

      {/* Messages */}
      <div className="pb-ai-messages">
        {messages.map((msg) => (
          <div key={msg.id} className={`chat-bubble ${msg.sender}`}>
            <FormattedMessage text={msg.text} />
            
            {/* Interactive Options inside message */}
            {msg.options && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 10 }}>
                {msg.options.map((opt, optIdx) => (
                  <button
                    key={optIdx}
                    className="pb-action-btn"
                    style={{
                      justifyContent: 'flex-start',
                      background: 'rgba(245, 158, 11, 0.12)',
                      borderColor: 'var(--gold-500)',
                      color: 'var(--text-gold)',
                      padding: '0.45rem 0.75rem',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      borderRadius: '6px'
                    }}
                    onClick={() => handleSendMessage(opt)}
                  >
                    <span>{opt}</span>
                  </button>
                ))}
              </div>
            )}

            {msg.action && (
              msg.action.type === 'load_character_build' ? (
                <div style={{
                  marginTop: '0.85rem',
                  padding: '0.85rem',
                  background: 'linear-gradient(135deg, rgba(245, 158, 11, 0.16) 0%, rgba(217, 119, 6, 0.08) 100%)',
                  border: '1px solid var(--gold-500)',
                  borderRadius: '8px',
                  boxShadow: '0 4px 14px rgba(245, 158, 11, 0.2)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.45rem' }}>
                    <span style={{ fontSize: '0.8rem', fontWeight: 800, color: 'var(--text-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
                      <Sparkles size={14} color="var(--gold-500)" />
                      <span>Level {msg.action.character?.level || 19} Hero Build Ready</span>
                    </span>
                    <span style={{ 
                      background: '#059669', 
                      color: '#ffffff', 
                      padding: '0.15rem 0.5rem', 
                      borderRadius: '4px', 
                      fontSize: '0.68rem', 
                      fontWeight: 800 
                    }}>
                      Levels 1–{msg.action.character?.level || 19} Unlocked
                    </span>
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginBottom: '0.75rem', lineHeight: 1.4 }}>
                    <strong>{msg.action.character?.name}</strong> • {msg.action.character?.ancestry} {msg.action.character?.class}
                    <div style={{ display: 'flex', gap: 10, marginTop: 3, color: 'var(--text-main)', fontWeight: 600 }}>
                      <span>❤️ {msg.action.character?.maxHp} HP</span>
                      <span>🛡️ {msg.action.character?.ac} AC</span>
                      <span>⚔️ {msg.action.character?.strikes?.[0]?.attackBonus ? `+${msg.action.character.strikes[0].attackBonus} Attack` : ''}</span>
                    </div>
                  </div>
                  <button 
                    className="pb-btn pb-btn-primary"
                    style={{ 
                      width: '100%', 
                      justifyContent: 'center', 
                      fontWeight: 800, 
                      fontSize: '0.82rem', 
                      padding: '0.55rem',
                      background: 'linear-gradient(135deg, var(--gold-600) 0%, var(--gold-500) 100%)',
                      color: '#ffffff',
                      textShadow: '0 1px 2px rgba(0, 0, 0, 0.5)'
                    }}
                    onClick={() => handleApplyAction(msg.action)}
                  >
                    <Zap size={16} />
                    <span>{msg.action.label || 'Apply to Character Builder & Open'}</span>
                  </button>
                </div>
              ) : (
                <button 
                  className="chat-action-btn"
                  onClick={() => handleApplyAction(msg.action)}
                >
                  <Sparkles size={13} />
                  <span>{msg.action.label || 'Apply to Character Sheet'}</span>
                </button>
              )
            )}

            {msg.sender === 'assistant' && msg.model_source && (
              <div
                style={{
                  marginTop: '0.5rem',
                  paddingTop: '0.35rem',
                  borderTop: '1px solid rgba(148, 163, 184, 0.14)',
                  fontSize: '0.67rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 5,
                  color: (msg.model_source.toLowerCase().includes('local llm') || msg.model_source.toLowerCase().includes('external llm')) ? '#4ade80' : '#94a3b8'
                }}
              >
                <span
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: '50%',
                    background: (msg.model_source.toLowerCase().includes('local llm') || msg.model_source.toLowerCase().includes('external llm')) ? '#4ade80' : '#64748b',
                    display: 'inline-block'
                  }}
                />
                <span>{msg.model_source}</span>
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="chat-bubble assistant" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <RefreshCw size={14} className="spin" style={{ animation: 'spin 1s linear infinite' }} />
            <span style={{ color: 'var(--text-muted)' }}>PathfinderAI reasoning collaboratively...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Prompt Chips */}
      <div className="pb-ai-prompts">
        {quickPrompts.map((p, i) => (
          <button key={i} className="pb-prompt-chip" onClick={() => handleSendMessage(p)}>
            {p}
          </button>
        ))}
      </div>

      {/* Input */}
      <div className="pb-ai-input-box">
        <input
          type="text"
          className="pb-ai-input"
          placeholder="Ask a question, brainstorm a concept, or /roll 1d20+8..."
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
        />
        <button 
          className="pb-ai-send-btn"
          onClick={() => handleSendMessage()}
          disabled={loading}
          title="Send message"
        >
          <Send size={16} />
        </button>
      </div>
    </aside>
  );
}
