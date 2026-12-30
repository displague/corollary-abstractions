"""Write docs/experiment-ledger.tsv: one row per experiments/*.py file.

Reach is computed from imports, as in docs/CONSOLIDATION.md. Loaded is a
measured list from docs/adr/0221-experiment-audit.md. The family and its
verdict are judgments from the cited records. An unassigned file is an error.
"""
import ast
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

# Modules seen in sys.modules while `chat.py` answered 25 lines, reader
# weights present, 2026-12-29. "option" adds what --participants, --concepts,
# --lessons, --facts and --compare loaded. "lazy" is imported inside a loaded
# module for a case those runs did not reach.
PLAIN = set("""chat_identity chat_library chat_profiles claims concepts dialogue entity_state
expression_engine expression_parity external_rates formal_expression local_dialogue
local_imagination local_quantities natural_chat natural_language natural_model natural_rules
object_roles operation_program quantity_chat quantity_links quantity_literals quantity_memory
quantity_native quantity_reader rate_scenario reader_registry reference_chat
relation_types relations scale_chat scale_laws scale_reader source_chat word_problem_coverage
word_problem_pairs""".split())
OPTION = set("""claim_reader concept_reader lesson_reader object_reader object_veto owned
owner_reader participant_lexicon participant_native participant_reader relation_reader
report_vocabulary scope_reader reference_reader""".split())
LAZY = set("""rate_grammar source_reader source_support focus_reader limit_reader intro_reader
revision_scope revision_cues claim_case claim_source scale_assist""".split())

# family, verdict, evidence, pattern. The first match wins.
#   session   the shared Rust session does this itself
#   offline   Rust runs or checks it, but only experiments call that code
#   live      Python chat can use it and the session has no replacement
#   study     trains or tests a live family's readers, installed or not
#   rejected  a tested reader kept out of chat, no Rust version
#   untried   never tried in chat
#   early     research from before there was a chat
#   tool      measurement and release tooling
FAMILIES = [
    ("exact expressions", "session", "0087 0210", r"formal_expression|expression_(engine|parity|compare)"),
    ("counting in the session", "session", "0230 0231", r"kind_judge|counting_reader"),
    ("word problems in the session", "session", "0234", r"story_reader"),
    ("search by meaning", "rejected", "0081 0082 0222", r"dictionary_.*|gemma_search|question_meaning"),
    ("unit and ownership evidence", "offline", "0166-0180", r"action_.*|attachment_evaluation|claim_(checks|measurement|study)|edge_checks|expression_(checks|grading|measurement|study)|mention_ewt|mixed_.*|report_pair_.*|route_.*|intermediate_replay|event_proposals|inquiry_proposals|role_suggestions|native_measurement|historical_agreement|lesson_(decisions|evidence|grades|replay|representation|worker|writes)|contender_replay"),
    ("chat and API harness", "tool", "0080 0083 0151 0190", r"public_.*|live_session_check|system_.*|whole_chat.*|check_.*|routing_order|long_reference|history_reference|reproduce_.*"),
    ("test and release timing", "tool", "0156-0179", r"write_(batch|module_shadow|order_shadow|path_probe)|writer_profile|validation_.*|release_shadow.*|restore_probe|reuse_probe|fixture_.*|discovery_intervals|suite_cost|shape_.*|native_(shape|write).*|native_shapes|analogy_(cost|shadow)|nearest_authored|profile_wlp"),
    ("report reading diagnosis", "tool", "0223", r"report_blockers"),
    ("early tiny models", "early", "v0.1-v0.9", r"train|train_(span|gen|pgen|analogy|corpus_analogy|tactic_policy)|run_.*|solvex2?|syngen|exprgen|langgen|qagen|realsyn|tokenizers|pretrain_maskskel|analogygen|corpus_analogy.*|demo_.*|diagnose_analogy|depth_.*|analyze_depth_consumers|tactic_curve|story_curve|quantize"),
    ("word-problem readers", "live", "0085 0089 0219", r"quantity_(chat|reader|native|parity|links|literals|examples|trial|cost|cached|followup)|word_problem_.*|operand_reader|train_quantity_reader|score_quantity_dialogues|operation_program"),
    ("operation and transfer readers", "offline", "0085-0091 0219", r"operation_.*|transfer_.*|train_transfer_roles|unit_.*|word_blind|requested_.*|train_requested|question_worlds|terminal_data|role_chat"),
    ("linked question readers", "offline", "0097-0100 0106-0108", r"question_.*|address_.*|train_addresses|role_(data|features|kernel|mawps|native|reader|score|session|sources_trial|trial|vectors|worlds)|fit_role.*|vector_.*"),
    ("inventory and category counts", "offline", "0088 0130-0134", r"inventory_.*|count.*|noun_.*|boundary_.*"),
    ("typed requests and events", "offline", "0135 0136", r"typed_.*|paired_arithmetic|event_.*"),
    ("observations and inquiry", "offline", "0137 0138 0141", r"observation_.*|inquiry_.*|asking_.*"),
    ("operations across turns", "offline", "0139 0140 0142", r"turn_.*|binding_(capture|fit|gate|lessons|measure|native|public|reader|replay|score)|program_.*"),
    ("shares, plans and people", "offline", "0143-0152 0217", r"portion_.*|query_.*|legal_.*|plan_.*|clause_.*|people_.*|links_.*|role_derivations|grounded_edit"),
    ("deferred rates and revisions", "rejected", "0153-0163 0217", r"deferred_.*|revision_(chat|scores|state|worker)|rate_relation|contrast_.*|balanced_scores|assignment_.*|role_(failure|mask.*)"),
    ("scaling laws", "live", "v0.27", r"scale_.*|train_scale|natural_.*|compare_natural|visibility_audit"),
    ("rates, plans and undo", "live", "v0.27 v0.28", r"rate_.*|external_rates|source_.*|train_source.*|train_rate_grammar|compare_.*|revision_.*|grammar_controls|withdraw.*|delayed_.*|paired_episodes|quantity_memory"),
    ("chat shell and references", "live", "v0.26-v0.28", r"dialogue|chat_.*|local_.*|reader_registry"),
    ("finding an earlier statement", "live", "0029", r"reference_.*|train_reference|identity_probe"),
    ("taught concepts and relations", "live", "0031 0032", r"concept.*|train_concepts|relation.*|train_relations|entity_state|object_.*|train_objects|definition_.*|intro_.*|train_introductions"),
    ("who said it and whose it is", "live", "0033-0079 0093", r"claim.*|train_claim.*|owne[dr].*|train_owners|scope_.*|train_scope|train_report_scope|report_.*|lesson_.*|train_lessons|unquoted_lessons|participant_.*|train_participants|limit_.*|train_limits|focus_.*|train_focus|edit_.*|train_edits|dis(pute|sent)_.*|stance_.*|train_stance.*|gap_.*|train_gap|name_adjacency|speaker_.*|person_.*|train_people|fallback_.*|bystander_positions|class_question_probe|separate_.*|write_(check|trial)|target_.*|train_quantity_target|quantity_(target|positions|vocabulary)|label_.*|train_labels|binding_(checks|trial)|train_bindings|measurement_reader|qualifier_.*|train_qualifiers|amount_.*|train_amount|linked_.*|direction_.*|alignment_trial|train_alignment|verb_alignment|unknown_report_frames"),
]
TRAIN = re.compile(r"train.*|kind_judge|counting_reader|story_reader|.*_(fit|lessons|examples|stories|continuations|exchanges|data|worlds|training|sources)|fit_.*|run_(all|grid|depth_consumers)|.*gen|qagen|pretrain.*")
MISNAMED = set("""compare_rate_grammar object_check withdrawal_check participant_projection
dissent_gate person_chat quantity_vocabulary delayed_rules""".split())  # Evaluations.
COMPONENT = re.compile(r".*_(reader|native|chat|model|roles|state|kernel|features|panel|panels|ledger|rules|laws|registry|identity|library|profiles|grammar|scenario|memory|types|literals|links|language|dialogue|worker|vocabulary|store|engine|program|request|policy|gate|check|veto|relation|rates|evidence|facts|projection|units|search|edit|imagination|quantities|lexicon|assist|support|cues|scope)|dialogue|claims|concepts|owned|relations|formal_expression|count_source|quantize|tokenizers")


def resolve(module, importer):
    for base in (importer.parent, ROOT, ROOT / "experiments", ROOT / "scripts"):
        path = base.joinpath(*module.split("."))
        for file in (path.with_name(path.name + ".py"), path / "__init__.py"):
            if file.is_file():
                return Path(os.path.normpath(file))


def imports(file, seen={}):
    if file not in seen:
        names = []
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                stem = node.module or ""
                names += [stem] * bool(stem) + [f"{stem}.{a.name}".strip(".") for a in node.names]
        seen[file] = {f for n in names if (f := resolve(n, file))} - {file}
    return seen[file]


def reach(entry):
    done, todo = set(), [ROOT / entry]
    while todo:
        file = todo.pop()
        if file not in done:
            done.add(file)
            todo += imports(file)
    return done


def rows():
    files = sorted((ROOT / "experiments").glob("*.py"))
    roots = {name: reach(entry) for name, entry in
             (("chat", "chat.py"), ("http", "scripts/serve_chat.py"), ("evaluate", "evaluate.py"))}
    tested = {f for t in (ROOT / "tests").rglob("*.py") for f in imports(t)}
    used = {}
    for file in files:
        for other in imports(file):
            used[other] = used.get(other, 0) + 1
    text = "\n".join(p.read_text(encoding="utf-8") for base in ("docs", "experiments")
                     for p in (ROOT / base).rglob("*.md"))
    cited = set(re.findall(r"\b([a-z_0-9]+)\.py\b", text)) | set(
        re.findall(r"experiments\.([a-z_0-9]+)", text))
    for file in files:
        name = file.stem
        match = next((f for f in FAMILIES if re.fullmatch(f[3], name)), None)
        if match is None:
            raise SystemExit(f"No family for {name}")
        family, verdict, evidence, _ = match
        loaded = "plain" if name in PLAIN else "option" if name in OPTION else "lazy" if name in LAZY else ""
        role = ("component" if loaded else "training" if TRAIN.fullmatch(name)
                else "component" if COMPONENT.fullmatch(name) and name not in MISNAMED else "evaluation")
        if verdict == "tool":
            role = "evaluation"
        if loaded and verdict != "session":
            verdict = "live"
        elif verdict == "live":
            verdict = "rejected" if role == "component" else "study"
        links = [k for k, v in roots.items() if file in v] + ["tests"] * (file in tested)
        links += ["cited"] * (name in cited) + ["imported"] * (file in used)
        yield (name, len(file.read_bytes().splitlines()), family, verdict, role,
               loaded or "-", ",".join(links) or "-", evidence)


if __name__ == "__main__":
    out = ["file\tlines\tfamily\tverdict\trole\tloaded\treach\tevidence"]
    out += ["\t".join(map(str, row)) for row in rows()]
    target = ROOT / "docs" / "experiment-ledger.tsv"
    data = ("\n".join(out) + "\n").encode()
    if "--check" in sys.argv:
        sys.exit(target.read_bytes().replace(b"\r\n", b"\n") != data)
    target.write_bytes(data)
