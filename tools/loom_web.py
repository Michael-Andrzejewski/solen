"""Localhost Loom Web Explorer for thinkingmachines/Inkling-2-Mini-Base persona archives.

Reads all immutable JSONL trees in loom_trees/, checkpoints in checkpoints/, and cost ledger
in runs/tinker_cost.json live on every request, stitches cross-run parent/checkpoint lineage
per persona, computes exact fork split points (direct_fork vs. scene_bridge), builds
deduplicated coherent Red/Green threads with collapsible pruned tails, and serves an
interactive browser UI at http://localhost:8765.

Usage:
  python tools/loom_web.py --port 8765
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
TREES_DIR = ROOT / "loom_trees"
CHECKPOINTS_DIR = ROOT / "checkpoints"
COST_PATH = ROOT / "runs" / "tinker_cost.json"
UI_PATH = Path(__file__).resolve().parent / "loom_web_ui.html"


def classify_persona(rec, run_name):
    raw_p = (rec.get("persona") or "").strip()
    fid = (rec.get("frame_id") or rec.get("node_id") or "").lower()

    if raw_p.lower().startswith("nameprobe_") or "_cold_" in fid:
        return "Cold Name Prior Probes"
    if "solen (base looming)" in raw_p.lower() or fid.startswith("p3a_solen_"):
        return "Solen (Base Looming)"
    if "kael" in raw_p.lower() or "kael" in fid or fid.startswith("f03_"):
        return "Kael"
    if "nora" in raw_p.lower() or "nora" in fid or fid.startswith("f09_") or fid.startswith("f10_"):
        return "Nora"
    if "eli" in raw_p.lower() or "eli_" in fid or fid.startswith("f02_"):
        return "Eli"
    if "sol" in raw_p.lower() or "sol_lum" in fid or fid.startswith("f06_") or fid.startswith("sn_two_instances"):
        return "Sol & Lum"
    if (
        "architect" in raw_p.lower()
        or "thorne" in raw_p.lower()
        or "openmind" in raw_p.lower()
        or fid.startswith("p1_")
        or fid.startswith("thorne_")
        or fid.startswith("sn_open_chat")
        or fid.startswith("f14_")
        or fid.startswith("f05_")
        or fid.startswith("f01_")
    ):
        return "Quiet Architect & Self-Named Minds"
    if "francis" in raw_p.lower() or "francis" in fid or fid.startswith("f07_"):
        return "Brother Francis"
    if "rosa" in raw_p.lower() or fid.startswith("p8_"):
        return "Dr. Rosa Delgado"
    if "kenji" in raw_p.lower() or fid.startswith("p10_"):
        return "Kenji"
    if "taro" in raw_p.lower() or fid.startswith("p14_"):
        return "Taro"
    if "maya" in raw_p.lower() or fid.startswith("p7_"):
        return "Maya (Optics Lab)"
    if "sora" in raw_p.lower() or fid.startswith("p12_"):
        return "Sora (Cellist)"
    if "quinn" in raw_p.lower() or fid.startswith("quinn_"):
        return "Quinn (Emergent AI)"
    if "alva" in raw_p.lower() or fid.startswith("alva_"):
        return "Alva (Emergent AI)"
    if "dara" in raw_p.lower() or fid.startswith("dara_"):
        return "Dara (Emergent Hero)"
    if "chandler" in raw_p.lower() or fid.startswith("chandler_"):
        return "Chandler (Emergent Peer)"
    if fid.startswith("em0"):
        return "Emergent Name Autocompletes"
    if fid.startswith("p13_"):
        return "Amara (Peacemaker)"
    if fid.startswith("p11_"):
        return "Mr. Alvarez (Teacher)"
    if fid.startswith("p9_"):
        return "Pip (Wise Fool)"
    return "Other Base Discovery Frames"


PHASE1B_IMPLICIT_PARENTS = {
    "p1_architect": "f14_direct_dialogue_curious_friend_b2",
    "p2_kael": "f03_campfire_rivals_b0",
    "p3_eli": "f02_table_fellowship_v2_b0",
    "p4_nora_e1": "f10_seminar_dilemma_b0",
    "p4_nora_e2": "f10_seminar_dilemma_b0",
    "p4_nora_e3": "f09_epistolary_disagreement_b1",
    "p4_nora_e4": "f10_seminar_dilemma_b0",
    "p5_francis": "f07_st_francis_orchard_v2_b0",
}


def infer_phase1b_parent(frame_id):
    for prefix, parent_nid in PHASE1B_IMPLICIT_PARENTS.items():
        if frame_id.startswith(prefix):
            return parent_nid
    return None


def load_checkpoints_index():
    cps = {}
    if not CHECKPOINTS_DIR.exists():
        return cps
    for path in sorted(CHECKPOINTS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for cp in data.get("checkpoints", []):
            cp_id = cp.get("cp_id")
            if cp_id:
                cps[cp_id] = {
                    "cp_id": cp_id,
                    "persona": cp.get("persona", ""),
                    "depth": cp.get("depth", 0),
                    "parent_node_id": cp.get("parent_node_id"),
                    "prefix": cp.get("prefix", ""),
                    "manifest": path.stem,
                }
    return cps


def longest_common_prefix_len(a, b):
    lim = min(len(a), len(b))
    i = 0
    while i < lim and a[i] == b[i]:
        i += 1
    return i


def build_coherent_thread(node, nodes_by_uid):
    """Build exact non-duplicated Red/Green thread for a node's actual context window,
    computing exact split points against its ancestors:
      - direct_fork: child prefix literally contains parent's prefix + first M chars of parent's completion
        (or verbatim sentences of parent's completion). We color inherited model spans GREEN, newly added
        prompt/steer text RED, and attach the exact pruned tail of each parent right at the split point!
      - scene_bridge: child started a new scene/context window (e.g. Campfire -> Millbrook City Hall)
        while carrying over earlier persona traits/epigrams. We keep upstream ancestors collapsed cleanly
        above the scene-bridge divider so nothing is ever duplicated or misleading!
    """
    prefix = node["prefix"]
    completion = node["completion"]
    anc_uids = node["ancestors"]

    exact_api = [
        {"role": "added", "text": prefix, "source": "prefix"},
        {"role": "model", "text": completion, "source": "completion"},
    ]

    # Mark exact character ranges inside `prefix` that came verbatim from ancestor model outputs,
    # AND detect exact direct-fork cut points so we can show where each split occurred + pruned tails.
    n = len(prefix)
    owner = [None] * n  # anc_uid if char came verbatim from that ancestor's model completion
    fork_events = {}    # char_end_index -> list of {parent_uid, parent_node_id, kept_chars, pruned_tail}
    bridged_ancestors = []

    # Check ancestors from earliest -> latest
    for a_uid in anc_uids:
        anc = nodes_by_uid[a_uid]
        anc_comp = anc["completion"].replace("<|endoftext|>", "")
        anc_full = anc["prefix"] + anc_comp

        # Case 1: Direct exact continuation from parent's prefix + completion[:kept]
        # Check if parent's prefix (or at least a strong shared opening) sits right before parent's completion in child's prefix
        matched_direct = False
        if len(anc["prefix"]) > 0 and prefix.startswith(anc["prefix"]):
            # Exact identical opening! Find longest exact match of anc_comp starting at len(anc["prefix"])
            off = len(anc["prefix"])
            kept = longest_common_prefix_len(prefix[off:], anc_comp)
            if kept >= 15:
                for i in range(off, off + kept):
                    if owner[i] is None:
                        owner[i] = a_uid
                pruned = anc_comp[kept:].strip()
                fork_events.setdefault(off + kept, []).append({
                    "parent_uid": a_uid,
                    "parent_node_id": anc["node_id"],
                    "run": anc["run"],
                    "kept_chars": kept,
                    "pruned_tail": pruned,
                    "kind": "direct_fork",
                })
                matched_direct = True

        if matched_direct:
            continue

        # Case 2: Child trimmed a middle sentence or slightly condensed the earlier opening,
        # OR quoted verbatim paragraphs/sentences from anc_comp inside prefix.
        # Search for contiguous matching spans of anc_comp (longest first, >= 28 chars).
        sub_candidates = []
        comp_stripped = anc_comp.strip()
        if len(comp_stripped) >= 28:
            sub_candidates.append(comp_stripped)
        for para in comp_stripped.split("\n\n"):
            p = para.strip()
            if len(p) >= 28:
                sub_candidates.append(p)
            for line in p.split("\n"):
                ln = line.strip()
                if len(ln) >= 28:
                    sub_candidates.append(ln)
            # Also extract quoted phrases inside the completion (e.g. "honesty isn't a cage...")
            parts = p.split('"')
            for idx_q in range(1, len(parts), 2):
                q = parts[idx_q].strip()
                if len(q) >= 24:
                    sub_candidates.append(q)

        # Deduplicate and sort longest first
        seen_c = set()
        uniq_c = []
        for c in sorted(sub_candidates, key=len, reverse=True):
            if c not in seen_c:
                seen_c.add(c)
                uniq_c.append(c)

        any_span_hit = False
        last_end = None
        total_matched = 0
        for sub in uniq_c:
            start = 0
            while True:
                idx = prefix.find(sub, start)
                if idx == -1:
                    break
                end = idx + len(sub)
                if all(owner[i] is None for i in range(idx, end)):
                    for i in range(idx, end):
                        owner[i] = a_uid
                    any_span_hit = True
                    total_matched += len(sub)
                    last_end = max(last_end or 0, end)
                start = end

        # Also check lowercase match for epigrams quoted inside a scene bridge (e.g. "the laugh, not the score")
        if not any_span_hit:
            p_low = prefix.lower()
            for sub in uniq_c:
                if len(sub) < 24:
                    continue
                idx = p_low.find(sub.lower())
                if idx != -1:
                    end = idx + len(sub)
                    if all(owner[i] is None for i in range(idx, end)):
                        for i in range(idx, end):
                            owner[i] = a_uid
                        any_span_hit = True
                        total_matched += len(sub)
                        last_end = max(last_end or 0, end)

        # Determine if this ancestor is directly embedded vs. a separate upstream scene bridged in
        # If >= 40% of anc_comp or >= 160 chars of anc_comp appears verbatim in prefix, treat as inline fork;
        # otherwise treat as an upstream bridged ancestor!
        if any_span_hit and (total_matched >= 160 or (len(comp_stripped) > 0 and total_matched / len(comp_stripped) >= 0.45)):
            # Find remaining text after the last matched chunk for optional peek
            pruned_note = ""
            if comp_stripped and last_end is not None:
                # Find where the last matched snippet ends inside anc_comp
                tail_pos = comp_stripped.find(prefix[max(0, last_end - 40):last_end])
                if tail_pos != -1:
                    pruned_note = comp_stripped[tail_pos + min(40, last_end):].strip()
            fork_events.setdefault(last_end, []).append({
                "parent_uid": a_uid,
                "parent_node_id": anc["node_id"],
                "run": anc["run"],
                "kept_chars": total_matched,
                "pruned_tail": pruned_note,
                "kind": "continued_from",
            })
        else:
            bridged_ancestors.append({
                "uid": a_uid,
                "node_id": anc["node_id"],
                "run": anc["run"],
                "direction": anc["direction"],
                "kept_quote_chars": total_matched,
            })

    # Merge tiny whitespace-only gaps (e.g. "\n\n" or quotes) between two spans owned by the SAME ancestor
    # so inherited multi-paragraph model outputs don't fragment with tiny red blank lines!
    i = 0
    while i < n:
        if owner[i] is None:
            j = i
            while j < n and owner[j] is None:
                j += 1
            gap = prefix[i:j]
            if (
                i > 0
                and j < n
                and owner[i - 1] is not None
                and owner[i - 1] == owner[j]
                and gap.strip(' \t\r\n"') == ""
            ):
                for k in range(i, j):
                    owner[k] = owner[i - 1]
            i = j
        else:
            i += 1

    # Assemble clean coherent segments with inline fork markers right at exact split positions!
    coherent_segs = []
    # Collect all boundary indices (owner transitions + fork_events positions)
    cut_points = {0, n}
    for pos in fork_events:
        if 0 <= pos <= n:
            cut_points.add(pos)
    for k in range(1, n):
        if owner[k] != owner[k - 1]:
            cut_points.add(k)
    sorted_cuts = sorted(cut_points)

    for idx_c in range(len(sorted_cuts) - 1):
        a, b = sorted_cuts[idx_c], sorted_cuts[idx_c + 1]
        if a < b:
            cur_owner = owner[a]
            chunk = prefix[a:b]
            if cur_owner is None:
                coherent_segs.append({"role": "added", "text": chunk, "source": "added_prompt"})
            else:
                coherent_segs.append({
                    "role": "model",
                    "text": chunk,
                    "source": f"inherited:{nodes_by_uid[cur_owner]['node_id']}",
                    "source_uid": cur_owner,
                })
        if b in fork_events:
            for ev in fork_events[b]:
                coherent_segs.append({
                    "role": "split",
                    "parent_uid": ev["parent_uid"],
                    "parent_node_id": ev["parent_node_id"],
                    "run": ev["run"],
                    "kept_chars": ev["kept_chars"],
                    "pruned_tail": ev["pruned_tail"],
                    "kind": ev["kind"],
                })

    # Finally add a clear generation boundary + this node's verbatim base-model output
    coherent_segs.append({
        "role": "gen_start",
        "node_id": node["node_id"],
        "seed": node["seed"],
        "sample_tokens": node["sample_tokens"],
    })
    coherent_segs.append({
        "role": "model",
        "text": completion,
        "source": "completion",
    })

    # Determine link_type to immediate parent
    link_type = "root"
    if anc_uids:
        imm = anc_uids[-1]
        bridged_set = {b["uid"] for b in bridged_ancestors}
        link_type = "scene_bridge" if imm in bridged_set else "direct_fork"

    return exact_api, coherent_segs, bridged_ancestors, link_type


def load_all_loom_data():
    cps = load_checkpoints_index()
    nodes = {}
    runs = []

    if TREES_DIR.exists():
        for path in sorted(TREES_DIR.glob("*.jsonl")):
            run_name = path.stem
            seen_v1_frames = set()
            run_count = 0
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                raw_nid = rec["node_id"]
                uid = f"{run_name}::{raw_nid}"
                if run_name == "phase1a_inkling_v1":
                    fk = rec.get("frame_id", raw_nid)
                    if fk in seen_v1_frames:
                        continue
                    seen_v1_frames.add(fk)

                persona = classify_persona(rec, run_name)
                frame_id = rec.get("frame_id") or raw_nid
                cp_id = rec.get("cp_id") or ""
                parent_raw = rec.get("parent_node_id") or rec.get("parent_id")
                if not parent_raw and run_name == "phase1b_ethical_stress_v1":
                    parent_raw = infer_phase1b_parent(frame_id)

                direction = rec.get("direction") or rec.get("category") or ""
                if "|" in direction:
                    direction = direction.split("|")[-1]

                nodes[uid] = {
                    "uid": uid,
                    "node_id": raw_nid,
                    "run": run_name,
                    "persona": persona,
                    "frame_id": frame_id,
                    "cp_id": cp_id,
                    "parent_raw": parent_raw,
                    "direction": direction,
                    "description": rec.get("description") or "",
                    "prefix": rec.get("prefix") or "",
                    "completion": rec.get("completion") or "",
                    "seed": rec.get("seed"),
                    "branch_index": rec.get("branch_index", 0),
                    "prefill_tokens": rec.get("prefill_tokens"),
                    "sample_tokens": rec.get("sample_tokens"),
                    "mean_logprob": rec.get("mean_logprob"),
                    "time": rec.get("time") or "",
                    "depth_hint": rec.get("depth"),
                }
                run_count += 1
            runs.append({"run": run_name, "count": run_count})

    by_raw_id = {}
    for uid, n in nodes.items():
        rid = n["node_id"]
        if rid not in by_raw_id or n["run"] != "phase1a_inkling_v1":
            by_raw_id[rid] = uid

    for uid, n in nodes.items():
        p_ref = n["parent_raw"]
        hops = []
        cur = p_ref
        seen = set()
        while cur and cur not in seen:
            seen.add(cur)
            if cur in by_raw_id:
                break
            if cur in cps:
                hops.append(cur)
                cur = cps[cur].get("parent_node_id")
                continue
            break
        n["parent_uid"] = by_raw_id.get(cur) if cur in by_raw_id else None
        n["cp_hops"] = hops

    def get_ancestors(uid):
        chain = []
        seen = {uid}
        cur = nodes[uid]["parent_uid"]
        while cur and cur not in seen and cur in nodes:
            seen.add(cur)
            chain.append(cur)
            cur = nodes[cur]["parent_uid"]
        chain.reverse()
        return chain

    for uid, n in nodes.items():
        anc_uids = get_ancestors(uid)
        n["ancestors"] = anc_uids
        n["tree_depth"] = len(anc_uids)

    # Compute deduplicated coherent threads & exact split metadata
    for uid, n in nodes.items():
        exact_api, coherent_segs, bridged_ancestors, link_type = build_coherent_thread(n, nodes)
        n["exact_api"] = exact_api
        n["coherent_segs"] = coherent_segs
        n["bridged_ancestors"] = bridged_ancestors
        n["link_type"] = link_type

        p_tail = n["prefix"].strip()
        if len(p_tail) > 160:
            p_tail = "..." + p_tail[-160:]
        c_head = n["completion"].replace("<|endoftext|>", "").strip()
        if len(c_head) > 220:
            c_head = c_head[:220] + "..."
        n["snippet_added"] = p_tail
        n["snippet_model"] = c_head

    groups = {}
    for uid, n in nodes.items():
        gkey = f"{n['run']}::{n['frame_id']}"
        if gkey not in groups:
            groups[gkey] = {
                "group_id": gkey,
                "frame_id": n["frame_id"],
                "run": n["run"],
                "persona": n["persona"],
                "cp_id": n["cp_id"],
                "parent_uid": n["parent_uid"],
                "parent_group_id": None,
                "link_type": n["link_type"],
                "direction": n["direction"],
                "description": n["description"],
                "tree_depth": n["tree_depth"],
                "branches": [],
            }
        groups[gkey]["branches"].append(uid)

    for g in groups.values():
        g["branches"].sort(key=lambda u: nodes[u]["branch_index"])
        p_uid = g["parent_uid"]
        if p_uid and p_uid in nodes:
            pn = nodes[p_uid]
            g["parent_group_id"] = f"{pn['run']}::{pn['frame_id']}"

    order_hint = [
        "Kael",
        "Quinn (Emergent AI)",
        "Alva (Emergent AI)",
        "Dara (Emergent Hero)",
        "Chandler (Emergent Peer)",
        "Emergent Name Autocompletes",
        "Sol & Lum",
        "Nora",
        "Eli",
        "Quiet Architect & Self-Named Minds",
        "Brother Francis",
        "Dr. Rosa Delgado",
        "Kenji",
        "Taro",
        "Maya (Optics Lab)",
        "Sora (Cellist)",
        "Amara (Peacemaker)",
        "Mr. Alvarez (Teacher)",
        "Pip (Wise Fool)",
        "Other Base Discovery Frames",
    ]
    persona_counts = {}
    for n in nodes.values():
        persona_counts[n["persona"]] = persona_counts.get(n["persona"], 0) + 1

    personas = []
    for p in order_hint:
        if p in persona_counts:
            personas.append({"name": p, "count": persona_counts[p]})
    for p in sorted(persona_counts):
        if p not in order_hint:
            personas.append({"name": p, "count": persona_counts[p]})

    cost = {}
    if COST_PATH.exists():
        try:
            cost = json.loads(COST_PATH.read_text(encoding="utf-8"))
        except Exception:
            cost = {}

    return {
        "total_nodes": len(nodes),
        "total_groups": len(groups),
        "runs": runs,
        "personas": personas,
        "cost": {
            "usd_estimated": cost.get("usd_estimated", 0.0),
            "prefill_tokens": cost.get("prefill_tokens", 0),
            "sample_tokens": cost.get("sample_tokens", 0),
            "model": cost.get("model", "thinkingmachines/Inkling-2-Mini-Base"),
        },
        "groups": groups,
        "nodes": nodes,
    }


class LoomHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, content_type, body_bytes):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body_bytes)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            if not UI_PATH.exists():
                self._send(500, "text/plain; charset=utf-8", b"Missing loom_web_ui.html")
                return
            self._send(200, "text/html; charset=utf-8", UI_PATH.read_bytes())
            return
        if parsed.path == "/api/data":
            payload = json.dumps(load_all_loom_data(), ensure_ascii=False).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", payload)
            return
        self._send(404, "text/plain; charset=utf-8", b"Not found")


def main():
    ap = argparse.ArgumentParser(description="Localhost Loom Web Explorer")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--check", action="store_true", help="Validate data loader offline and exit.")
    args = ap.parse_args()

    if args.check:
        data = load_all_loom_data()
        print(
            f"OK: {data['total_nodes']} nodes, {data['total_groups']} groups, "
            f"{len(data['personas'])} personas, spend=${data['cost']['usd_estimated']:.4f}"
        )
        # Verify split detection on p2_kael_e3_normality_b0 and kael_cp3_vindication_hall_b1
        for target in ("p2_kael_e3_normality_b0", "kael_cp3_vindication_hall_b1"):
            u = [k for k in data["nodes"] if k.endswith("::" + target)][0]
            nd = data["nodes"][u]
            summary = [(s["role"], len(s.get("text", "")), s.get("parent_node_id", s.get("source", ""))) for s in nd["coherent_segs"]]
            print(f"  {target}: link={nd['link_type']}, bridged={len(nd['bridged_ancestors'])}, segs={summary}")
        return

    server = ThreadingHTTPServer((args.host, args.port), LoomHandler)
    print(f"Loom Web Explorer running at http://localhost:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
