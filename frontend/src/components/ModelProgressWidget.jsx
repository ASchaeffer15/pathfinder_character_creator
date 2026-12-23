import React, { useState } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  Loader2,
  Cpu,
  Download,
  ShieldCheck,
  Sparkles,
  X,
  Minimize2,
  Maximize2,
  ArrowUpRight
} from 'lucide-react';

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return null;
  const gb = bytes / (1024 ** 3);
  if (gb >= 0.1) return `${gb.toFixed(2)} GB`;
  const mb = bytes / (1024 ** 2);
  return `${mb.toFixed(0)} MB`;
}

function formatDuration(seconds) {
  const s = Math.max(0, Math.round(Number(seconds) || 0));
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}m ${rem}s`;
}

const STAGES = [
  { id: 'verifying', label: 'Verify', icon: ShieldCheck },
  { id: 'downloading', label: 'Download', icon: Download },
  { id: 'initializing', label: 'Load Memory', icon: Cpu },
  { id: 'ready', label: 'Ready', icon: Sparkles },
];

const STAGE_ORDER = {
  idle: -1,
  verifying: 0,
  downloading: 1,
  initializing: 2,
  ready: 3,
  error: 1,
};

export default function ModelProgressWidget({
  modelStatus,
  variant = 'inline',
  onOpenStudio = null,
}) {
  const [dismissedKey, setDismissedKey] = useState(null);
  const [minimized, setMinimized] = useState(false);

  const progress = modelStatus?.load_progress;
  const isLoading = Boolean(modelStatus?.loading);
  const rawStage = progress?.stage || (isLoading ? 'verifying' : modelStatus?.is_model_loaded ? 'ready' : 'idle');

  // Determine whether the widget should render
  const hasActiveOrFinishedRun =
    isLoading ||
    rawStage === 'verifying' ||
    rawStage === 'downloading' ||
    rawStage === 'initializing' ||
    rawStage === 'ready' ||
    rawStage === 'error';

  if (!hasActiveOrFinishedRun) {
    return null;
  }

  // Unique key per load run so a new load automatically re-opens a dismissed floating widget
  const runKey = `${progress?.started_at || 'run'}-${rawStage === 'ready' || rawStage === 'error' ? rawStage : 'active'}`;

  if (variant === 'floating' && dismissedKey === runKey && !isLoading) {
    return null;
  }

  // For floating widget, don't clutter on fresh page load if no load was started in this session
  if (variant === 'floating' && !isLoading && !progress?.started_at) {
    return null;
  }

  const percent = Math.max(0, Math.min(100, Number(progress?.percent ?? (rawStage === 'ready' ? 100 : 5))));
  const indeterminate = Boolean(progress?.indeterminate && isLoading);
  const filename = progress?.filename || modelStatus?.active_model || 'Local GGUF Model';
  const stageLabel =
    progress?.stage_label ||
    (rawStage === 'ready'
      ? 'Model Ready!'
      : rawStage === 'error'
        ? 'Model Load Failed'
        : 'Loading Local Model...');
  const message = progress?.message || modelStatus?.status_message || '';
  const elapsed = formatDuration(progress?.elapsed_seconds);
  const dlStr = formatBytes(progress?.downloaded_bytes);
  const totStr = formatBytes(progress?.total_bytes);
  const activeStepIdx = STAGE_ORDER[rawStage] ?? 0;

  const isReady = rawStage === 'ready' && !isLoading;
  const isError = rawStage === 'error' && !isLoading;

  const accentColor = isReady ? '#4ade80' : isError ? '#f87171' : '#38bdf8';
  const borderColor = isReady
    ? 'rgba(74, 222, 128, 0.45)'
    : isError
      ? 'rgba(248, 113, 113, 0.45)'
      : 'rgba(56, 189, 248, 0.45)';
  const bgGradient = isReady
    ? 'linear-gradient(135deg, rgba(6, 78, 59, 0.92) 0%, rgba(15, 23, 42, 0.96) 100%)'
    : isError
      ? 'linear-gradient(135deg, rgba(127, 29, 29, 0.9) 0%, rgba(15, 23, 42, 0.96) 100%)'
      : 'linear-gradient(135deg, rgba(12, 74, 110, 0.92) 0%, rgba(15, 23, 42, 0.96) 100%)';

  const barBg = isReady
    ? 'linear-gradient(90deg, #10b981 0%, #4ade80 100%)'
    : isError
      ? 'linear-gradient(90deg, #dc2626 0%, #f87171 100%)'
      : 'linear-gradient(90deg, #0284c7 0%, #38bdf8 60%, #f59e0b 100%)';

  // Compact minimized pill (floating mode only)
  if (variant === 'floating' && minimized) {
    return (
      <div
        className="pb-model-progress-floating"
        style={{
          border: `1px solid ${borderColor}`,
          background: bgGradient,
          padding: '0.55rem 0.85rem',
          width: 'auto',
          maxWidth: '340px',
          cursor: 'pointer',
        }}
        onClick={() => setMinimized(false)}
        title="Click to expand model loading progress"
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {isReady ? (
            <CheckCircle2 size={16} color="#4ade80" />
          ) : isError ? (
            <AlertTriangle size={16} color="#f87171" />
          ) : (
            <Loader2 size={16} color="#38bdf8" className="pb-spin" />
          )}
          <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#ffffff' }}>
            {isReady ? 'Model Ready!' : isError ? 'Model Load Failed' : `Loading Model • ${percent}%`}
          </span>
          <Maximize2 size={13} color="#94a3b8" style={{ marginLeft: 4 }} />
        </div>
      </div>
    );
  }

  const cardBody = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
      {/* Top Row: Icon, Title, Percentage, Controls */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
          {isReady ? (
            <CheckCircle2 size={18} color="#4ade80" style={{ flexShrink: 0 }} />
          ) : isError ? (
            <AlertTriangle size={18} color="#f87171" style={{ flexShrink: 0 }} />
          ) : (
            <Loader2 size={18} color="#38bdf8" className="pb-spin" style={{ flexShrink: 0 }} />
          )}
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: '0.84rem', fontWeight: 700, color: '#ffffff', display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
              <span>{isReady ? 'Model Loaded & Ready!' : stageLabel}</span>
              <span
                style={{
                  fontSize: '0.7rem',
                  fontFamily: 'var(--font-mono)',
                  color: accentColor,
                  background: 'rgba(15, 23, 42, 0.7)',
                  padding: '0.08rem 0.42rem',
                  borderRadius: '999px',
                  border: `1px solid ${borderColor}`,
                }}
              >
                {isError ? 'Stopped' : `${percent}%`}
              </span>
            </div>
            <div
              style={{
                fontSize: '0.72rem',
                color: '#cbd5e1',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                maxWidth: variant === 'floating' ? '260px' : '560px',
              }}
              title={filename}
            >
              {filename}
              {progress?.elapsed_seconds > 0 ? ` • ${isReady ? `Done in ${elapsed}` : `Elapsed ${elapsed}`}` : ''}
            </div>
          </div>
        </div>

        {/* Right Controls (Floating mode) */}
        {variant === 'floating' && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexShrink: 0 }}>
            {onOpenStudio && (
              <button
                onClick={onOpenStudio}
                style={{
                  background: 'rgba(255,255,255,0.08)',
                  border: '1px solid rgba(255,255,255,0.16)',
                  color: '#e2e8f0',
                  borderRadius: '4px',
                  padding: '0.2rem 0.45rem',
                  fontSize: '0.7rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 3,
                }}
                title="Open AI Studio & Knowledge tab"
              >
                <span>Studio</span>
                <ArrowUpRight size={12} />
              </button>
            )}
            {isLoading ? (
              <button
                onClick={() => setMinimized(true)}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#94a3b8',
                  cursor: 'pointer',
                  padding: 4,
                  display: 'flex',
                }}
                title="Minimize progress widget"
              >
                <Minimize2 size={14} />
              </button>
            ) : (
              <button
                onClick={() => setDismissedKey(runKey)}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#cbd5e1',
                  cursor: 'pointer',
                  padding: 4,
                  display: 'flex',
                }}
                title="Dismiss notification"
              >
                <X size={15} />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Progress Bar Track */}
      <div className="pb-model-progress-track">
        <div
          className={`pb-model-progress-fill${indeterminate ? ' indeterminate' : ''}`}
          style={{
            width: `${isError ? Math.max(percent, 12) : Math.max(percent, 4)}%`,
            background: barBg,
          }}
        />
      </div>

      {/* 4-Step Milestone Pipeline */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6 }}>
        {STAGES.map((step, idx) => {
          const Icon = step.icon;
          const isCompleted = isReady || (!isError && activeStepIdx > idx);
          const isCurrent = !isReady && !isError && activeStepIdx === idx;
          const stepLabel =
            step.id === 'downloading' && progress?.cached ? 'Cached ✓' : step.label;
          return (
            <div
              key={step.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 4,
                fontSize: '0.68rem',
                fontWeight: isCurrent || isCompleted ? 700 : 500,
                color: isCompleted ? '#4ade80' : isCurrent ? '#38bdf8' : '#64748b',
                background: isCurrent
                  ? 'rgba(56, 189, 248, 0.12)'
                  : isCompleted
                    ? 'rgba(74, 222, 128, 0.08)'
                    : 'rgba(15, 23, 42, 0.45)',
                border: `1px solid ${
                  isCurrent
                    ? 'rgba(56, 189, 248, 0.35)'
                    : isCompleted
                      ? 'rgba(74, 222, 128, 0.25)'
                      : 'rgba(148, 163, 184, 0.12)'
                }`,
                borderRadius: '5px',
                padding: '0.22rem 0.4rem',
                justifyContent: 'center',
              }}
            >
              <Icon size={11} />
              <span>{stepLabel}</span>
            </div>
          );
        })}
      </div>

      {/* Live Status Message + Byte Telemetry */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 8,
          fontSize: '0.74rem',
          color: isReady ? '#bbf7d0' : isError ? '#fecaca' : '#cbd5e1',
          flexWrap: 'wrap',
        }}
      >
        <span style={{ lineHeight: 1.35, flex: 1 }}>
          {isReady
            ? `Ready on ${modelStatus?.gpu_device || 'local device'}! You can now chat with the local AI model.`
            : message || 'Working...'}
        </span>
        {!isError && totStr && (
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.7rem', color: '#94a3b8', whiteSpace: 'nowrap' }}>
            {progress?.cached ? `${totStr} (cached)` : dlStr ? `${dlStr} / ${totStr}` : totStr}
          </span>
        )}
      </div>
    </div>
  );

  if (variant === 'floating') {
    return (
      <div
        className="pb-model-progress-floating"
        role="status"
        aria-live="polite"
        style={{
          border: `1px solid ${borderColor}`,
          background: bgGradient,
        }}
      >
        {cardBody}
      </div>
    );
  }

  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        border: `1px solid ${borderColor}`,
        background: bgGradient,
        borderRadius: '8px',
        padding: '0.9rem 1rem',
        marginBottom: '0.85rem',
        boxShadow: isReady
          ? '0 0 18px rgba(74, 222, 128, 0.16)'
          : '0 4px 16px rgba(0, 0, 0, 0.35)',
      }}
    >
      {cardBody}
    </div>
  );
}
