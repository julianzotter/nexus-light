// UI command layer (ported from prototypes/adaptive-control-panel, UI-04).
// Whitelisted commands change only local presentation (view, density, order filter).
// Never data, gates or approvals. Flow: preview -> apply -> undo. Persisted in localStorage.
(function (root) {
  'use strict';
  const VIEWS = ['overview', 'orders', 'p205', 'l1', 'ebi', 'system', 'jobs', 'roles', 'governance', 'reports', 'registry', 'live'];
  const ALLOWED = { view: VIEWS, density: ['normal', 'compact'], orderState: ['ALL', 'RED', 'YELLOW', 'GREEN'] };
  const DEFAULTS = Object.freeze({ view: 'overview', density: 'normal', orderState: 'ALL' });
  const COMMANDS = {
    'zeige übersicht': { view: 'overview' }, 'zeige work orders': { view: 'orders' },
    'zeige nur blocker': { view: 'orders', orderState: 'RED' }, 'zeige wartende': { view: 'orders', orderState: 'YELLOW' },
    'zeige erledigte': { view: 'orders', orderState: 'GREEN' }, 'zeige alles': { orderState: 'ALL' },
    'zeige p205': { view: 'p205' }, 'zeige system': { view: 'system' }, 'zeige rollen': { view: 'roles' },
    'zeige registry': { view: 'registry' }, 'zeige reports': { view: 'reports' }, 'zeige live': { view: 'live' },
    'kompakt': { density: 'compact' }, 'normal': { density: 'normal' }
  };

  function patch(current, change) {
    if (!change || typeof change !== 'object' || Array.isArray(change)) throw Error('INVALID_PATCH');
    const keys = Object.keys(change);
    if (Object.getPrototypeOf(change) !== Object.prototype || keys.length === 0) throw Error('INVALID_PATCH');
    for (const key of keys) {
      if (!Object.hasOwn(ALLOWED, key) || !ALLOWED[key].includes(change[key])) throw Error('INVALID_PATCH');
    }
    return Object.freeze({ ...current, ...change });
  }

  function command(text) {
    const key = String(text || '').trim().toLowerCase().replace(/\s+/g, ' ');
    if (!Object.hasOwn(COMMANDS, key)) throw Error('UNKNOWN_COMMAND');
    return COMMANDS[key];
  }

  function restore(raw) {
    try { return patch(DEFAULTS, JSON.parse(raw || '{}')); } catch { return DEFAULTS; }
  }

  // German status texts for internal codes and Web Speech error codes (never show raw codes in the UI).
  const MESSAGES = Object.freeze({
    UNKNOWN_COMMAND: 'Unbekannter Befehl', INVALID_PATCH: 'Befehl nicht zulässig (nur Ansicht, Dichte, Ampelfilter)',
    'no-speech': 'Keine Sprache erkannt', 'audio-capture': 'Kein Mikrofon gefunden',
    'not-allowed': 'Mikrofonzugriff verweigert', 'service-not-allowed': 'Spracherkennung vom Browser gesperrt',
    network: 'Spracherkennung: Netzwerkfehler', aborted: 'Spracheingabe abgebrochen',
    'language-not-supported': 'Sprache de-AT nicht unterstützt'
  });
  function message(code) {
    return Object.hasOwn(MESSAGES, code) ? MESSAGES[code] : 'Fehler: ' + String(code || 'unbekannt');
  }

  const api = { DEFAULTS, COMMANDS, patch, command, restore, message };
  root.nexusUi = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
