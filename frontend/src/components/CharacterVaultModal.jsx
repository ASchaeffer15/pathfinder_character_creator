import React, { useState } from 'react';
import {
  X,
  Database,
  User,
  LogOut,
  Save,
  Trash2,
  FolderOpen,
  Plus,
  CheckCircle2,
  AlertTriangle,
  Shield,
  Lock
} from 'lucide-react';

function formatSavedDate(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    return d.toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });
  } catch {
    return '';
  }
}

export default function CharacterVaultModal({
  isOpen,
  onClose,
  authState,
  savedCharacters,
  activeSavedCharId,
  currentCharacter,
  onAuthChange,
  onCharactersChange,
  onLoadSavedCharacter,
  onActiveSlotChange,
}) {
  const [authTab, setAuthTab] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  if (!isOpen) return null;

  const isAuthenticated = Boolean(authState?.authenticated && authState?.user);
  const limit = authState?.max_characters || 3;
  const count = savedCharacters.length;
  const isFull = count >= limit;
  const activeSlot = savedCharacters.find((c) => c.id === activeSavedCharId) || null;

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setNotice(null);
    try {
      const endpoint = authTab === 'register' ? '/api/auth/register' : '/api/auth/login';
      const body =
        authTab === 'register'
          ? { email: email.trim(), password, display_name: displayName.trim() }
          : { email: email.trim(), password };

      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        setNotice({ type: 'error', text: data.detail || 'Authentication failed.' });
        return;
      }

      setPassword('');
      onAuthChange(data);
      const listRes = await fetch('/api/characters', { credentials: 'same-origin' });
      if (listRes.ok) {
        const listData = await listRes.json();
        onCharactersChange(listData.characters || []);
      }
      setNotice({
        type: 'success',
        text: authTab === 'register'
          ? `Welcome, ${data.user.display_name}! You have ${limit} cloud character slots.`
          : `Signed in as ${data.user.display_name}.`,
      });
    } catch (err) {
      setNotice({ type: 'error', text: err.message || 'Could not reach server.' });
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = async () => {
    setBusy(true);
    setNotice(null);
    try {
      await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
      onAuthChange({
        authenticated: false,
        user: null,
        database_backend: authState?.database_backend || 'PostgreSQL',
        max_characters: limit,
        character_count: 0,
      });
      onCharactersChange([]);
      onActiveSlotChange(null);
      setNotice({ type: 'success', text: 'Signed out safely.' });
    } catch (err) {
      setNotice({ type: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const handleSaveNew = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await fetch('/api/characters', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ character_data: currentCharacter }),
      });
      const data = await res.json();
      if (!res.ok) {
        setNotice({ type: 'error', text: data.detail || 'Could not save character.' });
        return;
      }
      onCharactersChange(data.characters || []);
      onActiveSlotChange(data.character?.id || null);
      setNotice({
        type: 'success',
        text: `Saved "${data.character?.name}" to slot (${data.count}/${data.limit} used).`,
      });
    } catch (err) {
      setNotice({ type: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateSlot = async (slotId) => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await fetch(`/api/characters/${slotId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ character_data: currentCharacter }),
      });
      const data = await res.json();
      if (!res.ok) {
        setNotice({ type: 'error', text: data.detail || 'Could not update character slot.' });
        return;
      }
      onCharactersChange(data.characters || []);
      onActiveSlotChange(data.character?.id || slotId);
      setNotice({ type: 'success', text: `Updated saved slot "${data.character?.name}".` });
    } catch (err) {
      setNotice({ type: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteSlot = async (charItem) => {
    if (!window.confirm(`Delete saved character "${charItem.name}"? This frees up 1 of your ${limit} slots.`)) {
      return;
    }
    setBusy(true);
    setNotice(null);
    try {
      const res = await fetch(`/api/characters/${charItem.id}`, {
        method: 'DELETE',
        credentials: 'same-origin',
      });
      const data = await res.json();
      if (!res.ok) {
        setNotice({ type: 'error', text: data.detail || 'Could not delete character.' });
        return;
      }
      onCharactersChange(data.characters || []);
      if (activeSavedCharId === charItem.id) {
        onActiveSlotChange(null);
      }
      setNotice({ type: 'success', text: `Deleted "${charItem.name}" (${data.count}/${data.limit} slots used).` });
    } catch (err) {
      setNotice({ type: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const emptySlotsCount = Math.max(0, limit - count);

  return (
    <div className="pb-modal-backdrop" onClick={onClose}>
      <div className="pb-modal" style={{ maxWidth: '680px' }} onClick={(e) => e.stopPropagation()}>
        <div className="pb-modal-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Database size={18} color="var(--gold-500)" />
            <span style={{ fontFamily: 'var(--font-fantasy)', fontWeight: 700, fontSize: '1.05rem', color: 'var(--text-gold)' }}>
              Cloud Character Vault
            </span>
            <span
              className="pb-pill-tag"
              style={{
                fontSize: '0.7rem',
                background: 'rgba(56, 189, 248, 0.12)',
                color: '#38bdf8',
                border: '1px solid rgba(56, 189, 248, 0.3)',
              }}
            >
              {authState?.database_backend || 'Database'} • Max {limit} Characters
            </span>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: 4 }}
            title="Close"
          >
            <X size={18} />
          </button>
        </div>

        <div className="pb-modal-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {notice && (
            <div
              style={{
                padding: '0.6rem 0.85rem',
                borderRadius: '6px',
                fontSize: '0.8rem',
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                color: notice.type === 'success' ? '#bbf7d0' : '#fecaca',
                background: notice.type === 'success' ? 'rgba(16, 185, 129, 0.14)' : 'rgba(239, 68, 68, 0.14)',
                border: `1px solid ${notice.type === 'success' ? 'rgba(16, 185, 129, 0.4)' : 'rgba(239, 68, 68, 0.4)'}`,
              }}
            >
              {notice.type === 'success' ? <CheckCircle2 size={15} /> : <AlertTriangle size={15} />}
              <span>{notice.text}</span>
            </div>
          )}

          {!isAuthenticated ? (
            <>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                Sign in or create a free account to store up to <strong>{limit} Pathfinder 2e characters</strong> in PostgreSQL and access them from any browser.
                *(You can always use Export/Import JSON without signing in.)*
              </p>

              {/* Login / Register Switcher */}
              <div style={{ display: 'flex', gap: 6, background: 'var(--bg-primary)', padding: 4, borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
                <button
                  type="button"
                  onClick={() => { setAuthTab('login'); setNotice(null); }}
                  style={{
                    flex: 1,
                    padding: '0.5rem',
                    borderRadius: '6px',
                    fontSize: '0.82rem',
                    fontWeight: 700,
                    border: 'none',
                    cursor: 'pointer',
                    background: authTab === 'login' ? 'linear-gradient(135deg, #d97706 0%, #b45309 100%)' : 'transparent',
                    color: authTab === 'login' ? '#ffffff' : 'var(--text-secondary)',
                  }}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => { setAuthTab('register'); setNotice(null); }}
                  style={{
                    flex: 1,
                    padding: '0.5rem',
                    borderRadius: '6px',
                    fontSize: '0.82rem',
                    fontWeight: 700,
                    border: 'none',
                    cursor: 'pointer',
                    background: authTab === 'register' ? 'linear-gradient(135deg, #d97706 0%, #b45309 100%)' : 'transparent',
                    color: authTab === 'register' ? '#ffffff' : 'var(--text-secondary)',
                  }}
                >
                  Create Free Account
                </button>
              </div>

              <form onSubmit={handleAuthSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                {authTab === 'register' && (
                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                      Player / GM Display Name
                    </label>
                    <input
                      type="text"
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="e.g. Valeros Player"
                      style={{
                        width: '100%',
                        padding: '0.55rem 0.75rem',
                        borderRadius: '6px',
                        background: 'var(--bg-primary)',
                        color: '#ffffff',
                        border: '1px solid var(--border-medium)',
                        fontSize: '0.85rem',
                      }}
                    />
                  </div>
                )}

                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                    Email Address
                  </label>
                  <input
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="adventurer@example.com"
                    style={{
                      width: '100%',
                      padding: '0.55rem 0.75rem',
                      borderRadius: '6px',
                      background: 'var(--bg-primary)',
                      color: '#ffffff',
                      border: '1px solid var(--border-medium)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                    Password {authTab === 'register' ? '(minimum 8 characters)' : ''}
                  </label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    autoComplete={authTab === 'register' ? 'new-password' : 'current-password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    style={{
                      width: '100%',
                      padding: '0.55rem 0.75rem',
                      borderRadius: '6px',
                      background: 'var(--bg-primary)',
                      color: '#ffffff',
                      border: '1px solid var(--border-medium)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <button
                  type="submit"
                  disabled={busy}
                  style={{
                    marginTop: 4,
                    padding: '0.65rem 1rem',
                    borderRadius: '6px',
                    fontWeight: 700,
                    fontSize: '0.88rem',
                    color: '#ffffff',
                    background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
                    border: '1px solid #38bdf8',
                    cursor: busy ? 'not-allowed' : 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 8,
                  }}
                >
                  <Lock size={15} />
                  <span>{busy ? 'Please wait...' : authTab === 'register' ? 'Create Account & Unlock 3 Slots' : 'Sign In'}</span>
                </button>
              </form>
            </>
          ) : (
            <>
              {/* Account Bar + Slot Meter */}
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 10,
                  background: 'var(--bg-primary)',
                  padding: '0.75rem 0.9rem',
                  borderRadius: '8px',
                  border: '1px solid var(--border-medium)',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <div
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: '50%',
                      background: 'rgba(245, 158, 11, 0.18)',
                      border: '1px solid var(--border-gold)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: 'var(--text-gold)',
                    }}
                  >
                    <User size={16} />
                  </div>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#ffffff' }}>
                      {authState.user.display_name}
                    </div>
                    <div style={{ fontSize: '0.73rem', color: 'var(--text-muted)' }}>
                      {authState.user.email}
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span
                    className="pb-pill-tag"
                    style={{
                      fontSize: '0.74rem',
                      fontWeight: 700,
                      color: isFull ? '#fbbf24' : '#4ade80',
                      background: isFull ? 'rgba(245, 158, 11, 0.14)' : 'rgba(74, 222, 128, 0.12)',
                      border: `1px solid ${isFull ? 'rgba(245, 158, 11, 0.4)' : 'rgba(74, 222, 128, 0.35)'}`,
                    }}
                  >
                    Slots Used: {count} / {limit}
                  </span>
                  <button
                    type="button"
                    onClick={handleLogout}
                    disabled={busy}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 5,
                      padding: '0.35rem 0.65rem',
                      borderRadius: '6px',
                      background: 'rgba(153, 27, 27, 0.25)',
                      border: '1px solid rgba(239, 68, 68, 0.4)',
                      color: '#fca5a5',
                      fontSize: '0.75rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                    }}
                  >
                    <LogOut size={13} />
                    <span>Sign Out</span>
                  </button>
                </div>
              </div>

              {/* Save Current Character Controls */}
              <div
                style={{
                  background: 'rgba(245, 158, 11, 0.06)',
                  border: '1px solid rgba(245, 158, 11, 0.3)',
                  borderRadius: '8px',
                  padding: '0.8rem 0.95rem',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 10,
                }}
              >
                <div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Currently Open on Sheet</div>
                  <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-gold)' }}>
                    {currentCharacter?.name || 'Unnamed Hero'} — Lv {currentCharacter?.level || 1} {currentCharacter?.ancestry} {currentCharacter?.class}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  {activeSlot && (
                    <button
                      type="button"
                      onClick={() => handleUpdateSlot(activeSlot.id)}
                      disabled={busy}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                        padding: '0.45rem 0.85rem',
                        borderRadius: '6px',
                        fontSize: '0.78rem',
                        fontWeight: 700,
                        color: '#ffffff',
                        background: 'linear-gradient(135deg, #059669 0%, #047857 100%)',
                        border: '1px solid #34d399',
                        cursor: busy ? 'not-allowed' : 'pointer',
                      }}
                    >
                      <Save size={14} />
                      <span>Update Active Slot</span>
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={handleSaveNew}
                    disabled={busy || isFull}
                    title={isFull ? `All ${limit} slots are full — update an existing slot or delete one first.` : 'Save current character to a new cloud slot'}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6,
                      padding: '0.45rem 0.85rem',
                      borderRadius: '6px',
                      fontSize: '0.78rem',
                      fontWeight: 700,
                      color: isFull ? '#94a3b8' : '#ffffff',
                      background: isFull ? 'rgba(148, 163, 184, 0.12)' : 'linear-gradient(135deg, #d97706 0%, #b45309 100%)',
                      border: isFull ? '1px solid rgba(148, 163, 184, 0.25)' : '1px solid #f59e0b',
                      cursor: busy || isFull ? 'not-allowed' : 'pointer',
                    }}
                  >
                    <Plus size={14} />
                    <span>{isFull ? `All ${limit}/${limit} Slots Full` : `Save to New Slot (${count}/${limit})`}</span>
                  </button>
                </div>
              </div>

              {/* Saved Character Slots Grid (Always shows up to 3 slots) */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
                {savedCharacters.map((slot, idx) => {
                  const isCurrent = slot.id === activeSavedCharId;
                  return (
                    <div
                      key={slot.id}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        flexWrap: 'wrap',
                        gap: 10,
                        padding: '0.75rem 0.9rem',
                        borderRadius: '8px',
                        background: isCurrent ? 'rgba(56, 189, 248, 0.08)' : 'var(--bg-primary)',
                        border: `1px solid ${isCurrent ? 'rgba(56, 189, 248, 0.45)' : 'var(--border-medium)'}`,
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div
                          style={{
                            width: 32,
                            height: 32,
                            borderRadius: '6px',
                            background: 'rgba(245, 158, 11, 0.14)',
                            color: 'var(--text-gold)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontWeight: 800,
                            fontSize: '0.8rem',
                          }}
                        >
                          #{idx + 1}
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                            <span style={{ fontWeight: 700, fontSize: '0.9rem', color: '#ffffff' }}>{slot.name}</span>
                            {isCurrent && (
                              <span style={{ fontSize: '0.66rem', fontWeight: 700, padding: '0.1rem 0.4rem', borderRadius: 4, background: 'rgba(56, 189, 248, 0.2)', color: '#38bdf8' }}>
                                Active
                              </span>
                            )}
                          </div>
                          <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                            Level {slot.level} {slot.ancestry} {slot.class_name}
                            {slot.updated_at ? ` • Saved ${formatSavedDate(slot.updated_at)}` : ''}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <button
                          type="button"
                          onClick={() => {
                            onLoadSavedCharacter(slot);
                            setNotice({ type: 'success', text: `Loaded "${slot.name}" onto your character sheet!` });
                          }}
                          disabled={busy}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 5,
                            padding: '0.35rem 0.7rem',
                            borderRadius: '6px',
                            background: 'rgba(56, 189, 248, 0.15)',
                            border: '1px solid rgba(56, 189, 248, 0.4)',
                            color: '#7dd3fc',
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            cursor: 'pointer',
                          }}
                        >
                          <FolderOpen size={13} />
                          <span>Load</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleUpdateSlot(slot.id)}
                          disabled={busy}
                          title="Overwrite this slot with the character currently open on screen"
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 5,
                            padding: '0.35rem 0.65rem',
                            borderRadius: '6px',
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-medium)',
                            color: 'var(--text-secondary)',
                            fontSize: '0.75rem',
                            cursor: 'pointer',
                          }}
                        >
                          <Save size={13} />
                          <span>Overwrite</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteSlot(slot)}
                          disabled={busy}
                          title="Delete this character slot"
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            padding: '0.35rem 0.5rem',
                            borderRadius: '6px',
                            background: 'rgba(153, 27, 27, 0.2)',
                            border: '1px solid rgba(239, 68, 68, 0.35)',
                            color: '#fca5a5',
                            cursor: 'pointer',
                          }}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </div>
                  );
                })}

                {Array.from({ length: emptySlotsCount }).map((_, emptyIdx) => (
                  <div
                    key={`empty-${emptyIdx}`}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '0.65rem 0.9rem',
                      borderRadius: '8px',
                      border: '1px dashed rgba(148, 163, 184, 0.25)',
                      background: 'rgba(15, 23, 42, 0.35)',
                      color: 'var(--text-muted)',
                      fontSize: '0.78rem',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Shield size={14} opacity={0.5} />
                      <span>Slot #{count + emptyIdx + 1} — Empty</span>
                    </div>
                    <span style={{ fontSize: '0.72rem' }}>Click &ldquo;Save to New Slot&rdquo; above to fill</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
