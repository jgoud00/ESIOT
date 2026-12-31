"""Build the screened, deduplicated Pump Guardian corpus from OpenAlex candidates + manual refs."""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "research" / "corpus"
RAW = CORPUS / "raw"

HARD = r"heat[- ]?pump|heat pumps|refrigerat|air[- ]condition|hvac|geothermal|blood pump|heart pump|ventricular|biomedical|vacuum pump|cryogenic|turbomolecular|ion pump|peristaltic|aquarium|aquaponic|hydroponic|aeroponic|fish tank|fish pond|fuel pump|fuel injection|injection pump|common[- ]rail|water jet|jet pump|fire pump|firefighting|pump[- ]?turbine|pumped storage|pump as turbine|charge pump|charge-pump|CMOS|phase[- ]locked|clock generator|oxygen evolution|electroly[sz]|lithium|battery|electric vehicle|traction|wind turbine|wave energy|tidal|nuclear|tokamak|rocket|spacecraft|satellite|aerospace|missile|implantable|prosthetic|drug delivery|dialysis|respirator|laser|optical|semiconductor|dishwasher|washing machine|inkjet|piezoelectric|magnetohydrodynamic|electrohydrodynamic|electroosmotic|syringe|infusion|artificial heart|left ventricular|oil well|oilfield|offshore|drilling|sucker[- ]rod|beam pump|rod pump|fracking|hydraulic fracturing|subsea|lng|marine|ship|vessel"
PUMP_EXCL = r"slurry|oil|petroleum|sewage|wastewater|power plant|cooling water|chiller|geothermal|mine|mining|chemical|refinery|distillation|liquid metal|molten|high[- ]voltage charge|diamond|wafer|photoresist"
DRIVE = r"\b(mppt|maximum power point|bldc|pmsm|brushless|photovoltaic|solar pv|standalone|grid[- ]connected|vector control|field[- ]oriented|direct torque|sliding mode|predictive control|fuzzy control|pi controller|converter|inverter|boost|zeta|sepic|cuk|multilevel|pwm|drive system|power converter|speed control|motor drive|pump drive|charge|energy harvesting|voltage[- ]lift)\b"
DRIVE_OK = r"fault|diagnos|monitor|protect|condition|iot|internet of things|edge|embedded|tinyml|machine learning|deep learning|neural|voltage|unbalance|dry|block|clog|cavitat|smart|wireless|gsm|lora|esp32|stm32|remote|alert|reliability|maintenance|failure"
PUMP_DESIGN = r"\b(cfd|computational fluid|orthogonal test|blade|volute|diffuser|guide vane|flow field|internal flow|turbulence|erosion|pressure pulsation|unsteady flow|hydraulic design|mixed[- ]flow|axial[- ]flow|tip clearance|surface roughness|seal clearance|balance hole|shroud|trimming|multi[- ]objective|response surface|finite element|stress|vortex pump|engine cooling|pump sump|inlet channel|reverse engineer|design|performance prediction|multi[- ]malfunction|saddle|hump|vibration transfer|unbalance-rubbing)\b"
PUMP_DESIGN_OK = r"fault|diagnos|monitor|protect|condition|cavitat|dry[- ]run|block|clog|current|voltage|electrical|machine learning|deep learning|neural|anomaly|predictive maintenance|health|leak|degradation|signal|smart sensor|iot|digital twin"
PUMP_REL = r"fault|diagnos|monitor|protect|condition|anomaly|predictive|health|failure|damage|wear|leak|cavitat|dry[- ]run|block|clog|jam|vibration|current signature|stator current|motor current|electric|voltage|unbalance|acoustic|noise|thermal|machine learning|deep learning|neural|\bai\b|edge|embedded|tinyml|iot|internet of things|smart|sensor|digital twin|simulat|model|hydraulic|performance|characteristic|efficiency|solar|irrigation|agricultur|farm|rural|water pumping|esp32|stm32|gsm|lora|can bus|canopen|alert|remote"
MOTOR_PAT = r"\b(induction motor|induction machine|electric motor|electrical machine|squirrel[- ]cage|squirrel cage|motor current|stator current|current signature|motor protection|motor fault|motor condition|motor diagnosis|motor failure|motor overload|supply voltage|voltage unbalance|voltage imbalance|voltage sag|voltage fluctuation|voltage variation|single[- ]phasing|single phasing|phase loss|phase failure)\b"
CURRENT = r"current signature|stator current|motor current|electrical signature|current[- ]based|current signal|current analysis|\bmcsa\b|current monitoring|current spectrum|current feature|stator[- ]current"
VOLT = r"voltage unbalance|voltage imbalance|voltage sag|voltage fluctuation|voltage variation|voltage quality|supply voltage|undervoltage|overvoltage|single[- ]phasing|single phasing|phase loss|phase failure|motor protection|overload|thermal protection|voltage[- ]current|current[- ]voltage|voltage effect|voltage source|equivalent circuit|load torque|load estimation|sensorless|thermal model|temperature estimation"
MOTOR_EXCL = r"\b(bldc|pmsm|permanent magnet synchronous|permanent-magnet synchronous|synchronous motor|synchronous reluctance|switched reluctance|servo motor|stepper|dc motor|brushless|inverter[- ]fed|pwm inverter|variable frequency drive|vsd|vfd|electric vehicle|traction|wind|railway|locomotive|aerospace|ship|marine|submarine|robot|drone|uav|bearing fault|broken rotor|broken bar|stator fault|stator winding|inter[- ]turn|eccentricity|demagnetization|demagnetisation|gearbox|gear fault)\b"
MOTOR_DRIVE = r"\b(mppt|maximum power point|photovoltaic|solar|converter topology|multilevel inverter|space vector|modulation|field[- ]oriented|direct torque control|sliding mode control|sensorless vector|speed control|fault[- ]tolerant control|active power filter|statcom|harmonic mitigation|grid integration|power quality improvement|compensation strategy|reactive power)\b"
EDGE_PAT = r"\b(tinyml|tiny ml|edge ai|edge[- ]ai|edge solution|edge device|edge computing|on[- ]device|microcontroller|micro-controller|stm32|esp32|arduino|raspberry pi|embedded|low[- ]power|lightweight|fpga|dsp)\b"
EDGE_EXCL = r"\b(irrigation|agriculture|agricultural|smart farm|soil|crop|greenhouse|water level|water quality|tank|rfid|gas leak|solar dc|microgrid|uav|multirotor|voiceprint|servo|federated|spiking|image|vision|speech|network intrusion|cybersecurity|intrusion detection|smartphone|wearable|electrocardi|eeg|emg|plant disease|traffic|autonomous driving|robot|drone|sign language|face recognition)\b"

# Manually confirmed out-of-scope rows from the automated pump shortlist.
PUMP_MANUAL_EXCLUDE = {
    "C2245": "inverter/drive design, not pump monitoring",
    "C3126": "CFD leak/balance-hole study, no fault/monitoring",
    "C4177": "renewable power-management/control",
    "C3565": "drive-motor efficiency comparison, not fault/voltage",
    "C4190": "weak-grid solar drive control",
    "C3568": "PV switched-reluctance drive modelling",
    "C2266": "PWM inverter energy control",
    "C2267": "wind/solar DFIG drive configuration",
    "C3166": "pump-station intake CFD",
    "C3170": "submersible tubular pump hydraulics",
    "C2470": "truck-crane plunger pump application",
    "C038": "solar drive power flow",
    "C2278": "solar pumping drive simulation",
    "C3580": "large-scale solar pumping model",
    "C2279": "VSI drive comparison",
    "C2281": "oilfield-style ESP sensorless control",
    "C2282": "wind-energy pumping control",
    "C2299": "PV fuzzy fault-tolerant control",
    "C2300": "frequency-controlled drive hydraulics",
    "C2688": "solar inverter open-circuit diagnosis",
    "C4222": "diode-bridge solar drive",
    "C2305": "off-grid hybrid pumping bond graph",
    "C2307": "standalone solar motor control",
    "C3199": "1D/3D pump-pipe CFD coupling",
    "C4225": "semiconductor diode charge/pulse characterization",
    "C2309": "PV pumping control/experiment",
    "C3207": "impeller CFD slip factor",
    "C3595": "heating-system variable-speed pump energy estimation",
    "C4232": "axial-flow cavitation CFD under VFD",
    "C3599": "solar hydraulic-actuator simulation",
    "C3753": "solar irrigation control prototype",
    "C086": "solar mobile pump prototype",
    "C2330": "wind pumping",
    "C2333": "FCS-MPC converter control for PV pumping",
    "C3227": "splitter-blade CFD design",
    "C2353": "solar pump cost/feasibility",
    "C3617": "wind-energy irrigation pumping",
    "C3624": "energy-efficiency optimal control",
    "C3627": "tooth-harmonic drive dynamics",
    "C4263": "zeta-converter MPPT drive",
    "C117": "turbine energy-recovery IoT",
    "C057": "smart-agriculture education demo",
    "C3211": "pump serial/parallel digital-twin optimization",
    "C681": "water-supply station energy/water-hammer optimization",
    "C2512": "injection-molding hydraulic pump",
    "C2508": "fracturing-pump bearing mechanics",
    "C663": "five-cylinder reciprocating pump digital twin",
    "C2958": "pumping-system life-cycle cost",
    "C3591": "submersible motor bench tests (oilfield-style)",
    "C611": "water-supply pump-station scheduling",
    "C1136": "PV motor drive with reduced sensors",
    "C2456": "dry vacuum pump (excluded application)",
    "C4249": "CMOS charge pump",
    "C4287": "high-voltage charge pump",
    "C4297": "high-voltage charge pump",
    "C4302": "charge pump architecture",
    "C4332": "charge-pump PLL",
    "C4309": "electrocatalysis oxygen evolution",
    "C4177": "renewable power-management control",
    "C604": "water-distribution digital twin (background only)",
    "C3122": "pump-group efficiency/power model (background only)",
    # second-pass out-of-scope rows from electrical/iot buckets
    "C3487": "sewerage pumping-station maintenance management",
    "C3526": "water-utility maintenance management",
    "C3263": "reactor coolant pump four-quadrant hydraulics",
    "C690": "axial-flow digital-twin flow reconstruction (non-farm)",
    "C3282": "airport chilled-water pump control",
    "C2376": "PV-induction off-grid pumping system model (drive focus)",
    "C3347": "impeller eccentricity CFD hydrodynamics",
    "C4197": "coolant-heating cold-start application",
    "C3626": "downhole submersible motor transient",
    "C3650": "wind pumping STATCOM control",
    "C3573": "rural Ecuador pumping energy alternative (background only)",
    "C3319": "viscous-fluid pump hydraulics",
    "C2247": "oilfield electric submersible pump model",
    "C3635": "PV/DFIG hybrid energy management",
    "C1071": "HC-SR04 water-level pump controller",
    "C2368": "renewable hybrid energy management",
    "C034": "fertigation apparatus",
    "C043": "irrigation pumping-station flow optimization",
    "C144": "storage-tank plant-watering prototype",
    "C4334": "PV vector-controlled motor drive interface",
    "C667": "gerotor web digital twin",
    "C148": "solar pumping practice survey",
    "C3576": "six-phase sensorless motor drive",
}
EDGE_MANUAL_EXCLUDE = {
    "C1348": "embedded fault-tolerant control, not diagnosis",
    "C1375": "inverter IGBT open-circuit FPGA diagnosis",
    "C990": "farmer gadget/RFID, not pump condition",
    "C506": "inter-turn short-circuit lightweight CNN (motor winding, not pump)",
    "C2524": "generic lightweight multi-fault framework (no pump/edge deployment)",
    "C4027": "EfficientNetV2 sensor-fusion (vision architecture, not edge MCU)",
}
MOTOR_MANUAL_EXCLUDE = {"C2114": "BLDC stator fault"}

MANUAL_CIDS = {
    "C1549": "Kirar 2023 (user-cited; journal publisher not on automated whitelist)",
    "C380": "embedded motor CNN diagnosis (missed by theme order)",
    "C397": "edge CNN motor diagnosis (missed by theme order)",
    "C2913": "highly cited ML pump fault-prediction (oil/gas dataset; methods transferable)",
}
MANUAL_THEME_OVERRIDE = {"C380": "edge_embedded", "C397": "edge_embedded", "C2913": "pump_fault_monitoring"}


def has(p: str, s: str) -> bool:
    return bool(re.search(p, s, re.I))


def text(r: dict) -> str:
    return r["title"] + " " + r.get("abstract", "")


def select_theme(r: dict) -> tuple[str | None, str]:
    t, a = r["title"], text(r)
    cid = r["cid"]
    if has(HARD, t):
        return None, "excluded_application"
    if has(PUMP_PAT, t) and not has(PUMP_EXCL, t):
        if cid in PUMP_MANUAL_EXCLUDE:
            return None, "excluded_out_of_scope: " + PUMP_MANUAL_EXCLUDE[cid]
        if has(DRIVE, t) and not has(DRIVE_OK, t):
            return None, "excluded_drive_or_pv_control"
        if has(PUMP_DESIGN, t) and not has(PUMP_DESIGN_OK, t):
            return None, "excluded_pure_cfd_design"
        if not has(PUMP_REL, t):
            return None, "excluded_not_pump_monitoring_or_model"
        if has(r"fault|diagnos|detect|condition|monitor|protect|anomaly|predictive|health|failure|damage|wear|leak|block|clog|dry|cavitat|crack|machine learning|deep learning|neural|vibration|current|acoustic|thermal|review|survey", t):
            return "pump_fault_monitoring", "included_pump_fault_monitoring"
        if has(r"voltage|unbalance|electric|electrical|power|efficiency|characteristic|model|simulat|hydraulic|affinity|performance", t):
            return "pump_electrical_modeling", "included_pump_electrical_modeling"
        return "pump_iot_farm", "included_pump_iot_farm"
    if has(MOTOR_PAT, t):
        if cid in MOTOR_MANUAL_EXCLUDE:
            return None, "excluded_motor_out_of_scope"
        if has(MOTOR_EXCL, t) and not (has(CURRENT, t) or has(VOLT, t)):
            return None, "excluded_other_motor_fault_type"
        if has(MOTOR_DRIVE, t) and not has(r"fault|diagnos|protect|unbalance|voltage sag|voltage fluctuation|current signature|condition monitoring|overload|single phasing", t):
            return None, "excluded_drive_or_pv_control"
        if not (has(CURRENT, t) or has(VOLT, t)):
            return None, "excluded_motor_not_current_voltage"
        if not has(r"fault|diagnos|condition|monitor|protect|unbalance|sag|fluctuation|variation|signature|overload|single[- ]phasing|phase loss|failure|characteristic|model|estimation|thermal|load|current|voltage|review|survey|stator|rotor", t):
            return None, "excluded_motor_not_monitoring"
        if has(VOLT, t) and not has(CURRENT, t) and has(r"voltage|unbalance|sag|protect|overload|thermal|phase|supply|load|circuit|model|estimation", t):
            return "motor_voltage_protection", "included_motor_voltage_protection"
        return "motor_mcsa_ml", "included_motor_mcsa_ml"
    if has(EDGE_PAT, t):
        if cid in EDGE_MANUAL_EXCLUDE:
            return None, "excluded_edge_out_of_scope: " + EDGE_MANUAL_EXCLUDE[cid]
        if has(EDGE_EXCL, t):
            return None, "excluded_edge_wrong_application"
        if not has(r"\b(fault|diagnos|condition monitoring|predictive maintenance|anomaly|health|motor|pump|bearing|rotating|industrial|machinery)\b", a):
            return None, "excluded_edge_not_machinery"
        if not has(r"\b(fault|diagnos|condition|monitor|anomaly|predictive|motor|pump|machinery|equipment|bearing|rotating)\b", t):
            return None, "excluded_edge_not_diagnosis"
        return "edge_embedded", "included_edge_embedded"
    return None, "excluded_not_pump_motor_or_edge"


PUMP_PAT = r"\b(pump|pumping|impeller|submersible|centrifugal|cavitat\w*|dry[- ]run)\b"


def manual_theme(row: dict) -> tuple[str, str]:
    t = row["title"]
    a = row.get("abstract", "")
    s = t + " " + a
    if has(r"pump|pumping|irrigation|impeller|cavitat", s):
        if has(r"fault|diagnos|dry|block|cavitat|monitor|protect|anomaly|health|predictive", s) or "Tsvetkov" in row.get("authors", ""):
            return "pump_fault_monitoring", "manual_supplement_user_or_key_paper"
        return "pump_electrical_modeling", "manual_supplement"
    if has(r"motor|induction|voltage|stator|unbalance|single[- ]phasing|phase", s):
        return ("motor_voltage_protection" if has(r"voltage|unbalance|phasing|protect", s) else "motor_mcsa_ml"), "manual_supplement"
    return "edge_embedded", "manual_supplement"


def main() -> None:
    rows = list(csv.DictReader((CORPUS / "candidates_all.csv").open(encoding="utf-8")))
    manual = [json.loads(line) for line in (RAW / "manual_refs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    log = []
    included: list[dict] = []
    for r in rows:
        cid = r["cid"]
        if r["whitelisted"] != "True" or r["has_doi"] != "True" or r["has_abstract"] != "True":
            if cid in MANUAL_CIDS:
                pass
            else:
                if r["whitelisted"] != "True":
                    reason = "excluded_not_whitelisted"
                elif r["has_doi"] != "True":
                    reason = "excluded_no_doi"
                else:
                    reason = "excluded_no_abstract"
                log.append({"cid": cid, "doi": r["doi"], "title": r["title"], "year": r["year"], "query": r["primary_query"], "decision": "exclude", "reason": reason, "theme": ""})
                continue
        if cid in MANUAL_CIDS:
            theme, _ = manual_theme(r)
            if cid in MANUAL_THEME_OVERRIDE:
                theme = MANUAL_THEME_OVERRIDE[cid]
            reason = "manual_supplement_user_cited" if cid == "C1549" else "manual_supplement_curated_override"
        else:
            theme, reason = select_theme(r)
        if theme:
            r = dict(r)
            r["theme"] = theme
            r["decision_reason"] = reason
            r["manual_cited"] = cid in MANUAL_CIDS
            included.append(r)
            log.append({"cid": cid, "doi": r["doi"], "title": r["title"], "year": r["year"], "query": r["primary_query"], "decision": "include", "reason": reason, "theme": theme})
        else:
            log.append({"cid": cid, "doi": r["doi"], "title": r["title"], "year": r["year"], "query": r["primary_query"], "decision": "exclude", "reason": reason, "theme": ""})

    by_doi = {r["doi"].lower(): r for r in included}
    manual_rows = []
    for i, m in enumerate(manual, 1):
        doi = m["doi"].lower()
        if doi in by_doi:
            by_doi[doi]["manual_cited"] = True
            log.append({"cid": f"M{i:03d}", "doi": m["doi"], "title": m["title"], "year": m["year"], "query": "manual", "decision": "merged", "reason": "duplicate_of_selected_openalex_record", "theme": by_doi[doi]["theme"]})
            continue
        theme, reason = manual_theme(m)
        row = {
            "openalex_id": "", "doi": m["doi"], "title": m["title"], "abstract": m.get("abstract", ""),
            "year": m["year"], "publication_date": m.get("publication_date", ""), "type": m.get("type", ""),
            "venue": m.get("venue", ""), "publisher": m.get("publisher", ""), "publisher_short": m.get("publisher", "") or m.get("venue", ""),
            "authors": m.get("authors", ""), "author_count": len([a for a in m.get("authors", "").split(";") if a.strip()]),
            "cited_by_count": m.get("cited_by_count", 0), "is_oa": False, "oa_url": "", "pdf_url": "", "landing_url": "",
            "whitelisted": True, "has_doi": True, "has_abstract": bool(m.get("abstract")),
            "primary_query": "manual_supplement", "query_slugs": "manual", "n_queries": 0, "cid": f"M{i:03d}",
            "theme": theme, "decision_reason": reason, "manual_cited": True,
        }
        manual_rows.append(row)
        log.append({"cid": f"M{i:03d}", "doi": m["doi"], "title": m["title"], "year": m["year"], "query": "manual", "decision": "include", "reason": reason, "theme": theme})
    included.extend(manual_rows)

    # Deduplicate by DOI, then assign stable IDs grouped by theme/year.
    seen = set()
    final = []
    for r in included:
        d = (r.get("doi") or "").lower()
        key = d or r.get("title", "").lower()
        if key in seen:
            continue
        seen.add(key)
        final.append(r)
    order = {"pump_fault_monitoring": 0, "pump_electrical_modeling": 1, "pump_iot_farm": 2, "motor_voltage_protection": 3, "motor_mcsa_ml": 4, "edge_embedded": 5}
    final.sort(key=lambda r: (order.get(r["theme"], 9), -(int(r["year"]) if str(r["year"]).isdigit() else 0), -int(r.get("cited_by_count") or 0), r["title"].lower()))
    for i, r in enumerate(final, 1):
        r["pid"] = f"P{i:03d}"

    fields = ["pid", "cid", "doi", "title", "abstract", "year", "publication_date", "type", "venue", "publisher", "publisher_short", "authors", "author_count", "cited_by_count", "is_oa", "oa_url", "pdf_url", "landing_url", "theme", "decision_reason", "manual_cited", "primary_query", "query_slugs", "n_queries", "openalex_id"]
    with (CORPUS / "papers.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in final:
            w.writerow({k: r.get(k, "") for k in fields})
    with (CORPUS / "papers.jsonl").open("w", encoding="utf-8") as fh:
        for r in final:
            fh.write(json.dumps({k: r.get(k, "") for k in fields}, ensure_ascii=False) + "\n")
    with (CORPUS / "screening_log.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["cid", "doi", "title", "year", "query", "decision", "reason", "theme"])
        w.writeheader()
        w.writerows(log)

    # BibTeX with ASCII-safe citation keys P001 etc.
    def bib_escape(s: str) -> str:
        return str(s).replace("{", "\\{").replace("}", "\\}").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_")
    with (CORPUS / "references.bib").open("w", encoding="utf-8") as fh:
        for r in final:
            first = (r.get("authors") or "Unknown").split(";")[0].strip().split()[-1] if r.get("authors") else "Unknown"
            first = re.sub(r"[^A-Za-z]", "", first) or "Unknown"
            key = f"{first}{r['year']}_{r['pid']}"
            typ = "article" if r.get("type") == "article" else "inproceedings"
            fh.write(f"@{typ}{{{key},\n  title = {{{bib_escape(r['title'])}}},\n  author = {{{bib_escape(r.get('authors', ''))}}},\n  journal = {{{bib_escape(r.get('venue', ''))}}},\n  year = {{{r.get('year', '')}}},\n  doi = {{{r.get('doi', '')}}},\n  note = {{Pump Guardian corpus {r['pid']}; theme: {r['theme']}}}\n}}\n\n")

    stats = {
        "candidates_total": len(rows),
        "manual_supplement_rows": len(manual),
        "corpus_total": len(final),
        "by_theme": dict(Counter(r["theme"] for r in final)),
        "by_year": dict(sorted(Counter(str(r["year"]) for r in final).items())),
        "with_abstract": sum(1 for r in final if r.get("has_abstract") or r.get("abstract")),
        "manual_cited_records": sum(1 for r in final if r.get("manual_cited")),
        "screening_decisions": dict(Counter(x["decision"] for x in log)),
        "screening_reasons": dict(Counter(x["reason"].split(":")[0] for x in log)),
    }
    stats = {k: ({str(kk): vv for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in stats.items()}
    (CORPUS / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
