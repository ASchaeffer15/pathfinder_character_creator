"""
PFSRD2-Data On-Demand Remaster Rules Sync
Fetches the latest Pathfinder 2e Remaster rules directly from:
  https://github.com/devonjones/PFSRD2-Data

Downloads ONLY curated Remaster rules JSONs (conditions, skills & actions,
weapon/armor specialization groups, shields, armor, and Remaster traits) via
GitHub's Trees API + concurrent raw file fetches (~3 MB total, ~5-10 seconds,
no 1.4 GB full repo clone and zero Git dependency).

Usage:
  python -m scripts.sync_pfsrd2 --reset-memory
  python -m scripts.sync_pfsrd2 --reset-memory --include-custom-feats
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO_OWNER = "devonjones"
REPO_NAME = "PFSRD2-Data"
BRANCH = "main"
TREE_API_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/git/trees/{BRANCH}?recursive=1"
COMMIT_API_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/commits/{BRANCH}"
RAW_BASE_URL = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{BRANCH}/"

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
KNOWLEDGE_STORE_FILE = os.path.join(DATA_DIR, "knowledge_vectors.json")
VERSATILE_HERITAGES_FILE = os.path.join(DATA_DIR, "Pathfinder_2e_Remaster_Versatile_Heritages.txt")

# Remaster-only book folders to prioritize (excludes legacy Core Rulebook duplicates & huge image dirs)
REMASTER_FOLDERS = {
    "conditions": {"player_core"},
    "skills": {"player_core"},
    "weapon_groups": None,  # Flat directory (all 17 remastered weapon groups)
    "armor_groups": None,   # Flat directory (all 7 remastered armor groups)
    "shields": {"player_core", "treasure_vault_remastered"},
    "armor": {"player_core", "treasure_vault_remastered", "war_of_immortals"},
    "traits": {
        "player_core",
        "player_core_2",
        "gm_core",
        "treasure_vault_remastered",
        "war_of_immortals",
        "howl_of_the_wild",
        "battlecry",
        "npc_core",
        "tian_xia_character_guide",
    },
}


def _http_get_json(url: str, timeout: int = 20) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "Pathfinder2e-Character-Forge/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean_text(text: Any) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _extract_stat(stat_block: Dict[str, Any], key: str) -> str:
    val = stat_block.get(key)
    if isinstance(val, dict):
        return _clean_text(val.get("text") or val.get("name") or val.get("value") or "")
    if isinstance(val, list):
        return ", ".join(_clean_text(x.get("name") if isinstance(x, dict) else x) for x in val if x)
    return _clean_text(val)


def _format_source(record: Dict[str, Any]) -> str:
    sources = record.get("sources") or []
    if sources and isinstance(sources[0], dict):
        name = sources[0].get("name", "")
        page = sources[0].get("page")
        return f"{name} p.{page}" if (name and page) else name
    return ""


def _select_target_paths(tree_entries: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    selected: Dict[str, List[str]] = {k: [] for k in REMASTER_FOLDERS}
    for entry in tree_entries:
        if entry.get("type") != "blob":
            continue
        path = entry.get("path", "")
        if not path.endswith(".json"):
            continue
        parts = path.split("/")
        top = parts[0]
        if top not in REMASTER_FOLDERS:
            continue
        allowed_subs = REMASTER_FOLDERS[top]
        if allowed_subs is None:
            selected[top].append(path)
        elif len(parts) >= 3 and parts[1] in allowed_subs:
            selected[top].append(path)
    for k in selected:
        selected[k].sort()
    return selected


def _fetch_all_records(paths_by_cat: Dict[str, List[str]], max_workers: int = 20) -> Dict[str, List[Dict[str, Any]]]:
    tasks: List[Tuple[str, str]] = []
    for cat, paths in paths_by_cat.items():
        for p in paths:
            tasks.append((cat, p))

    results: Dict[str, List[Dict[str, Any]]] = {k: [] for k in paths_by_cat}
    errors = 0

    def _download(cat_path: Tuple[str, str]) -> Tuple[str, Optional[Dict[str, Any]]]:
        cat, path = cat_path
        try:
            data = _http_get_json(RAW_BASE_URL + path, timeout=15)
            return cat, data
        except Exception:
            return cat, None

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        for cat, data in pool.map(_download, tasks):
            if data is not None:
                results[cat].append(data)
            else:
                errors += 1

    if errors:
        print(f"[!] Notice: {errors} individual JSON files failed to fetch and were skipped.")

    # Deduplicate by name per category, preferring edition == 'remastered'
    for cat, records in results.items():
        by_name: Dict[str, Dict[str, Any]] = {}
        for rec in records:
            name = (rec.get("name") or "").strip()
            if not name:
                continue
            key = name.lower()
            existing = by_name.get(key)
            if existing is None or (rec.get("edition") == "remastered" and existing.get("edition") != "remastered"):
                by_name[key] = rec
        results[cat] = [by_name[k] for k in sorted(by_name)]

    return results


def _build_condition_chunks(records: List[Dict[str, Any]]) -> List[str]:
    chunks = []
    for rec in records:
        name = rec.get("name", "")
        text = _clean_text(rec.get("text", ""))
        src = _format_source(rec)
        if name and text:
            chunks.append(f"Condition: {name} ({src or 'PF2e Remaster'}): {text[:750]}")
    return chunks


def _build_skill_chunks(records: List[Dict[str, Any]]) -> List[str]:
    chunks = []
    for rec in records:
        skill_name = rec.get("name", "")
        src = _format_source(rec)
        skill_obj = rec.get("skill") or {}
        overview = _clean_text(skill_obj.get("text") or rec.get("text") or "")
        if overview:
            chunks.append(f"Skill: {skill_name} ({src or 'Player Core'}): {overview[:600]}")

        for act in skill_obj.get("actions") or []:
            act_name = act.get("name", "")
            if not act_name:
                continue
            act_type = ""
            if isinstance(act.get("action_type"), dict):
                act_type = act["action_type"].get("name", "")
            traits = ", ".join(
                t.get("name", "") for t in (act.get("traits") or []) if isinstance(t, dict) and t.get("name")
            )
            desc = _clean_text(act.get("text", ""))
            crit_s = _clean_text(act.get("critical_success", ""))
            succ = _clean_text(act.get("success", ""))
            fail = _clean_text(act.get("failure", ""))
            crit_f = _clean_text(act.get("critical_failure", ""))

            parts = [f"Skill Action ({skill_name}): {act_name}"]
            meta = [x for x in [act_type, f"Traits: {traits}" if traits else ""] if x]
            if meta:
                parts.append(f"[{' | '.join(meta)}]")
            if desc:
                parts.append(desc[:420])
            if crit_s:
                parts.append(f"Critical Success: {crit_s[:180]}")
            if succ:
                parts.append(f"Success: {succ[:180]}")
            if fail:
                parts.append(f"Failure: {fail[:180]}")
            if crit_f:
                parts.append(f"Critical Failure: {crit_f[:180]}")
            chunks.append(" ".join(parts))
    return chunks


def _build_specialization_chunks(weapon_groups: List[Dict[str, Any]], armor_groups: List[Dict[str, Any]]) -> List[str]:
    chunks = []
    for wg in weapon_groups:
        name = wg.get("name", "")
        text = _clean_text(wg.get("text", ""))
        if name and text:
            chunks.append(f"Weapon Critical Specialization ({name} Group): {text[:550]}")
    for ag in armor_groups:
        name = ag.get("name", "")
        text = _clean_text(ag.get("text", ""))
        if name and text:
            chunks.append(f"Armor Specialization ({name} Group): {text[:550]}")
    return chunks


def _build_defense_gear_chunks(shields: List[Dict[str, Any]], armors: List[Dict[str, Any]]) -> List[str]:
    chunks = []
    for sh in shields:
        name = sh.get("name", "")
        sb = sh.get("stat_block") or {}
        ac = _extract_stat(sb, "ac_bonus")
        hardness = _extract_stat(sb, "hardness")
        hp_bt = _extract_stat(sb, "hp_bt") or _extract_stat(sb, "hp")
        speed_pen = _extract_stat(sb, "speed_penalty")
        bulk = _extract_stat(sb, "bulk")
        price = _extract_stat(sb, "price")
        desc = _clean_text(sh.get("text") or sb.get("text") or "")
        stats = ", ".join(
            f"{k}: {v}" for k, v in [
                ("AC Bonus", ac), ("Hardness", hardness), ("HP/BT", hp_bt),
                ("Speed Penalty", speed_pen), ("Bulk", bulk), ("Price", price)
            ] if v
        )
        chunks.append(f"Remaster Shield: {name} ({_format_source(sh) or 'Remaster'}). {stats}. {desc[:280]}".strip())

    for arm in armors:
        name = arm.get("name", "")
        sb = arm.get("stat_block") or {}
        cat = _extract_stat(sb, "category")
        ac = _extract_stat(sb, "ac_bonus")
        dex_cap = _extract_stat(sb, "dex_cap")
        check_pen = _extract_stat(sb, "check_penalty")
        speed_pen = _extract_stat(sb, "speed_penalty")
        strength = _extract_stat(sb, "strength")
        group = _extract_stat(sb, "group")
        bulk = _extract_stat(sb, "bulk")
        traits = _extract_stat(sb, "traits")
        stats = ", ".join(
            f"{k}: {v}" for k, v in [
                ("Category", cat), ("AC Bonus", ac), ("Dex Cap", dex_cap),
                ("Check Penalty", check_pen), ("Speed Penalty", speed_pen),
                ("Strength", strength), ("Group", group), ("Bulk", bulk), ("Traits", traits)
            ] if v
        )
        chunks.append(f"Remaster Armor: {name} ({_format_source(arm) or 'Remaster'}). {stats}.".strip())
    return chunks


def _build_trait_chunks(records: List[Dict[str, Any]]) -> List[str]:
    chunks = []
    for rec in records:
        name = rec.get("name", "")
        text = _clean_text(rec.get("text", ""))
        src = _format_source(rec)
        if name and text:
            chunks.append(f"Remaster Trait [{name}] ({src or 'PF2e Remaster'}): {text[:500]}")
    return chunks


def _append_prechunked_doc(
    documents: List[Dict[str, Any]],
    chunks: List[Dict[str, Any]],
    title: str,
    chunk_texts: List[str],
    added_at: str
):
    if not chunk_texts:
        return
    doc_id = f"doc_{len(documents) + 1}_{abs(hash(title)) % 10000}"
    documents.append({
        "id": doc_id,
        "title": title,
        "chunks": len(chunk_texts),
        "added_at": added_at
    })
    for idx, text in enumerate(chunk_texts, start=1):
        words = sorted(set(re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())))
        chunks.append({
            "doc_id": doc_id,
            "doc_title": title,
            "chunk_id": idx,
            "text": text.strip(),
            "terms": words
        })


def sync_pfsrd2(reset_memory: bool = True, include_custom_feats: bool = True) -> Dict[str, Any]:
    t0 = time.time()
    print(f"[*] Querying {REPO_OWNER}/{REPO_NAME} ({BRANCH}) metadata & file tree...")
    commit_info = _http_get_json(COMMIT_API_URL)
    commit_sha = commit_info.get("sha", "unknown")[:10]
    commit_date = (commit_info.get("commit", {}).get("committer", {}).get("date") or "")[:10]
    print(f"[+] Upstream HEAD: {commit_sha} ({commit_date})")

    tree_resp = _http_get_json(TREE_API_URL, timeout=30)
    paths_by_cat = _select_target_paths(tree_resp.get("tree", []))
    total_files = sum(len(v) for v in paths_by_cat.values())
    print(f"[*] Downloading {total_files} Remaster rules JSON files across {len(paths_by_cat)} categories...")

    records = _fetch_all_records(paths_by_cat)
    dl_elapsed = time.time() - t0
    print(f"[+] Downloaded & deduplicated Remaster rules in {dl_elapsed:.2f}s:")
    for cat, recs in records.items():
        print(f"    - {cat:<16}: {len(recs):>4} records")

    # Build fresh knowledge store (cleans out old test/duplicate entries when reset_memory=True)
    documents: List[Dict[str, Any]] = []
    chunks: List[Dict[str, Any]] = []

    if not reset_memory and os.path.exists(KNOWLEDGE_STORE_FILE):
        with open(KNOWLEDGE_STORE_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
            documents = [d for d in existing.get("documents", []) if not d.get("title", "").startswith("PFSRD2 Remaster")]
            kept_ids = {d["id"] for d in documents}
            chunks = [c for c in existing.get("chunks", []) if c.get("doc_id") in kept_ids]

    sync_tag = f"PFSRD2-Data @{commit_sha} ({commit_date})"

    # 1. Core Combat & Action Economy Reference
    core_combat_chunks = [
        "Pathfinder 2e Remaster Three-Action Economy: Every turn, a character receives 3 actions and 1 reaction. Actions include Strike, Stride, Step (does not trigger Reactive Strike), Raise a Shield (+2 circumstance bonus to AC), Demoralize, Cast a Spell (typically 2 actions), and class actions like Sudden Charge (2 actions: Stride twice and Strike).",
        "Pathfinder 2e Remaster Multiple Attack Penalty (MAP): First attack is at full bonus. Second attack takes -5 (-4 with Agile weapons like Dagger, Shortsword, or Fist). Third and subsequent attacks take -10 (-8 with Agile).",
        "Pathfinder 2e Remaster Shield Block Reaction: Requires having used Raise a Shield earlier in the round. When hit with physical damage, the shield's Hardness reduces damage taken; any excess damage is dealt to both the character and the shield.",
        "Pathfinder 2e Remaster Four Degrees of Success: Critical Success (beat DC by 10+ or Nat 20 improves degree by one step), Success (meet or beat DC), Failure (below DC), Critical Failure (miss DC by 10+ or Nat 1 worsens degree by one step). Off-Guard replaces legacy Flat-Footed (-2 circumstance penalty to AC).",
    ]
    _append_prechunked_doc(documents, chunks, "Pathfinder 2e Remaster Core Combat Rules", core_combat_chunks, sync_tag)

    # 2. Versatile Heritages local guide
    if os.path.exists(VERSATILE_HERITAGES_FILE):
        with open(VERSATILE_HERITAGES_FILE, "r", encoding="utf-8") as f:
            vh_raw = f.read()
        vh_chunks = [p.strip() for p in re.split(r"\n\s*\n", vh_raw) if p.strip()]
        _append_prechunked_doc(documents, chunks, "Pathfinder 2e Remaster Versatile Heritages", vh_chunks, "Remaster Curated Reference")

    # 3. PFSRD2-Data Remaster categories
    _append_prechunked_doc(documents, chunks, "PFSRD2 Remaster Conditions (Player Core)", _build_condition_chunks(records["conditions"]), sync_tag)
    _append_prechunked_doc(documents, chunks, "PFSRD2 Remaster Skills & Actions (Player Core)", _build_skill_chunks(records["skills"]), sync_tag)
    _append_prechunked_doc(
        documents, chunks,
        "PFSRD2 Remaster Weapon & Armor Specializations",
        _build_specialization_chunks(records["weapon_groups"], records["armor_groups"]),
        sync_tag
    )
    _append_prechunked_doc(
        documents, chunks,
        "PFSRD2 Remaster Shields & Armor Reference",
        _build_defense_gear_chunks(records["shields"], records["armor"]),
        sync_tag
    )
    _append_prechunked_doc(documents, chunks, "PFSRD2 Remaster Traits Reference", _build_trait_chunks(records["traits"]), sync_tag)

    # 4. Optionally re-index current user custom feats (from data/custom_feats.json) without duplicates
    if include_custom_feats:
        from backend.feat_excel_service import load_custom_feats
        custom_feats = load_custom_feats()
        if custom_feats:
            cf_chunks = []
            for cf in custom_feats:
                traits_str = ", ".join(cf.get("traits", [])) if cf.get("traits") else "None"
                cf_chunks.append(
                    f"Custom Feat: {cf['name']} (Level {cf['level']} {cf['type']} Feat | Actions: {cf.get('actions', 'Passive')} | Traits: {traits_str}): {cf['description']}"
                )
            _append_prechunked_doc(documents, chunks, "Custom Homebrew Feats (Active Catalog)", cf_chunks, "Active Custom Feats")

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(KNOWLEDGE_STORE_FILE, "w", encoding="utf-8") as f:
        json.dump({"documents": documents, "chunks": chunks}, f, indent=2, ensure_ascii=False)

    size_kb = os.path.getsize(KNOWLEDGE_STORE_FILE) / 1024.0
    total_elapsed = time.time() - t0
    print(f"\n[+] Saved clean Remaster RAG memory to {KNOWLEDGE_STORE_FILE}")
    print(f"    - Documents: {len(documents)} | Chunks: {len(chunks)} | Size: {size_kb:.1f} KB")
    print(f"    - Total sync time: {total_elapsed:.2f}s")

    return {
        "commit_sha": commit_sha,
        "commit_date": commit_date,
        "documents": len(documents),
        "chunks": len(chunks),
        "size_kb": round(size_kb, 1),
        "elapsed_s": round(total_elapsed, 2),
    }


def main():
    parser = argparse.ArgumentParser(description="Sync latest PF2e Remaster rules from devonjones/PFSRD2-Data into RAG memory")
    parser.add_argument("--reset-memory", action="store_true", default=True, help="Clean old RAG memory before writing fresh Remaster rules (default: True)")
    parser.add_argument("--keep-existing", action="store_true", help="Keep non-PFSRD2 documents already in knowledge_vectors.json")
    parser.add_argument("--no-custom-feats", action="store_true", help="Do not re-index data/custom_feats.json")
    args = parser.parse_args()

    sync_pfsrd2(
        reset_memory=not args.keep_existing,
        include_custom_feats=not args.no_custom_feats,
    )


if __name__ == "__main__":
    main()
