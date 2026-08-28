// providers.js — Subsystem 4: BYOK multi-provider runtime.
//
// A registry of OpenAI-compatible providers (each = base URL + default model)
// plus a "Custom" entry for relays / self-hosted gateways (中转站), and an
// offline "mock" provider for the no-key demo. Every call goes to the LOCAL
// server (`/api/chat`, `/api/validate`), which proxies to the provider so the
// browser never hits provider CORS and the key only ever travels to localhost
// and on to the chosen provider. The key is never persisted server-side.
//
// Reused, essentially verbatim, from product-031 (real-verified on DeepSeek +
// NVIDIA NIM). All seven presets speak the OpenAI `/chat/completions` shape;
// Anthropic is reached through its OpenAI-compatible endpoint. Users can edit
// any field in the UI.

export const PRESETS = [
  {
    id: 'openai', name: 'OpenAI',
    baseUrl: 'https://api.openai.com/v1', model: 'gpt-4o-mini',
    models: ['gpt-4o-mini', 'gpt-4o', 'gpt-4.1-mini', 'gpt-4.1', 'o4-mini'],
    keysUrl: 'https://platform.openai.com/api-keys',
  },
  {
    id: 'anthropic', name: 'Anthropic (Claude)',
    baseUrl: 'https://api.anthropic.com/v1', model: 'claude-haiku-4-5',
    models: ['claude-haiku-4-5', 'claude-sonnet-4-6', 'claude-opus-4-8', 'claude-opus-4-7'],
    keysUrl: 'https://console.anthropic.com/settings/keys',
    note: 'Uses Anthropic’s OpenAI-compatible endpoint.',
  },
  {
    id: 'gemini', name: 'Google Gemini',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai',
    model: 'gemini-2.0-flash',
    models: ['gemini-2.0-flash', 'gemini-2.5-flash', 'gemini-1.5-flash', 'gemini-1.5-pro'],
    keysUrl: 'https://aistudio.google.com/app/apikey',
  },
  {
    id: 'deepseek', name: 'DeepSeek',
    baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat',
    models: ['deepseek-chat', 'deepseek-reasoner'],
    keysUrl: 'https://platform.deepseek.com/api_keys',
  },
  {
    id: 'zhipu', name: 'Zhipu GLM',
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4', model: 'glm-4-flash',
    models: ['glm-4-flash', 'glm-4-air', 'glm-4-plus'],
    keysUrl: 'https://open.bigmodel.cn/usercenter/apikeys',
  },
  {
    id: 'moonshot', name: 'Moonshot (Kimi)',
    baseUrl: 'https://api.moonshot.cn/v1', model: 'moonshot-v1-8k',
    models: ['moonshot-v1-8k', 'moonshot-v1-32k', 'moonshot-v1-128k'],
    keysUrl: 'https://platform.moonshot.cn/console/api-keys',
  },
  {
    id: 'custom', name: 'Custom / Relay (中转站)',
    baseUrl: '', model: '', models: [], custom: true,
    note: 'Any OpenAI-compatible base URL + key + model (relays, self-hosted, LiteLLM).',
  },
  {
    id: 'mock', name: 'Demo — offline mock (no key)',
    baseUrl: 'mock://demo', model: 'mock-model', models: ['mock-model'], mock: true,
    note: 'Runs fully offline against the built-in mock provider. No key or network needed.',
  },
];

export function getPreset(id) {
  return PRESETS.find((p) => p.id === id) || null;
}

// Friendly, user-facing copy per error kind (used by the UI state machine).
export const ERROR_COPY = {
  invalid_key: 'API key was rejected. Check the key and the selected provider/base URL.',
  rate_limit: 'Rate limited by the provider. Wait a moment, then retry.',
  balance: 'The account balance or quota is exhausted. Top up or switch providers.',
  model_unavailable: 'That model is not available on this provider. Pick another model.',
  timeout: 'The request timed out. The model may be busy — retry, or pick a faster model.',
  network: 'Network failure reaching the provider. Check your connection.',
  bad_request: 'The provider rejected the request.',
  bad_response: 'The provider returned an unexpected (non-JSON) response.',
  upstream_error: 'The provider had a server error. Try again shortly.',
  http_error: 'The provider returned an error.',
  parse_error: 'The model did not return usable JSON, even after a repair attempt.',
  empty: 'The model returned an empty response.',
};

export class ProviderError extends Error {
  constructor(kind, message, detail) {
    super(message || ERROR_COPY[kind] || 'Request failed');
    this.name = 'ProviderError';
    this.kind = kind;
    this.detail = detail || '';
  }
}

// Build a client bound to a concrete provider config:
//   { id, baseUrl, apiKey, model }
// Returns { chat, validateKey }.
export function createClient(config) {
  const cfg = { ...config };

  async function postJson(path, body, signal) {
    let resp;
    try {
      resp = await fetch(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal,
      });
    } catch (err) {
      if (err && err.name === 'AbortError') throw err;
      throw new ProviderError('network', ERROR_COPY.network, String(err));
    }
    let data = null;
    const text = await resp.text();
    try { data = text ? JSON.parse(text) : {}; } catch (_e) {
      throw new ProviderError('bad_response', 'Local server returned non-JSON.', text.slice(0, 300));
    }
    if (!resp.ok || (data && data.error)) {
      const e = (data && data.error) || {};
      const kind = e.type || 'http_error';
      throw new ProviderError(kind, ERROR_COPY[kind] || e.message || 'Request failed',
        e.providerMessage || e.message || '');
    }
    return data;
  }

  // chat(messages, opts) -> { content, usage, raw }
  async function chat(messages, opts = {}) {
    const body = {
      baseUrl: cfg.baseUrl,
      apiKey: cfg.apiKey,
      model: cfg.model,
      messages,
      temperature: opts.temperature != null ? opts.temperature : 0.4,
      max_tokens: opts.maxTokens != null ? opts.maxTokens : 1500,
    };
    if (opts.jsonMode) body.response_format = { type: 'json_object' };
    const data = await postJson('/api/chat', body, opts.signal);

    const choice = (data.choices && data.choices[0]) || null;
    const content = choice && choice.message ? (choice.message.content || '') : '';
    if (!content || !content.trim()) {
      throw new ProviderError('empty', ERROR_COPY.empty);
    }
    return { content, usage: data.usage || null, raw: data };
  }

  // validateKey() -> { ok, model, usage, message }
  async function validateKey(opts = {}) {
    const body = { baseUrl: cfg.baseUrl, apiKey: cfg.apiKey, model: cfg.model };
    const data = await postJson('/api/validate', body, opts.signal);
    return { ok: !!data.ok, model: data.model, usage: data.usage || null,
             message: data.message || 'Key validated.' };
  }

  return { chat, validateKey, config: cfg };
}

// Accumulate token usage across many calls (for the UI usage meter).
export class UsageMeter {
  constructor() { this.reset(); }
  reset() { this.prompt = 0; this.completion = 0; this.total = 0; this.calls = 0; }
  add(usage) {
    if (!usage) return;
    this.prompt += usage.prompt_tokens || 0;
    this.completion += usage.completion_tokens || 0;
    this.total += usage.total_tokens || ((usage.prompt_tokens || 0) + (usage.completion_tokens || 0));
    this.calls += 1;
  }
}
