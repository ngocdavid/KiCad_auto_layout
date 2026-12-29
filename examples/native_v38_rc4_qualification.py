#!/usr/bin/env python3
"""Adapted RC4 native qualification (requires real KiCad 10.0.8). Uses temporary fixtures only."""
import base64, copy, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from cryptography.hazmat.primitives import serialization
import pcbnew

RC3 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RC3), str(RC3 / "scripts")]

import workflow
from layout_v38.router import digest
from evidence_engine.lifecycle import policy_stamp


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_cli(script: str, *args, env=None, safe=True, check=True):
    e = dict(env or os.environ)
    if safe:
        e["PYTHONSAFEPATH"] = "1"
        e.pop("PYTHONPATH", None)
    cmd = [sys.executable, *(["-P"] if safe else []), str(RC3 / "scripts" / script), *map(str, args)]
    r = subprocess.run(cmd, env=e, capture_output=True, text=True, timeout=300)
    if check and r.returncode != 0:
        raise RuntimeError(f"CLI failed (rc={r.returncode}): {cmd}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r


def make_local_libs(proj: Path):
    (proj / "sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "Local")(type "KiCad")(uri "${KIPRJMOD}/Local.kicad_sym")(options "")(descr "")))\n', encoding="utf-8")
    (proj / "fp-lib-table").write_text('(fp_lib_table (version 7) (lib (name "Local")(type "KiCad")(uri "${KIPRJMOD}/Local.pretty")(options "")(descr "")))\n', encoding="utf-8")
    (proj / "Local.pretty").mkdir(exist_ok=True)
    (proj / "Local.pretty/P2.kicad_mod").write_text('''(footprint "P2" (version 20240108) (generator "pcbnew") (generator_version "8.0") (layer "F.Cu")
      (property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (uuid "66666666-6666-4666-8666-666666666601") (effects (font (size 1 1) (thickness 0.15))))
      (property "Value" "P2" (at 0 2 0) (layer "F.Fab") (uuid "66666666-6666-4666-8666-666666666602") (effects (font (size 1 1) (thickness 0.15))))
      (property "Datasheet" "https://example.invalid/ds" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "66666666-6666-4666-8666-666666666603") (effects (font (size 1 1) (thickness 0.15))))
      (property "Description" "2-pin" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "66666666-6666-4666-8666-666666666604") (effects (font (size 1 1) (thickness 0.15))))
      (attr smd)
      (fp_rect (start -2.0 -1.2) (end 2.0 1.2) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "66666666-6666-4666-8666-666666666605"))
      (pad "1" smd rect (at -1.0 0) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "66666666-6666-4666-8666-666666666606"))
      (pad "2" smd rect (at 1.0 0) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "66666666-6666-4666-8666-666666666607"))
    )''', encoding="utf-8")
    (proj / "Local.kicad_sym").write_text('''(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") (generator_version "8.0")
      (symbol "P2" (pin_numbers hide) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
        (property "Reference" "U" (at 2.032 0 90) (effects (font (size 1.27 1.27))))
        (property "Value" "P2" (at 0 0 90) (effects (font (size 1.27 1.27))))
        (property "Footprint" "Local:P2" (at -1.778 0 90) (effects (font (size 1.27 1.27)) hide))
        (property "Datasheet" "https://example.invalid/ds" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
        (property "Description" "2-pin" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
        (symbol "P2_0_1"
          (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))
        )
        (symbol "P2_1_1"
          (pin bidirectional line (at 0 3.81 270) (length 1.27) (name "1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
          (pin bidirectional line (at 0 -3.81 90) (length 1.27) (name "2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        )
      )
    )''', encoding="utf-8")


def write_sch_pcb(proj: Path, stem="board", save_kicad10=True):
    make_local_libs(proj)
    (proj / f"{stem}.kicad_pro").write_text(json.dumps({"meta": {"filename": f"{stem}.kicad_pro", "version": 3}}, indent=2) + "\n", encoding="utf-8")
    (proj / f"{stem}.kicad_sch").write_text(f'''(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0") (uuid "11111111-1111-4111-8111-111111111111") (paper "A4")
      (lib_symbols
        (symbol "Local:P2" (pin_numbers hide) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
          (property "Reference" "U" (at 2.032 0 90) (effects (font (size 1.27 1.27))))
          (property "Value" "P2" (at 0 0 90) (effects (font (size 1.27 1.27))))
          (property "Footprint" "Local:P2" (at -1.778 0 90) (effects (font (size 1.27 1.27)) hide))
          (property "Datasheet" "https://example.invalid/ds" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
          (property "Description" "2-pin" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
          (symbol "P2_0_1"
            (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))
          )
          (symbol "P2_1_1"
            (pin bidirectional line (at 0 3.81 270) (length 1.27) (name "1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
            (pin bidirectional line (at 0 -3.81 90) (length 1.27) (name "2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
          )
        )
      )
      (wire (pts (xy 101.6 85.09) (xy 127 85.09)) (stroke (width 0) (type default)) (uuid "22222222-2222-4222-8222-222222222201"))
      (wire (pts (xy 101.6 92.71) (xy 127 92.71)) (stroke (width 0) (type default)) (uuid "22222222-2222-4222-8222-222222222202"))
      (label "BUS_A" (at 114.3 85.09 0) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "22222222-2222-4222-8222-222222222203"))
      (label "KEEP" (at 114.3 92.71 0) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "22222222-2222-4222-8222-222222222204"))
      (symbol (lib_id "Local:P2") (at 101.6 88.9 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "33333333-3333-4333-8333-333333333301")
        (property "Reference" "U1" (at 104.14 88.138 0) (effects (font (size 1.27 1.27)) (justify left)))
        (property "Value" "P2" (at 104.14 90.678 0) (effects (font (size 1.27 1.27)) (justify left)))
        (property "Footprint" "Local:P2" (at 99.822 88.9 90) (effects (font (size 1.27 1.27)) hide))
        (property "Datasheet" "https://example.invalid/ds" (at 101.6 88.9 0) (effects (font (size 1.27 1.27)) hide))
        (property "Description" "2-pin" (at 101.6 88.9 0) (effects (font (size 1.27 1.27)) hide))
        (pin "1" (uuid "33333333-3333-4333-8333-333333333311")) (pin "2" (uuid "33333333-3333-4333-8333-333333333312"))
        (instances (project "{stem}" (path "/11111111-1111-4111-8111-111111111111" (reference "U1") (unit 1)))))
      (symbol (lib_id "Local:P2") (at 127 88.9 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "33333333-3333-4333-8333-333333333302")
        (property "Reference" "U2" (at 129.54 88.138 0) (effects (font (size 1.27 1.27)) (justify left)))
        (property "Value" "P2" (at 129.54 90.678 0) (effects (font (size 1.27 1.27)) (justify left)))
        (property "Footprint" "Local:P2" (at 125.222 88.9 90) (effects (font (size 1.27 1.27)) hide))
        (property "Datasheet" "https://example.invalid/ds" (at 127 88.9 0) (effects (font (size 1.27 1.27)) hide))
        (property "Description" "2-pin" (at 127 88.9 0) (effects (font (size 1.27 1.27)) hide))
        (pin "1" (uuid "33333333-3333-4333-8333-333333333321")) (pin "2" (uuid "33333333-3333-4333-8333-333333333322"))
        (instances (project "{stem}" (path "/11111111-1111-4111-8111-111111111111" (reference "U2") (unit 1)))))
      (sheet_instances (path "/" (page "1")))
    )''', encoding="utf-8")

    pcb_raw = '''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4")
      (layers (0 "F.Cu" signal) (4 "In1.Cu" signal) (6 "In2.Cu" signal) (31 "B.Cu" signal)
              (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user)
              (40 "B.Paste" user) (41 "F.Paste" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))
      (net 0 "") (net 1 "/BUS_A") (net 2 "/KEEP")
      (gr_rect (start 0 0) (end 30 20) (stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "44444444-4444-4444-8444-444444444400"))
      (footprint "Local:P2" (layer "F.Cu") (uuid "44444444-4444-4444-8444-444444444401") (at 6.13 10.27 90)
        (property "Reference" "U1" (at 0 -2 90) (layer "F.SilkS") (uuid "44444444-4444-4444-8444-444444444411") (effects (font (size 1 1) (thickness 0.15))))
        (property "Value" "P2" (at 0 2 90) (layer "F.Fab") (uuid "44444444-4444-4444-8444-444444444412") (effects (font (size 1 1) (thickness 0.15))))
        (property "Footprint" "Local:P2" (at 0 0 90) (layer "F.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444413") (effects (font (size 1 1) (thickness 0.15))))
        (property "Datasheet" "https://example.invalid/ds" (at 0 0 90) (layer "F.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444414") (effects (font (size 1 1) (thickness 0.15))))
        (property "Description" "2-pin" (at 0 0 90) (layer "F.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444418") (effects (font (size 1 1) (thickness 0.15))))
        (path "/33333333-3333-4333-8333-333333333301") (attr smd)
        (fp_rect (start -2.0 -1.2) (end 2.0 1.2) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "44444444-4444-4444-8444-444444444415"))
        (pad "1" smd rect (at -1.0 0 90) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "/BUS_A") (uuid "44444444-4444-4444-8444-444444444416"))
        (pad "2" smd rect (at 1.0 0 90) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "/KEEP") (uuid "44444444-4444-4444-8444-444444444417"))
      )
      (footprint "Local:P2" (layer "B.Cu") (uuid "44444444-4444-4444-8444-444444444402") (at 23.37 10.11 225)
        (property "Reference" "U2" (at 0 -2 225) (layer "B.SilkS") (uuid "44444444-4444-4444-8444-444444444421") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
        (property "Value" "P2" (at 0 2 225) (layer "B.Fab") (uuid "44444444-4444-4444-8444-444444444422") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
        (property "Footprint" "Local:P2" (at 0 0 225) (layer "B.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444423") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
        (property "Datasheet" "https://example.invalid/ds" (at 0 0 225) (layer "B.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444424") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
        (property "Description" "2-pin" (at 0 0 225) (layer "B.Fab") (hide yes) (uuid "44444444-4444-4444-8444-444444444428") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
        (path "/33333333-3333-4333-8333-333333333302") (attr smd)
        (fp_rect (start -2.0 -1.2) (end 2.0 1.2) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd") (uuid "44444444-4444-4444-8444-444444444425"))
        (pad "1" smd rect (at -1.0 0 225) (size 0.6 0.6) (layers "B.Cu" "B.Paste" "B.Mask") (net 1 "/BUS_A") (uuid "44444444-4444-4444-8444-444444444426"))
        (pad "2" smd rect (at 1.0 0 225) (size 0.6 0.6) (layers "B.Cu" "B.Paste" "B.Mask") (net 2 "/KEEP") (uuid "44444444-4444-4444-8444-444444444427"))
      )
    )'''
    pcb_path = proj / f"{stem}.kicad_pcb"
    if save_kicad10:
        tmp = proj.parent / f"_seed_{stem}.kicad_pcb"
        tmp.write_text(pcb_raw, encoding="utf-8")
        b = pcbnew.LoadBoard(str(tmp))
        pcbnew.SaveBoard(str(pcb_path), b)
        tmp.unlink()
    else:
        pcb_path.write_text(pcb_raw, encoding="utf-8")
    return proj / f"{stem}.kicad_sch", pcb_path


def sign_stages_1_and_2(proj: Path, sch: Path, pcb: Path, priv: Path, env: dict):
    run_cli("skillctl.py", "--project", proj, "init", "--v37", env=env)
    ev = proj / "evidence"; ev.mkdir()
    erc = ev / "erc.json"
    run_cli("native_check.py", "--kind", "ERC", "--input", sch, "--output", erc, env=env, safe=True)
    xml_dir = ev / "xml"
    run_cli("native_netlist_export.py", "--schematic", sch, "--out-dir", xml_dir, env=env, safe=True)
    bom = ev / "bom.csv"
    subprocess.run(["kicad-cli", "sch", "export", "bom", "-o", str(bom), str(sch)], check=True)  # Tests V3.7.0 default "Refs" header too!

    periph = json.loads((RC3 / "examples/peripheral_v36/project.json").read_text(encoding="utf-8"))
    from peripheral_interfaces import peripheral
    a0 = periph["interfaces"][0]
    a0.update(family="spi", variant=peripheral.registry()["spi"]["variants"][0], pins={"1": "SCK", "2": "MOSI"}, pin_nets={"1": "/BUS_A", "2": "/KEEP"},
              constraints=[{"net": "/BUS_A", "metric": "track_width_mm", "unit": "mm", "min": 0.15, "source": "demo"}])
    periph["devices"]["U1"]["pins"] = {"1": ["SCK"], "2": ["MOSI"]}
    (ev / "peripheral.json").write_text(json.dumps(periph, indent=2) + "\n", encoding="utf-8")

    layers = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
    style = {
        "schema": "routing-style-profile-3.3", "reviewed": True, "reviewer": "van-ngoc-lab", "source": "spec",
        "layers": layers,
        "classes": {
            "GPIO_STD": {
                "width_mm_by_layer": {l: 0.2 for l in layers},
                "clearance_mm": 0.2,
                "via_palette": [{"type": "through", "span": ["F.Cu", "B.Cu"], "diameter_mm": 0.6, "drill_mm": 0.3}],
            }
        },
        "net_classes": {"/BUS_A": "GPIO_STD", "/KEEP": "GPIO_STD"},
        "bus_corridors": [],
        "exceptions": [],
    }
    (ev / "style.json").write_text(json.dumps(style, indent=2) + "\n", encoding="utf-8")

    classification = {
        "/BUS_A": {"source": "spec", "function": "GPIO", "topology": "point-to-point", "classes": ["GPIO_STD"], "effective_class": "GPIO_STD", "generic_router_approved": True},
        "/KEEP":  {"source": "spec", "function": "GPIO", "topology": "point-to-point", "classes": ["GPIO_STD"], "effective_class": "GPIO_STD", "generic_router_approved": True},
    }
    plan_doc = {
        "schema": "routing-plan-3.5", "reviewed": True, "reviewer": "van-ngoc-lab", "source": "spec",
        "classification": classification,
        "groups": [
            {"id": "GRP_1", "type": "GENERAL_GPIO", "generic_router": True, "nets": ["/BUS_A"], "layers": ["F.Cu", "B.Cu"], "wave": 6, "factors": [3, 2, 2, 2, 1], "depends_on": [], "source": "spec", "reference_review": "In1/In2"},
            {"id": "GRP_2", "type": "GENERAL_GPIO", "generic_router": True, "nets": ["/KEEP"],  "layers": ["F.Cu", "B.Cu"], "wave": 6, "factors": [3, 2, 2, 2, 1], "depends_on": ["GRP_1"], "source": "spec", "reference_review": "In1/In2"},
        ],
    }
    constraints_doc = {
        "nets": {"/BUS_A": ["GPIO_STD"], "/KEEP": ["GPIO_STD"]},
        "layers": layers,
        "regions": ["NORMAL"],
        "rules": [
            {"id": "R_W", "field": "track_width_mm", "limits": {"min": 0.15, "max": 0.3}, "source": "spec", "reviewed": True},
            {"id": "R_C", "field": "clearance_mm", "limits": {"min": 0.15}, "source": "spec", "reviewed": True},
        ],
    }
    eng_prof = {"schema": "engineering-profile-3.4", "reviewed": True, "source": "spec", "reviewer": "van-ngoc-lab",
                "rails": [{"id": "vdd", "source": "spec", "allowable_droop_v": 0.1, "step_a": 0.5, "branches": [{"r_ohm": 0.02, "l_h": 0.0}], "frequencies_hz": [1000000.0]}]}
    (ev / "eng_prof.json").write_text(json.dumps(eng_prof, indent=2) + "\n", encoding="utf-8")
    run_cli("engineering_audit.py", pcb, "--profile", ev / "eng_prof.json", "--netlist", xml_dir / "netlist.xml", "-o", ev / "eng_audit.json", env=env)

    note = ev / "note.txt"; note.write_text("Native RC3 test\n", encoding="utf-8")
    def rev_doc(kind, design):
        schema = {"pinmux": "pinmux-review-1", "power_budget": "power-budget-review-1", "placement_report": "placement-review-1"}.get(kind, kind + "-1")
        field = "items" if kind in ("pinmux", "power_budget", "placement_report") else "findings"
        p = ev / f"{kind}.json"
        p.write_text(json.dumps({"schema": schema, "status": "REVIEWED", "reviewer": "van-ngoc-lab", "source": "spec", "input_sha256": sha(design),
                                 field: [{"id": "c1", "decision": "ACCEPTED", "evidence": {"path": str(note), "sha256": sha(note)}}]}, indent=2) + "\n", encoding="utf-8")
        return p

    for st_num in (1, 2):
        sdir = ev / f"s{st_num}"; sdir.mkdir()
        design = sch if st_num == 1 else pcb
        shutil.copyfile(note, sdir / "notes.txt")
        shutil.copyfile(ev / "peripheral.json", sdir / "peripheral.json")
        shutil.copyfile(ev / "eng_prof.json", sdir / "eng_prof.json")
        shutil.copyfile(ev / "eng_audit.json", sdir / "eng_audit.json")
        draft = sdir / "draft.json"
        run_cli("engineering_gate.py", "template", "--v37", "--stage", str(st_num), "--design", design, "--peripheral-project", sdir / "peripheral.json", "-o", draft, env=env)
        d = json.loads(draft.read_text(encoding="utf-8"))
        d["reviewer"] = "van-ngoc-lab"
        d["engineering_profile"] = "eng_prof.json"
        d["check_decisions"] = [{"id": "vdd", "decision": "ACCEPTED", "rationale": "ok", "evidence": ["eng_audit.json"]}]
        for r in d["decisions"]: r.update(decision="ACCEPTED", rationale="ok", evidence=["notes.txt"])
        for r in d["strategy_v35"]["ledger"]: r.update(decision="ACCEPTED", rationale="ok", evidence=["notes.txt"])
        for c in d["strategy_v35"]["conflicts"]: c.update(decision="RESOLVED", rationale="ok", evidence=["notes.txt"])
        d["peripheral_v36"]["coverage_rationale"] = "ok"; d["peripheral_v36"]["coverage_evidence"] = ["notes.txt"]
        for r in d["peripheral_v36"]["decisions"]: r.update(decision="ACCEPTED", rationale="ok", evidence=["notes.txt"])
        if st_num == 1:
            shutil.copyfile(xml_dir / "netlist.xml", sdir / "netlist.xml")
            shutil.copyfile(xml_dir / "netlist_export.json", sdir / "netlist_export.json")
            (sdir / "classification.json").write_text(json.dumps(classification, indent=2) + "\n", encoding="utf-8")
            d["netlist"] = "netlist.xml"; d["netlist_export"] = "netlist_export.json"; d["strategy_v35"]["classification"] = "classification.json"
        else:
            shutil.copyfile(ev / "style.json", sdir / "style.json")
            (sdir / "plan.json").write_text(json.dumps(plan_doc, indent=2) + "\n", encoding="utf-8")
            (sdir / "constraints.json").write_text(json.dumps(constraints_doc, indent=2) + "\n", encoding="utf-8")
            d["routing_profile"] = "style.json"; d["strategy_v35"]["plan"] = "plan.json"; d["strategy_v35"]["constraints"] = "constraints.json"
        draft.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
        bundle = sdir / "bundle.json"
        run_cli("engineering_gate.py", "seal", draft, "-o", bundle, env=env)
        if st_num == 1:
            sch_aud = ev / "sch_aud.json"; sch_aud.write_text('{"passed":true,"issues":[]}\n', encoding="utf-8")
            items = [("schematic", sch), ("bom", bom), ("erc_report", erc), ("component_review", rev_doc("component_review", sch)),
                     ("schematic_audit", sch_aud), ("pinmux", rev_doc("pinmux", sch)), ("power_budget", rev_doc("power_budget", sch)), ("engineering_gate", bundle)]
        else:
            items = [("board", pcb), ("footprint_review", rev_doc("footprint_review", pcb)), ("mechanical_review", rev_doc("mechanical_review", pcb)),
                     ("placement_report", rev_doc("placement_report", pcb)), ("engineering_gate", bundle)]
        for k, p in items:
            run_cli("workflow.py", "--project", proj, "record", str(st_num), k, p, env=env)
        run_cli("workflow.py", "--project", proj, "approve", str(st_num), "--reviewer", "van-ngoc-lab", "--note", f"Stage {st_num} ok", "--private-key", priv, env=env)


def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        trust = td / "trust"; trust.mkdir()
        priv = trust / "priv.pem"; pub = trust / "pub.pem"
        workflow.generate_keypair(priv, pub)
        priv2 = trust / "wrong_priv.pem"; pub2 = trust / "wrong_pub.pem"
        workflow.generate_keypair(priv2, pub2)
        env = dict(os.environ, PCB_AGENT_PUBLIC_KEY_FILE=str(pub), PCB_AGENT_REQUIRE_V37="1")

        # === TEST A: Out-of-the-box RC2/RC3 Native Geometry + Transaction on BOTH 20240108 & 20260206 ===
        for fmt, is10 in [("20240108", False), ("20260206", True)]:
            pdir = td / f"rc2_{fmt}"; pdir.mkdir()
            _, pcb = write_sch_pcb(pdir, save_kicad10=is10)
            w = td / f"w_{fmt}"; w.mkdir()
            for safe_flag in (True, False):
                g_out = w / f"nat_{safe_flag}.json"
                run_cli("layout_v38.py", "geometry", pcb, "-o", g_out, env=env, safe=safe_flag)
            run_cli("layout_v38.py", "review-template", w / "nat_True.json", "-o", w / "rev.json", env=env)
            rev = json.loads((w / "rev.json").read_text())
            rev.update(
                geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="RC3 native check", rules_source="spec",
                selected_nets=["/BUS_A", "/KEEP"], routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
                rules={"grid_mm": 0.5, "track_width_mm": 0.2, "clearance_mm": 0.2, "edge_clearance_mm": 0.5,
                       "via_diameter_mm": 0.6, "via_drill_mm": 0.3, "min_annular_mm": 0.125, "min_drill_mm": 0.2,
                       "max_via_aspect_ratio": 8.0, "approved_via_palette_mm": [[0.6, 0.3]]},
                net_reviews={n: {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "ok"} for n in ("/BUS_A", "/KEEP")},
            )
            (w / "rev_filled.json").write_text(json.dumps(rev, indent=2))
            run_cli("layout_v38.py", "prepare", w / "nat_True.json", w / "rev_filled.json", "-o", w / "model.json", env=env)
            run_cli("layout_v38.py", "plan", w / "model.json", "-o", w / "cand.json", env=env)
            run_cli("layout_v38.py", "stage", pdir, td / f"q_{fmt}", w / "model.json", w / "cand.json", "--execute", "--kicad-cli", "kicad-cli", "-o", w / "tx.json", env=env)
            tx = json.loads((w / "tx.json").read_text())
            assert tx["status"] == "QUARANTINED_NATIVE_CLEAN" and tx["new_issue_count"] == 0 and tx["remaining_issue_count"] == 0
            print(f"[RC2/RC3 Native {fmt}] status={tx['status']} new={tx['new_issue_count']} rem={tx['remaining_issue_count']}")

        # === TEST B: Full RC3 Signed Scope (Group 1 + Predecessor-Signed Group 2 + 5 Negative Security Controls) ===
        sproj = td / "signed_proj"; sproj.mkdir()
        sch, pcb = write_sch_pcb(sproj, save_kicad10=True)
        sign_stages_1_and_2(sproj, sch, pcb, priv, env)
        print("[Signed Project] Stages 1 & 2 signed on KiCad 10.0.8 (including default 'Refs' BOM header!)")

        sw = td / "sw"; sw.mkdir()
        run_cli("layout_v38.py", "geometry", pcb, "-o", sw / "nat1.json", env=env)
        run_cli("layout_v38.py", "review-template", sw / "nat1.json", "-o", sw / "rev1.json", env=env)
        rev1 = json.loads((sw / "rev1.json").read_text())
        rev1.update(
            geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="Group 1 signed test", rules_source="Stage 2 signed style",
            selected_nets=["/BUS_A"], routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
            rules={"grid_mm": 0.5, "track_width_mm": 0.2, "clearance_mm": 0.2, "edge_clearance_mm": 0.5,
                   "via_diameter_mm": 0.6, "via_drill_mm": 0.3, "min_annular_mm": 0.125, "min_drill_mm": 0.2,
                   "max_via_aspect_ratio": 8.0, "approved_via_palette_mm": [[0.6, 0.3]]},
            net_reviews={"/BUS_A": {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "ok"}},
        )
        (sw / "rev1_ok.json").write_text(json.dumps(rev1, indent=2))
        run_cli("layout_v38.py", "prepare", sw / "nat1.json", sw / "rev1_ok.json", "-o", sw / "model1.json", env=env)

        # Negative Control 1: Altered width (0.25 vs signed 0.20) must block!
        rev1_badw = copy.deepcopy(rev1); rev1_badw["rules"]["track_width_mm"] = 0.25
        (sw / "rev1_badw.json").write_text(json.dumps(rev1_badw, indent=2))
        run_cli("layout_v38.py", "prepare", sw / "nat1.json", sw / "rev1_badw.json", "-o", sw / "model1_badw.json", env=env)
        r_badw = run_cli("layout_rc3.py", "signed-plan", sproj, "GRP_1", sw / "model1_badw.json", "-o", sw / "c_badw.json", env=env, check=False)
        print("[Negative: Altered Width] blocked rc:", r_badw.returncode, "|", r_badw.stderr.strip())
        assert r_badw.returncode == 2, r_badw.stderr

        # Positive Group 1: signed-plan -> signed-verify -> signed-optimize -> signed-stage --execute
        run_cli("layout_rc3.py", "signed-plan", sproj, "GRP_1", sw / "model1.json", "-o", sw / "cand1.json", env=env)
        run_cli("layout_rc3.py", "signed-verify", sproj, "GRP_1", sw / "model1.json", sw / "cand1.json", "-o", sw / "ver1.json", env=env)
        run_cli("layout_rc3.py", "signed-optimize", sproj, "GRP_1", sw / "model1.json", "-o", sw / "opt1.json", env=env)
        run_cli("layout_rc3.py", "signed-stage", sproj, "GRP_1", sw / "model1.json", sw / "cand1.json", td / "q_grp1", "--execute", "--kicad-cli", "kicad-cli", "-o", sw / "tx1.json", env=env)
        tx1 = json.loads((sw / "tx1.json").read_text())
        assert tx1["status"] == "QUARANTINED_REVIEW_REQUIRED" and tx1["new_issue_count"] == 0 and tx1["remaining_issue_count"] == 1
        print(f"[Group 1 Signed Stage] status={tx1['status']} new={tx1['new_issue_count']} rem={tx1['remaining_issue_count']}")

        # Now apply Group 1's verified copper to a working copy of sproj to test Group 2 with Predecessor Receipt!
        sproj2 = td / "signed_proj_g2"
        shutil.copytree(sproj, sproj2)
        shutil.copyfile(td / "q_grp1/board.kicad_pcb", sproj2 / "board.kicad_pcb")
        pcb2 = sproj2 / "board.kicad_pcb"

        run_cli("layout_v38.py", "geometry", pcb2, "-o", sw / "nat2.json", env=env)
        run_cli("layout_v38.py", "review-template", sw / "nat2.json", "-o", sw / "rev2.json", env=env)
        rev2 = json.loads((sw / "rev2.json").read_text())
        rev2.update(
            geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="Group 2 after GRP_1", rules_source="Stage 2 signed style",
            selected_nets=["/KEEP"], routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
            rules=rev1["rules"],
            net_reviews={"/KEEP": {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "ok"}},
        )
        (sw / "rev2_ok.json").write_text(json.dumps(rev2, indent=2))
        run_cli("layout_v38.py", "prepare", sw / "nat2.json", sw / "rev2_ok.json", "-o", sw / "model2.json", env=env)

        # Negative Control 2: Missing receipt on GRP_2 must block!
        r_norec = run_cli("layout_rc3.py", "signed-plan", sproj2, "GRP_2", sw / "model2.json", "-o", sw / "c_norec.json", env=env, check=False)
        print("[Negative: Missing Receipt on GRP_2] blocked rc:", r_norec.returncode, "|", r_norec.stderr.strip())
        assert r_norec.returncode == 2, r_norec.stderr

        # Generate prefix-template and sign externally with Ed25519
        run_cli("layout_rc3.py", "prefix-template", sproj2, "GRP_2", sw / "model2.json", "-o", sw / "prefix_draft.json", env=env)
        payload = json.loads((sw / "prefix_draft.json").read_text())
        payload.update(reviewer="van-ngoc-lab", rationale="Verified GRP_1 DRC and connectivity")
        msg = digest(payload).encode("ascii")

        # Negative Control 3: Wrong Ed25519 key signature must block!
        wrong_key = serialization.load_pem_private_key(priv2.read_bytes(), password=None)
        bad_rec = sw / "bad_receipt.json"
        bad_rec.write_text(json.dumps({"payload": payload, "signature": base64.b64encode(wrong_key.sign(msg)).decode()}, indent=2))
        r_badsig = run_cli("layout_rc3.py", "signed-plan", sproj2, "GRP_2", sw / "model2.json", "--receipt", bad_rec, "-o", sw / "c_badsig.json", env=env, check=False)
        print("[Negative: Wrong Receipt Signature] blocked rc:", r_badsig.returncode, "|", r_badsig.stderr.strip())
        assert r_badsig.returncode == 2, r_badsig.stderr

        # Sign with trusted key -> Positive Group 2!
        good_key = serialization.load_pem_private_key(priv.read_bytes(), password=None)
        good_rec = sw / "good_receipt.json"
        good_rec.write_text(json.dumps({"payload": payload, "signature": base64.b64encode(good_key.sign(msg)).decode()}, indent=2))
        run_cli("layout_rc3.py", "signed-plan", sproj2, "GRP_2", sw / "model2.json", "--receipt", good_rec, "-o", sw / "cand2.json", env=env)
        run_cli("layout_rc3.py", "signed-verify", sproj2, "GRP_2", sw / "model2.json", sw / "cand2.json", "--receipt", good_rec, "-o", sw / "ver2.json", env=env)
        run_cli("layout_rc3.py", "signed-stage", sproj2, "GRP_2", sw / "model2.json", sw / "cand2.json", td / "q_grp2", "--receipt", good_rec, "--execute", "--kicad-cli", "kicad-cli", "-o", sw / "tx2.json", env=env)
        tx2 = json.loads((sw / "tx2.json").read_text())
        assert tx2["status"] == "QUARANTINED_NATIVE_CLEAN" and tx2["new_issue_count"] == 0 and tx2["remaining_issue_count"] == 0
        print(f"[Group 2 Signed Stage w/ Receipt] status={tx2['status']} new={tx2['new_issue_count']} rem={tx2['remaining_issue_count']}")

        # Negative Control 4: Stale PCB after receipt signed must block!
        pcb2_backup = pcb2.read_bytes()
        pcb2.write_bytes(pcb2_backup + b"\n")
        r_stale = run_cli("layout_rc3.py", "signed-stage", sproj2, "GRP_2", sw / "model2.json", sw / "cand2.json", td / "q_stale", "--receipt", good_rec, "--execute", "--kicad-cli", "kicad-cli", "-o", sw / "tx_stale.json", env=env, check=False)
        print("[Negative: Stale PCB] blocked rc:", r_stale.returncode, "|", r_stale.stderr.strip())
        assert r_stale.returncode == 2, r_stale.stderr
        pcb2.write_bytes(pcb2_backup)

        # === TEST C: Native 4-Terminal MST Tree (`native-tree`) + LQFP-48 Corner `auto-fanout` + `quality` ===
        tree_pcb = td / "tree4.kicad_pcb"
        tree_seed = td / "tree4_seed.kicad_pcb"
        tree_seed.write_text('''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4")
          (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
          (net 0 "") (net 1 "SPI_CLK")
          (gr_rect (start 0 0) (end 30 20) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "77777777-7777-4777-8777-777777777700"))
          (footprint "Fixture:P1" (layer "F.Cu") (at 4 4) (uuid "77777777-7777-4777-8777-777777777701") (property "Reference" "U1" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "F.Cu" "F.Mask") (net 1 "SPI_CLK") (uuid "77777777-7777-4777-8777-777777777711")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 12 4) (uuid "77777777-7777-4777-8777-777777777702") (property "Reference" "U2" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "F.Cu" "F.Mask") (net 1 "SPI_CLK") (uuid "77777777-7777-4777-8777-777777777712")))
          (footprint "Fixture:P1" (layer "B.Cu") (at 20 14) (uuid "77777777-7777-4777-8777-777777777703") (property "Reference" "U3" (at 0 0) (layer "B.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "B.Cu" "B.Mask") (net 1 "SPI_CLK") (uuid "77777777-7777-4777-8777-777777777713")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 25 6) (uuid "77777777-7777-4777-8777-777777777704") (property "Reference" "U4" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "F.Cu" "F.Mask") (net 1 "SPI_CLK") (uuid "77777777-7777-4777-8777-777777777714")))
        )''', encoding="utf-8")
        pcbnew.SaveBoard(str(tree_pcb), pcbnew.LoadBoard(str(tree_seed)))
        run_cli("layout_v38.py", "geometry", tree_pcb, "-o", sw / "tree_nat.json", env=env)
        run_cli("layout_v38.py", "review-template", sw / "tree_nat.json", "-o", sw / "tree_rev.json", env=env)
        trev = json.loads((sw / "tree_rev.json").read_text())
        trev.update(
            geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="4-terminal MST preview", rules_source="spec",
            selected_nets=["SPI_CLK"], routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
            rules=rev1["rules"],
            net_reviews={"SPI_CLK": {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "slow clock preview"}},
        )
        (sw / "tree_rev_ok.json").write_text(json.dumps(trev, indent=2))
        (sw / "tree_req.json").write_text(json.dumps({"net": "SPI_CLK"}, indent=2))
        run_cli("layout_rc3.py", "native-tree", sw / "tree_nat.json", sw / "tree_rev_ok.json", sw / "tree_req.json", "-o", sw / "tree_out.json", env=env)
        tout = json.loads((sw / "tree_out.json").read_text())
        print(f"[Native 4-Terminal Tree] status={tout['status']} terminals={tout['terminal_count']} branches={len(tout['branches'])}")

        # Positive unsigned quality CLI check:
        run_cli("layout_rc3.py", "quality", td / "w_20260206/model.json", td / "w_20260206/cand.json", "-o", sw / "qual_unsigned.json", env=env)
        print("[Quality CLI on unsigned native candidate] status=", json.loads((sw / "qual_unsigned.json").read_text())["status"])

        # Finding Verified: Catch-22 on `layout_rc3.py quality` for `signed-plan` / `signed-optimize` candidates!
        opt1_doc = json.loads((sw / "opt1.json").read_text())
        derived_signed_model = sw / "derived_signed_model.json"
        derived_signed_model.write_text(json.dumps(opt1_doc["best"]["model"], indent=2))
        r_q1 = run_cli("layout_rc3.py", "quality", sw / "model1.json", sw / "cand1.json", "-o", sw / "qual1_a.json", env=env, check=False)
        r_q2 = run_cli("layout_rc3.py", "quality", derived_signed_model, sw / "cand1.json", "-o", sw / "qual1_b.json", env=env, check=False)
        print("[Finding Verified: quality CLI w/ original model + signed-plan cand] rc:", r_q1.returncode, "|", r_q1.stderr.strip())
        print("[Finding Verified: quality CLI w/ derived signed model + signed-plan cand] rc:", r_q2.returncode, "|", r_q2.stderr.strip())
        assert r_q1.returncode == 2 and r_q2.returncode == 2
        run_cli("layout_rc3.py", "signed-quality", sproj, "GRP_1", sw / "model1.json", sw / "cand1.json", "-o", sw / "signed_quality.json", env=env)
        run_cli("layout_rc3.py", "signed-quality", sproj, "GRP_1", sw / "model1.json", sw / "opt1.json", "-o", sw / "signed_opt_quality.json", env=env)

        # Negative Control 5: Bypassing signed-stage via layout_v38.py stage on a derived signed_scope model must block!
        r_bypass = run_cli("layout_v38.py", "stage", sproj, td / "q_bypass", derived_signed_model, sw / "cand1.json", "--execute", "--kicad-cli", "kicad-cli", "-o", sw / "tx_bypass.json", env=env, check=False)
        print("[Negative: Legacy stage bypass on signed model] blocked rc:", r_bypass.returncode, "|", r_bypass.stderr.strip())
        assert r_bypass.returncode == 2 and "Signed model requires RC3 scope revalidation" in r_bypass.stderr

        r_repass = run_cli("layout_rc3.py", "signed-plan", sproj, "GRP_1", derived_signed_model, "-o", sw / "c_repass.json", env=env, check=False)
        print("[Negative: Re-passing derived signed model] blocked rc:", r_repass.returncode, "|", r_repass.stderr.strip())
        assert r_repass.returncode == 2 and "Pass original reviewed model" in r_repass.stderr

        # === TEST D: Real Native KiCad 10 LQFP Corner + Thermal Pad `auto-fanout` ===
        lqfp_seed = td / "lqfp_seed.kicad_pcb"
        lqfp_pcb = td / "lqfp.kicad_pcb"
        # Body rect: [8.0, 8.0, 15.0, 15.0] (7x7 mm LQFP body); corner gull-wing pins on W, N, E, S + central thermal pad EP + remote targets
        lqfp_seed.write_text('''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4")
          (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
          (net 0 "") (net 1 "IO_W1") (net 2 "IO_N1") (net 3 "IO_E1") (net 4 "IO_S1") (net 5 "GND")
          (gr_rect (start 0 0) (end 26 26) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "88888888-8888-4888-8888-888888888800"))
          (footprint "Fixture:LQFP" (layer "F.Cu") (at 11.5 11.5) (uuid "88888888-8888-4888-8888-888888888801") (property "Reference" "U1" (at 0 0) (layer "F.Fab"))
            (pad "1"  smd rect (at -3.95 -2.75) (size 1.2 0.3) (layers "F.Cu" "F.Mask") (net 1 "IO_W1") (uuid "88888888-8888-4888-8888-888888888811"))
            (pad "48" smd rect (at -2.75 -3.95) (size 0.3 1.2) (layers "F.Cu" "F.Mask") (net 2 "IO_N1") (uuid "88888888-8888-4888-8888-888888888812"))
            (pad "36" smd rect (at  3.95 -2.75) (size 1.2 0.3) (layers "F.Cu" "F.Mask") (net 3 "IO_E1") (uuid "88888888-8888-4888-8888-888888888813"))
            (pad "13" smd rect (at -2.75  3.95) (size 0.3 1.2) (layers "F.Cu" "F.Mask") (net 4 "IO_S1") (uuid "88888888-8888-4888-8888-888888888814"))
            (pad "49" smd rect (at  0.0   0.0)  (size 3.0 3.0) (layers "F.Cu" "F.Mask") (net 5 "GND")   (uuid "88888888-8888-4888-8888-888888888815"))
          )
          (footprint "Fixture:P1" (layer "B.Cu") (at 2.5 8.75)  (uuid "88888888-8888-4888-8888-888888888821") (property "Reference" "J1" (at 0 0) (layer "B.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "B.Cu" "B.Mask") (net 1 "IO_W1") (uuid "88888888-8888-4888-8888-888888888831")))
          (footprint "Fixture:P1" (layer "B.Cu") (at 8.75 2.5)  (uuid "88888888-8888-4888-8888-888888888822") (property "Reference" "J2" (at 0 0) (layer "B.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "B.Cu" "B.Mask") (net 2 "IO_N1") (uuid "88888888-8888-4888-8888-888888888832")))
          (footprint "Fixture:P1" (layer "B.Cu") (at 21.5 8.75) (uuid "88888888-8888-4888-8888-888888888823") (property "Reference" "J3" (at 0 0) (layer "B.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "B.Cu" "B.Mask") (net 3 "IO_E1") (uuid "88888888-8888-4888-8888-888888888833")))
          (footprint "Fixture:P1" (layer "B.Cu") (at 8.75 21.5) (uuid "88888888-8888-4888-8888-888888888824") (property "Reference" "J4" (at 0 0) (layer "B.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.6 0.6) (layers "B.Cu" "B.Mask") (net 4 "IO_S1") (uuid "88888888-8888-4888-8888-888888888834")))
        )''', encoding="utf-8")
        pcbnew.SaveBoard(str(lqfp_pcb), pcbnew.LoadBoard(str(lqfp_seed)))
        run_cli("layout_v38.py", "geometry", lqfp_pcb, "-o", sw / "lqfp_nat.json", env=env)
        run_cli("layout_v38.py", "review-template", sw / "lqfp_nat.json", "-o", sw / "lqfp_rev.json", env=env)
        lrev = json.loads((sw / "lqfp_rev.json").read_text())
        io_nets = ["IO_W1", "IO_N1", "IO_E1", "IO_S1"]
        lrev.update(
            geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="LQFP corner auto-fanout check", rules_source="spec",
            selected_nets=io_nets, routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
            rules={"grid_mm": 0.25, "track_width_mm": 0.2, "clearance_mm": 0.15, "edge_clearance_mm": 0.5,
                   "via_diameter_mm": 0.6, "via_drill_mm": 0.3, "min_annular_mm": 0.125, "min_drill_mm": 0.2,
                   "max_via_aspect_ratio": 8.0, "approved_via_palette_mm": [[0.6, 0.3]]},
            net_reviews={n: {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "ok"} for n in io_nets},
        )
        (sw / "lqfp_rev_ok.json").write_text(json.dumps(lrev, indent=2))
        run_cli("layout_v38.py", "prepare", sw / "lqfp_nat.json", sw / "lqfp_rev_ok.json", "-o", sw / "lqfp_model.json", env=env)
        (sw / "lqfp_fanout_req.json").write_text(json.dumps({
            "package": "QFP", "reviewed": True, "reviewer": "van-ngoc-lab", "rationale": "LQFP-48 corner gull-wing check",
            "ref": "U1", "body_rect_mm": [8.0, 8.0, 15.0, 15.0], "min_escape_mm": 0.8, "max_escape_mm": 2.0
        }, indent=2))
        run_cli("layout_rc3.py", "auto-fanout", sw / "lqfp_model.json", sw / "lqfp_fanout_req.json", "-o", sw / "lqfp_fanout_out.json", env=env)
        fout = json.loads((sw / "lqfp_fanout_out.json").read_text())
        print(f"[Native LQFP Corner Auto-Fanout] status={fout['status']} results={len(fout['results'])} all_escaped={all(x['status']=='ESCAPE_PREVIEW' for x in fout['results'])} skipped={fout['skipped_pins']}")
        assert fout["status"] == "FANOUT_PREVIEW_ONLY" and len(fout["results"]) == 4 and all(x["status"] == "ESCAPE_PREVIEW" for x in fout["results"]) and fout["skipped_pins"] == ["49"]

        # Edge Case Check on auto_fanout: via_allowed_layers=[] causes auto_fanout to crash instead of skipping or reporting clear message
        lrev_novia = copy.deepcopy(lrev); lrev_novia["via_allowed_layers"] = []
        (sw / "lqfp_rev_novia.json").write_text(json.dumps(lrev_novia, indent=2))
        run_cli("layout_v38.py", "prepare", sw / "lqfp_nat.json", sw / "lqfp_rev_novia.json", "-o", sw / "lqfp_model_novia.json", env=env)
        r_af_novia = run_cli("layout_rc3.py", "auto-fanout", sw / "lqfp_model_novia.json", sw / "lqfp_fanout_req.json", "-o", sw / "lqfp_fanout_novia.json", env=env, check=False)
        assert r_af_novia.returncode == 0, r_af_novia.stderr
        assert json.loads((sw / "lqfp_fanout_novia.json").read_text())["status"] == "NO_ELIGIBLE_PINS"

        # === TEST E: Real Native KiCad 10 4-Net Congested Board Order + Congestion Optimization (`layout_rc3.py optimize`) ===
        cong_seed = td / "cong4_seed.kicad_pcb"
        cong_pcb = td / "cong4.kicad_pcb"
        cong_seed.write_text('''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4")
          (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
          (net 0 "") (net 1 "LONG_BUS_1") (net 2 "SHORT_BLOCKER") (net 3 "LONG_BUS_2") (net 4 "CROSS_DIAG")
          (gr_rect (start 0 0) (end 20 12) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "99999999-9999-4999-8999-999999999900"))
          (footprint "Fixture:P1" (layer "F.Cu") (at 3 6)  (uuid "99999999-9999-4999-8999-999999999901") (property "Reference" "J1" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 1 "LONG_BUS_1") (uuid "99999999-9999-4999-9999-999999999911"))
            (pad "2" smd rect (at 0 -1.5) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 3 "LONG_BUS_2") (uuid "99999999-9999-4999-8999-999999999912")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 17 6) (uuid "99999999-9999-4999-8999-999999999902") (property "Reference" "J2" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 1 "LONG_BUS_1") (uuid "99999999-9999-4999-8999-999999999921"))
            (pad "2" smd rect (at 0 1.5) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 3 "LONG_BUS_2") (uuid "99999999-9999-4999-8999-999999999922")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 8 6)  (uuid "99999999-9999-4999-8999-999999999903") (property "Reference" "U1" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 2 "SHORT_BLOCKER") (uuid "99999999-9999-4999-8999-999999999931")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 12 6) (uuid "99999999-9999-4999-8999-999999999904") (property "Reference" "U2" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 2 "SHORT_BLOCKER") (uuid "99999999-9999-4999-8999-999999999941")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 6 2.5) (uuid "99999999-9999-4999-8999-999999999905") (property "Reference" "R1" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 4 "CROSS_DIAG") (uuid "99999999-9999-4999-8999-999999999951")))
          (footprint "Fixture:P1" (layer "F.Cu") (at 14 9.5) (uuid "99999999-9999-4999-8999-999999999906") (property "Reference" "R2" (at 0 0) (layer "F.Fab"))
            (pad "1" smd rect (at 0 0) (size 0.5 0.5) (layers "F.Cu" "F.Mask") (net 4 "CROSS_DIAG") (uuid "99999999-9999-4999-8999-999999999961")))
        )''', encoding="utf-8")
        pcbnew.SaveBoard(str(cong_pcb), pcbnew.LoadBoard(str(cong_seed)))
        run_cli("layout_v38.py", "geometry", cong_pcb, "-o", sw / "cong_nat.json", env=env)
        run_cli("layout_v38.py", "review-template", sw / "cong_nat.json", "-o", sw / "cong_rev.json", env=env)
        crev = json.loads((sw / "cong_rev.json").read_text())
        cnets = ["CROSS_DIAG", "LONG_BUS_2", "SHORT_BLOCKER", "LONG_BUS_1"]
        crev.update(
            geometry_reviewed=True, reviewer="van-ngoc-lab", rationale="4-net congestion native test", rules_source="spec",
            selected_nets=cnets, routing_layers=["F.Cu", "B.Cu"], via_allowed_layers=["F.Cu", "B.Cu"],
            rules=rev1["rules"],
            net_reviews={n: {"classification": "LOW_SPEED", "reviewer": "van-ngoc-lab", "rationale": "ok"} for n in cnets},
        )
        (sw / "cong_rev_ok.json").write_text(json.dumps(crev, indent=2))
        cong_model = sw / "cong_model.json"
        run_cli("layout_v38.py", "prepare", sw / "cong_nat.json", sw / "cong_rev_ok.json", "-o", cong_model, env=env)
        run_cli("layout_rc3.py", "optimize", cong_model, "--attempts", "4", "-o", sw / "cong_opt.json", env=env)
        copt = json.loads((sw / "cong_opt.json").read_text())
        for idx, att in enumerate(copt["attempts"]):
            print(f"[Congested Optimize Attempt {idx}] order={att['order']} pass={att['screen_pass']} metrics={att['metrics']}")
        best_order = [r["net"] for r in copt["best"]["candidate"]["routes"]]
        print(f"[Congested Optimize Best] status={copt['status']} best_order={best_order}")
        assert copt["status"] == "OPTIMIZED_PREVIEW" and copt["best"]["screen"] is not None

        run_cli("layout_rc3.py", "quality", cong_model, sw / "cong_opt.json", "-o", sw / "cong_quality.json", env=env)
        print("RC4 NATIVE QUALIFICATION COMPLETED")


if __name__ == "__main__":
    main()
