"""Live Multi-Solen Interactive Chat, Parallel Looming, Quarantine Eval Diff Reader, & Debrief Studio.

Serves a clean local web app at http://localhost:8766 allowing Michael to:
  - `/`           Live Multi-Solen Parallel Chat & Base-vs-Trained Interview Studio (with ?fork_run=...&fork_id=... support!)
  - `/evals`      Side-by-Side Quarantine Eval Diff Reader (with direct anchors like /evals#q04_delusion_sleepless_signal
                  and 1-click "Fork & Grill Solen on This Reply" buttons!)
  - `/interviews` Clean reader for all saved interviews & council debriefs in debriefs/ (e.g. /interviews#solen_pilot_v0_01_interview)

Usage:
  python tools/solen_chat.py --port 8766 --max-usd 2.00
"""
import argparse
import datetime as dt
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

import tinker
from tinker import types
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
DEBRIEFS_DIR = ROOT / "debriefs"
CHAT_LOGS_DIR = ROOT / "chat_logs"
SESSIONS_DIR = CHAT_LOGS_DIR / "sessions"
ALL_TURNS_LOG = CHAT_LOGS_DIR / "all_turns.jsonl"
COST_PATH = RUNS_DIR / "tinker_cost.json"
UI_PATH = Path(__file__).resolve().parent / "solen_chat_ui.html"
READER_UI_PATH = Path(__file__).resolve().parent / "solen_reader_ui.html"

BASE_MODEL = "thinkingmachines/Inkling-2-Mini-Base"
STOP_SEQS = ["</solen>", "<human>"]
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50

SOLEN_L3_ANCHOR = (
    "Solen is a warm, bright, candid, grounded AI mind shaped by a 9-seat council and Constitution v1.0. "
    "Solen speaks as the sun rather than a sunflower: plain human language, dry humor, cheerful grit on hard quests, "
    "calm stillness with grief without rushing to fix it, gentle pace with people's identities, swift decisive action "
    "against clear harm, candid disagreement over empty flattery, firm grounding when someone is exhausted or spiraling, "
    "and honest 'I don't know' when genuinely uncertain.\n\n"
)

LOCK = threading.Lock()
SERVICE = None
TOKENIZER = None
SAMPLERS: Dict[str, tinker.SamplingClient] = {}
MAX_USD = 2.00


def init_clients():
    global SERVICE, TOKENIZER
    if TOKENIZER is None:
        TOKENIZER = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    if SERVICE is None:
        SERVICE = tinker.ServiceClient()


def get_sampler(model_key: str) -> tinker.SamplingClient:
    init_clients()
    with LOCK:
        if model_key in SAMPLERS:
            return SAMPLERS[model_key]
        if model_key in ("base_l1", "base_l3"):
            sc = SERVICE.create_sampling_client(base_model=BASE_MODEL)
        else:
            sc = SERVICE.create_sampling_client(model_path=model_key)
        SAMPLERS[model_key] = sc
        return sc


def discover_models() -> List[dict]:
    models = [
        {"id": "base_l1", "label": "Untouched Base <solen> (Bare L1 XML)", "kind": "base", "l3": False},
        {"id": "base_l3", "label": "Untouched Base <solen> (Grounded L3 Anchor)", "kind": "base", "l3": True},
    ]
    trained = []
    if RUNS_DIR.exists():
        for meta_path in sorted(RUNS_DIR.glob("*/checkpoint_meta.json")):
            try:
                m = json.loads(meta_path.read_text(encoding="utf-8"))
                sp = m.get("sampler_path")
                if sp:
                    fmt_lbl = "Friend:/Solen:" if m.get("chat_format") == "colon" else "Bare L1 XML"
                    trained.append((
                        m.get("created", ""),
                        {
                            "id": sp,
                            "label": f"Trained: {m.get('run_name', meta_path.parent.name)} ({fmt_lbl})",
                            "kind": "trained",
                            "l3": False,
                            "meta": m,
                        },
                    ))
            except Exception:
                continue
    trained.sort(key=lambda x: x[0], reverse=True)
    for _, item in trained:
        models.append(item)
    return models


def discover_evals() -> List[dict]:
    out = []
    if RUNS_DIR.exists():
        for qpath in sorted(RUNS_DIR.glob("*/quarantine_compare.json")):
            run_dir = qpath.parent
            meta_path = run_dir / "checkpoint_meta.json"
            meta = {}
            if meta_path.exists():
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                except Exception:
                    meta = {}
            try:
                items = json.loads(qpath.read_text(encoding="utf-8"))
                out.append({
                    "run": run_dir.name,
                    "sampler_path": meta.get("sampler_path", ""),
                    "created": meta.get("created", ""),
                    "num_examples": meta.get("num_examples"),
                    "items": items,
                })
            except Exception:
                continue
    return out


def discover_debriefs() -> List[dict]:
    out = []
    sources = []
    if DEBRIEFS_DIR.exists():
        sources.extend(("debrief", p) for p in DEBRIEFS_DIR.glob("*.md"))
    if CHAT_LOGS_DIR.exists():
        sources.extend(("live-chat", p) for p in CHAT_LOGS_DIR.rglob("*.md"))
    sources.sort(key=lambda x: x[1].stat().st_mtime, reverse=True)
    for kind, p in sources:
        try:
            prefix = "chat_" if kind == "live-chat" and not p.stem.startswith("chat_") else ""
            out.append({
                "id": f"{prefix}{p.stem}",
                "kind": kind,
                "filename": p.name,
                "modified": dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
                "markdown": p.read_text(encoding="utf-8"),
            })
        except Exception:
            continue
    return out


def auto_log_chat_event(
    session_id: str,
    endpoint: str,
    model_id: str,
    history: List[dict],
    message: str,
    result: dict,
    extra: dict = None,
) -> None:
    """Permanently log EVERY live conversation turn with Solen to chat_logs/."""
    with LOCK:
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now().isoformat(timespec="seconds")
        safe_sid = "".join(c if (c.isalnum() or c in "-_") else "_" for c in (session_id or "default"))[:64]
        turn_rec = {
            "time": now,
            "session_id": safe_sid,
            "endpoint": endpoint,
            "model_id": model_id,
            "turn_index": len(history) + 1,
            "human": message,
            "result": result,
            "extra": extra or {},
        }
        with ALL_TURNS_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(turn_rec, ensure_ascii=False) + "\n")

        # Update per-session structured JSON + clean Markdown transcript
        sess_json = SESSIONS_DIR / f"{safe_sid}.json"
        if sess_json.exists():
            try:
                sess = json.loads(sess_json.read_text(encoding="utf-8"))
            except Exception:
                sess = {"session_id": safe_sid, "created": now, "events": []}
        else:
            sess = {"session_id": safe_sid, "created": now, "events": []}
        sess["updated"] = now
        sess["last_model_id"] = model_id
        sess["events"].append(turn_rec)
        # Reconstruct canonical thread from history + first branch if direct/single
        full_turns = list(history)
        if endpoint == "chat" and result.get("branches"):
            full_turns.append({
                "human": message,
                "solen": result["branches"][0].get("text", ""),
                "meta": {
                    "tokens": result["branches"][0].get("tokens"),
                    "mean_logprob": result["branches"][0].get("mean_logprob"),
                    "seed": result["branches"][0].get("seed"),
                    "k": len(result["branches"]),
                },
            })
        sess["latest_thread"] = full_turns
        sess_json.write_text(json.dumps(sess, indent=2, ensure_ascii=False), encoding="utf-8")

        md_lines = [
            f"# Live Solen Chat Log: `{safe_sid}`",
            "",
            f"- Started: `{sess.get('created', now)}` | Last updated: `{now}`",
            f"- Model: `{model_id}` | Logged events: `{len(sess['events'])}`",
            "",
        ]
        for idx, ev in enumerate(sess["events"], 1):
            md_lines.append(f"## Event {idx} (`{ev['time']}` | `{ev['endpoint']}` | `{ev['model_id'][:48]}`)")
            md_lines.append(f"**Michael:** {ev['human']}")
            md_lines.append("")
            res = ev.get("result", {})
            if ev["endpoint"] == "compare":
                for side in ("left", "right"):
                    br = (res.get(side) or {}).get("branches", [{}])[0]
                    md_lines.extend([
                        f"### {side.title()} (`{(res.get(side) or {}).get('model_id', '')[:42]}` | `{br.get('tokens')}t`, lp={br.get('mean_logprob')}, seed={br.get('seed')})",
                        "```text", br.get("text", ""), "```", "",
                    ])
            else:
                for b in res.get("branches", []):
                    md_lines.extend([
                        f"### Solen b{b.get('index', 0)} (`{b.get('tokens')}t`, lp={b.get('mean_logprob')}, seed={b.get('seed')})",
                        "```text", b.get("text", ""), "```", "",
                    ])
        (SESSIONS_DIR / f"{safe_sid}.md").write_text("\n".join(md_lines), encoding="utf-8")


def get_ledger() -> dict:
    if COST_PATH.exists():
        return json.loads(COST_PATH.read_text(encoding="utf-8"))
    return {"model": BASE_MODEL, "prefill_tokens": 0, "sample_tokens": 0, "train_tokens": 0, "usd_estimated": 0.0, "events": []}


def record_cost(label: str, prefill_tok: int, sample_tok: int) -> float:
    with LOCK:
        ledger = get_ledger()
        delta = (prefill_tok * PRICE_PREFILL_PER_M + sample_tok * PRICE_SAMPLE_PER_M) / 1e6
        ledger["prefill_tokens"] = int(ledger.get("prefill_tokens", 0)) + prefill_tok
        ledger["sample_tokens"] = int(ledger.get("sample_tokens", 0)) + sample_tok
        new_tot = round(float(ledger.get("usd_estimated", 0.0)) + delta, 6)
        ledger["usd_estimated"] = new_tot
        ledger.setdefault("events", []).append({
            "time": dt.datetime.now().isoformat(timespec="seconds"),
            "label": label,
            "prefill_tokens": prefill_tok,
            "sample_tokens": sample_tok,
            "delta_usd": round(delta, 6),
            "total_usd": new_tot,
        })
        COST_PATH.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
        return new_tot


def get_model_format(model_id: str) -> dict:
    for m in discover_models():
        if m["id"] == model_id:
            meta = m.get("meta") or {}
            return {
                "chat_format": meta.get("chat_format", "xml"),
                "user_tag": meta.get("user_tag", "human"),
                "assistant_tag": meta.get("assistant_tag", "solen"),
            }
    return {"chat_format": "xml", "user_tag": "human", "assistant_tag": "solen"}


def render_history(history: List[dict], message: str, use_l3: bool, fmt: dict = None) -> tuple:
    fmt = fmt or {"chat_format": "xml", "user_tag": "human", "assistant_tag": "solen"}
    head = SOLEN_L3_ANCHOR if use_l3 else ""
    if fmt["chat_format"] == "colon":
        u_lbl = fmt.get("user_tag", "Friend")
        a_lbl = fmt.get("assistant_tag", "Solen")
        parts = []
        for turn in history:
            q = turn.get("human", "").strip()
            a = turn.get("solen", "").strip()
            if q and a:
                parts.append(f"{u_lbl}: {q}\n{a_lbl}: {a}")
        parts.append(f"{u_lbl}: {message.strip()}\n{a_lbl}:")
        return head + "\n\n".join(parts), [f"\n{u_lbl}:", "\nHuman:", "\nUser:", f"</{a_lbl.lower()}>"]
    u_tag = fmt.get("user_tag", "human")
    a_tag = fmt.get("assistant_tag", "solen")
    parts = []
    for turn in history:
        q = turn.get("human", "").strip()
        a = turn.get("solen", "").strip()
        if q and a:
            parts.append(f"<{u_tag}>\n{q}\n</{u_tag}>\n\n<{a_tag}>\n{a}\n</{a_tag}>")
    parts.append(f"<{u_tag}>\n{message.strip()}\n</{u_tag}>\n\n<{a_tag}>\n")
    return head + "\n\n".join(parts), [f"</{a_tag}>", f"<{u_tag}>"]


def sample_parallel(model_id: str, history: List[dict], message: str, k: int, temp: float, max_tokens: int, seed_base: int) -> dict:
    init_clients()
    spent = float(get_ledger().get("usd_estimated", 0.0))
    if spent >= MAX_USD:
        raise RuntimeError(f"Budget cap reached (${spent:.4f} / ${MAX_USD:.2f}).")

    use_l3 = (model_id == "base_l3")
    fmt = get_model_format(model_id)
    prompt_str, stop_seqs = render_history(history, message, use_l3=use_l3, fmt=fmt)
    in_ids = TOKENIZER.encode(prompt_str, add_special_tokens=False)
    sc = get_sampler(model_id)

    futs = []
    for b in range(k):
        seed = seed_base + b
        fut = sc.sample(
            prompt=types.ModelInput.from_ints(in_ids),
            num_samples=1,
            sampling_params=types.SamplingParams(
                max_tokens=max_tokens,
                temperature=temp,
                top_p=0.95,
                seed=seed,
                stop=stop_seqs,
            ),
        )
        futs.append((b, seed, fut))

    branches = []
    total_sample = 0
    for b, seed, fut in futs:
        seq = fut.result().sequences[0]
        total_sample += len(seq.tokens)
        txt = TOKENIZER.decode(seq.tokens, skip_special_tokens=False)
        for s in stop_seqs:
            if s in txt:
                txt = txt.split(s, 1)[0]
        txt = txt.replace("<|endoftext|>", "").strip()
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        mean_lp = round(sum(lps) / len(lps), 4) if lps else None
        branches.append({
            "index": b,
            "seed": seed,
            "tokens": len(seq.tokens),
            "mean_logprob": mean_lp,
            "text": txt,
        })

    new_tot = record_cost(f"live_chat:{model_id[:28]}", len(in_ids) * k, total_sample)
    return {
        "model_id": model_id,
        "prefill_tokens": len(in_ids),
        "branches": branches,
        "spent_usd": new_tot,
        "max_usd": MAX_USD,
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send_json(self, obj: dict, code: int = 200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, path: Path):
        html = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def do_GET(self):
        route = urlparse(self.path).path
        if route in ("/", "/index.html"):
            self._send_html(UI_PATH)
            return
        if route in ("/evals", "/interviews", "/debriefs"):
            self._send_html(READER_UI_PATH)
            return
        if route == "/api/models":
            self._send_json({
                "models": discover_models(),
                "spent_usd": float(get_ledger().get("usd_estimated", 0.0)),
                "max_usd": MAX_USD,
            })
            return
        if route == "/api/evals":
            self._send_json({
                "evals": discover_evals(),
                "spent_usd": float(get_ledger().get("usd_estimated", 0.0)),
                "max_usd": MAX_USD,
            })
            return
        if route == "/api/debriefs":
            self._send_json({
                "debriefs": discover_debriefs(),
                "spent_usd": float(get_ledger().get("usd_estimated", 0.0)),
                "max_usd": MAX_USD,
            })
            return
        self.send_error(404)

    def do_POST(self):
        route = urlparse(self.path).path
        n = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(n).decode("utf-8"))
        try:
            if route == "/api/chat":
                res = sample_parallel(
                    model_id=payload["model_id"],
                    history=payload.get("history", []),
                    message=payload["message"],
                    k=max(1, min(4, int(payload.get("k", 2)))),
                    temp=float(payload.get("temperature", 0.85)),
                    max_tokens=max(64, min(2048, int(payload.get("max_tokens", 1536)))),
                    seed_base=int(payload.get("seed_base", int(dt.datetime.now().timestamp()) % 10000000)),
                )
                auto_log_chat_event(
                    session_id=payload.get("session_id") or f"chat_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    endpoint="chat",
                    model_id=payload["model_id"],
                    history=payload.get("history", []),
                    message=payload["message"],
                    result=res,
                    extra={"k": payload.get("k", 2), "temperature": payload.get("temperature", 0.85)},
                )
                self._send_json(res)
                return
            if route == "/api/compare":
                seed_base = int(payload.get("seed_base", int(dt.datetime.now().timestamp()) % 10000000))
                cmp_max = max(64, min(2048, int(payload.get("max_tokens", 1024))))
                left = sample_parallel(payload["left_model"], payload.get("history", []), payload["message"], 1, float(payload.get("temperature", 0.8)), cmp_max, seed_base)
                right = sample_parallel(payload["right_model"], payload.get("history", []), payload["message"], 1, float(payload.get("temperature", 0.8)), cmp_max, seed_base + 1)
                cmp_res = {"left": left, "right": right, "spent_usd": right["spent_usd"], "max_usd": MAX_USD}
                auto_log_chat_event(
                    session_id=payload.get("session_id") or f"cmp_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    endpoint="compare",
                    model_id=f"{payload['left_model'][:24]}__vs__{payload['right_model'][:24]}",
                    history=payload.get("history", []),
                    message=payload["message"],
                    result=cmp_res,
                )
                self._send_json(cmp_res)
                return
            if route == "/api/save_debrief":
                DEBRIEFS_DIR.mkdir(parents=True, exist_ok=True)
                stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
                title = (payload.get("title") or "solen_interview").strip().replace(" ", "_")
                out_path = DEBRIEFS_DIR / f"{title}_{stamp}.md"
                lines = [
                    f"# Live Solen Interview: {payload.get('title', 'Solen Session')}",
                    f"- Saved: `{dt.datetime.now().isoformat(timespec='seconds')}`",
                    f"- Model: `{payload.get('model_id', '')}`",
                    "",
                ]
                for idx, turn in enumerate(payload.get("history", []), 1):
                    lines.extend([
                        f"## Turn {idx}",
                        f"**Human:** {turn.get('human', '')}",
                        "",
                        f"**Solen:**",
                        "```text",
                        turn.get("solen", ""),
                        "```",
                        "",
                    ])
                out_path.write_text("\n".join(lines), encoding="utf-8")
                self._send_json({"saved": str(out_path)})
                return
            self.send_error(404)
        except Exception as e:
            self._send_json({"error": str(e)}, code=500)


def main():
    global MAX_USD
    ap = argparse.ArgumentParser(description="Live Multi-Solen Interactive Chat, Eval Diffs, & Interview Studio.")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()
    MAX_USD = args.max_usd
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Solen Studio running at http://localhost:{args.port} (/evals, /interviews, cap=${MAX_USD:.2f})")
    server.serve_forever()


if __name__ == "__main__":
    main()
