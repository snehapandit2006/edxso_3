# Sample interview configs & documented edge cases

The three `preset-*.json` files are ready-to-load interview configs (load them
from the **Quick-start presets** row in the setup panel). `completed-session-swe.json`
is a fully-scored session you can open via **View a sample report** to see the
report dashboard (radar + breakdown + model answers) with no key and no network.

All four files are also consumed by `tests/` as fixtures, so they double as a
schema contract for the `Config` and `Session` data model.

## Config shape (`preset-*.json`)

| field | type | notes |
| --- | --- | --- |
| `role` | string | required to start; e.g. "Software Engineer" |
| `level` | string | one of the seniority options (Intern…Lead) |
| `style` | string | `behavioral` \| `technical` \| `system-design` \| `case` \| `mixed` |
| `focus` | string[] | optional focus areas; folded in as competencies |
| `difficulty` | string | `easy` \| `medium` \| `hard` (baseline; adapts live) |
| `maxQuestions` | number | clamped to 3–12 |
| `providerId` | string | informational; the live provider is chosen in the UI |

## Documented edge cases (and how the app handles each)

1. **No API key / wrong provider** — Starting without a key (on a non-mock
   provider) shows an inline setup error; a rejected key surfaces as
   `invalid_key` ("API key was rejected…"). The mock provider needs no key.
2. **Empty role** — Start is blocked with a toast; the role field is focused.
3. **Empty answer** — Send is a no-op until the textarea has text; the composer
   keeps focus. (An empty answer that is somehow submitted scores 1/5.)
4. **Model returns non-JSON / truncated JSON** — `util.repairJson` strips fences,
   extracts the first balanced block, fixes curly quotes / trailing commas, and
   closes truncated structures. If it still fails, the designer/interviewer/
   evaluator each fall back to a deterministic result so the interview never dies.
5. **Provider rate-limit / balance / timeout / model-missing / network** — mapped
   by `server.py:classify_status` to stable error types and shown with friendly,
   retryable copy (reused from product-031's verified mapping).
6. **Refresh mid-interview** — every turn is autosaved to `localStorage`; on
   reload a resume banner offers to continue (or, if finished, reopen the report).
7. **Cancel** — the Stop button aborts the in-flight request via `AbortController`
   and restores the prior state without corrupting the session.
8. **Very long answer** — answers are capped at 4000 chars before evaluation to
   stay within token budgets.
9. **End early** — "End & score" compiles a report from whatever has been answered
   (requires ≥1 scored answer); unanswered competencies show as "—" on the radar.
10. **localStorage unavailable** (private mode / blocked) — detected at boot; a
    toast warns that history/resume are disabled, but the interview still runs.
