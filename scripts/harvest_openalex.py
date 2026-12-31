"""Harvest candidate papers for the Edge-AI Pump Guardian literature review.

OpenAlex REST API, title/abstract search, 2000-2026, peer-reviewed types only.
Raw responses are cached per query; re-running resumes/skips cached queries.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "research" / "corpus" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

QUERIES = [
    # pump fault detection / diagnosis
    ("pump_fault_ml", "pump fault detection machine learning", 200),
    ("pump_fault_ai", "pump fault diagnosis artificial intelligence", 200),
    ("pump_fault_diagnosis", "centrifugal pump fault diagnosis", 200),
    ("pump_current_signature", "water pump fault diagnosis motor current signature", 200),
    ("submersible_pump_fault", "submersible pump fault detection diagnosis", 200),
    ("pump_dry_run", "pump dry running detection protection", 200),
    ("pump_cavitation", "pump cavitation detection diagnosis", 200),
    ("pump_blockage", "pump blockage detection blocked impeller clogging", 200),
    ("pump_impeller_fault", "pump impeller fault diagnosis", 200),
    ("pump_bearing_fault", "pump bearing fault diagnosis", 200),
    ("pump_seal_leak", "pump seal leakage fault detection", 200),
    ("pump_predictive_maintenance", "pump predictive maintenance condition monitoring", 200),
    ("centrifugal_pump_condition", "centrifugal pump condition monitoring vibration current", 200),
    ("positive_displacement_pump", "positive displacement pump fault diagnosis", 200),
    ("pump_health_monitoring", "pump health monitoring edge artificial intelligence", 200),
    # agricultural / irrigation / solar pumps
    ("smart_irrigation_pump", "smart irrigation pump monitoring system", 200),
    ("agriculture_pump_monitoring", "agricultural water pump monitoring system", 200),
    ("solar_pump_fault", "solar water pump fault detection diagnosis", 200),
    ("solar_pumping_monitoring", "photovoltaic water pumping system monitoring fault", 200),
    ("low_cost_pump_protection", "low cost pump protection controller dry run", 200),
    ("pump_voltage_protection", "pump protection overvoltage undervoltage dry running", 200),
    ("motor_protection_relay", "motor protection relay voltage fluctuation", 200),
    ("irrigation_energy_iot", "smart irrigation energy monitoring pump IoT", 200),
    ("rural_voltage_quality", "rural agricultural supply voltage quality irrigation pump", 200),
    # motor current signature / voltage effects
    ("mcsa_review", "motor current signature analysis fault diagnosis review", 200),
    ("mcsa_induction", "stator current signature analysis induction motor fault diagnosis", 200),
    ("supply_voltage_motor", "supply voltage variation induction motor current performance", 200),
    ("voltage_unbalance_motor", "voltage unbalance induction motor performance fault", 200),
    ("voltage_sag_motor", "voltage sag induction motor behavior", 200),
    ("voltage_fluctuation_pump", "voltage fluctuation pump performance", 200),
    ("electrical_signature_analysis", "electrical signature analysis motor fault diagnosis", 200),
    ("sensorless_load_monitoring", "sensorless load monitoring induction motor current", 200),
    ("nonintrusive_load_monitoring", "non-intrusive load monitoring motor fault detection", 200),
    ("motor_current_voltage_ml", "motor current voltage machine learning fault classification", 200),
    ("induction_motor_voltage_current", "induction motor voltage current characteristic modeling", 200),
    ("inverter_fed_motor_fault", "inverter fed induction motor fault diagnosis", 200),
    # ML / DL / edge AI
    ("deep_learning_rotating_fault", "deep learning fault diagnosis rotating machinery review", 200),
    ("cnn_motor_fault", "convolutional neural network motor fault diagnosis", 200),
    ("lstm_motor_fault", "LSTM motor fault diagnosis", 200),
    ("transfer_learning_motor", "transfer learning motor fault diagnosis", 200),
    ("explainable_fault_diagnosis", "explainable artificial intelligence fault diagnosis motor", 200),
    ("tinyml_motor", "TinyML motor fault diagnosis edge", 200),
    ("edge_ai_motor", "edge AI motor condition monitoring embedded", 200),
    ("microcontroller_fault_detection", "microcontroller embedded machine learning fault detection motor", 200),
    ("stm32_motor_monitoring", "STM32 motor fault detection monitoring", 200),
    ("esp32_pump_monitoring", "ESP32 pump monitoring IoT", 200),
    ("iot_pump_monitoring", "IoT water pump monitoring system", 200),
    ("anomaly_detection_time_series", "anomaly detection time series industrial sensors machine learning", 200),
    ("unsupervised_pump", "unsupervised anomaly detection pump motor", 200),
    ("digital_twin_pump", "digital twin pump monitoring", 200),
    ("physics_informed_motor", "physics informed machine learning motor fault diagnosis", 200),
    # pump modeling / simulation / hydraulics
    ("pump_simulation", "centrifugal pump simulation model MATLAB Simulink", 200),
    ("pump_hydraulic_model", "pump hydraulic model performance curve simulation", 200),
    ("pump_affinity_laws", "affinity laws pump speed flow head", 200),
    ("pump_test_rig", "pump test rig experimental fault diagnosis", 200),
    ("motor_pump_model", "induction motor pump system model simulation", 200),
    ("pump_degradation", "pump performance degradation wear monitoring", 200),
    # communication / embedded system
    ("can_sensor_node", "CAN bus sensor node industrial monitoring", 200),
    ("esp32_can_bus", "ESP32 CAN bus monitoring system", 200),
    ("lora_irrigation", "LoRa wireless irrigation pump monitoring", 200),
    ("gsm_pump_alert", "GSM IoT pump fault alert system", 200),
    # targeted second wave (missing intersections)
    ("voltage_unbalance_derating", "voltage unbalance induction motor current derating", 100),
    ("voltage_current_characteristic", "voltage variation induction motor current characteristics", 100),
    ("voltage_compensation_fault", "voltage compensation fault diagnosis motor current", 100),
    ("voltage_fluctuation_water_pump", "supply voltage fluctuation water pump performance", 100),
    ("single_phasing_protection", "single phasing phase loss motor protection relay", 100),
    ("dry_run_current", "pump dry run detection current signal", 100),
    ("blockage_current", "pump blockage clogging detection motor current", 100),
    ("cavitation_current", "pump cavitation detection motor current signature", 100),
    ("pump_voltage_current_fault", "pump fault diagnosis voltage current machine learning", 100),
    ("tinyml_pump", "TinyML microcontroller pump fault detection", 100),
    ("stm32_pump_fault", "STM32 microcontroller pump fault diagnosis protection", 100),
    ("esp32_pump_control", "ESP32 water pump control monitoring dry run", 100),
    ("can_irrigation", "CAN bus agricultural irrigation pump controller", 100),
    ("irrigation_pump_fault", "irrigation pump fault detection diagnosis", 100),
    ("submersible_pump_protection", "submersible pump protection dry running voltage", 100),
    ("pump_current_ratio", "pump current ratio voltage normalized fault", 100),
    ("partial_blockage_pump", "centrifugal pump partial blockage clogging detection", 100),
    ("impeller_clogging", "pump impeller clogging blockage condition monitoring", 100),
    ("dry_running_signature", "dry running detection motor current signature", 100),
    ("power_quality_irrigation", "power quality rural agricultural irrigation pump voltage", 100),
    ("operating_point_monitoring", "pump operating point estimation current voltage sensorless", 100),
    ("motor_protection_voltage", "induction motor protection undervoltage overvoltage unbalance", 100),
    ("motor_current_load", "motor current load torque estimation voltage", 100),
    ("pump_system_curve", "centrifugal pump system curve static head load torque", 100),
    ("pump_affinity_law", "affinity laws centrifugal pump speed flow head power", 100),
    ("pump_fault_simulation", "pump fault simulation model synthetic data", 100),
    ("pump_benchmark_dataset", "pump fault diagnosis benchmark dataset", 100),
    ("edge_anomaly_motor", "edge anomaly detection motor current embedded", 100),
    ("tinyml_anomaly", "TinyML anomaly detection industrial sensor", 100),
    ("esp32_edge_ai", "ESP32 edge AI condition monitoring", 100),
    ("low_cost_vibration", "low cost vibration current sensor pump monitoring", 100),
]

SELECT = ",".join([
    "id", "doi", "title", "display_name", "publication_year", "publication_date",
    "type", "cited_by_count", "primary_location", "authorships",
    "abstract_inverted_index", "open_access", "language", "is_retracted",
    "referenced_works_count", "keywords",
])


def fetch(query: str, per_page: int) -> dict:
    params = {
        "filter": (
            f"title_and_abstract.search:{query},"
            "from_publication_date:2000-01-01,"
            "to_publication_date:2026-12-31,"
            "type:article|conference-paper|review,"
            "is_retracted:false"
        ),
        "per-page": str(per_page),
        "select": SELECT,
        "mailto": "esdi.research@example.org",
    }
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ESDI-Pump-Research/1.0 (mailto:esdi.research@example.org)"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise


def main() -> int:
    all_records = {}
    log = []
    for slug, query, per_page in QUERIES:
        out = RAW / f"openalex_{slug}.json"
        if out.exists():
            payload = json.loads(out.read_text(encoding="utf-8"))
            status = "cached"
        else:
            try:
                payload = fetch(query, per_page)
                out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                status = "ok"
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:300]
                status = f"HTTP {exc.code}: {body}"
                print(f"[{slug}] {status}", flush=True)
                log.append({"slug": slug, "query": query, "requested": per_page, "status": status})
                if exc.code in (401, 403, 429):
                    time.sleep(3.0)
                continue
            except Exception as exc:
                status = f"ERROR: {exc}"
                print(f"[{slug}] {status}", flush=True)
                log.append({"slug": slug, "query": query, "requested": per_page, "status": status})
                continue
        results = payload.get("results", [])
        for rank, rec in enumerate(results):
            rid = rec.get("id", "")
            if rid not in all_records:
                rec["_harvest"] = [{"query_slug": slug, "query": query, "rank": rank}]
                all_records[rid] = rec
            else:
                all_records[rid]["_harvest"].append({"query_slug": slug, "query": query, "rank": rank})
        n = len(results)
        log.append({"slug": slug, "query": query, "requested": per_page, "returned": n,
                    "total_available": payload.get("meta", {}).get("count"), "status": status})
        print(f"[{slug}] {status}: {n} results (total {payload.get('meta', {}).get('count')})", flush=True)
        if status != "cached":
            time.sleep(0.25)

    combined = RAW / "openalex_candidates.jsonl"
    with combined.open("w", encoding="utf-8") as fh:
        for rec in all_records.values():
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    (RAW / "openalex_harvest_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(f"Unique candidates: {len(all_records)} -> {combined}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
