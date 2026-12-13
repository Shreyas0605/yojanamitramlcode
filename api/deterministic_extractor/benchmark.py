"""Run reproducible synthetic and 50-real-scheme benchmark suites."""
from __future__ import annotations
import gzip, json
from pathlib import Path
from . import config
from .attribute_extractor import map_condition
from .attribute_registry import load_existing
from .condition_detector import classify_kind, classify_sentence, extract_operator_value, split_atoms
from .text_processor import sentences

BASE=Path(__file__).resolve().parent

def _read_catalogue(path: Path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt",encoding="utf-8") as f:
        data=json.load(f)
    return {str(r.get("id")):r for r in data["schemes"]}

def run_benchmark(input_path: Path=config.DEFAULT_INPUT):
    records=_read_catalogue(input_path)
    existing=load_existing(config.ROOT)
    gold=json.loads((BASE/"catalogue_benchmark.json").read_text(encoding="utf-8"))
    errors=[]; attr_gold=attr_hits=0; class_hits=0; positive_gold=positive_pred=positive_hit=0
    for case in gold:
        record=records.get(str(case["scheme_id"]))
        if not record:
            errors.append({"scheme_id":case["scheme_id"],"error":"scheme missing from catalogue"}); continue
        spans=sentences(record.get("eligibility"))
        if not spans:
            errors.append({"scheme_id":case["scheme_id"],"error":"no eligibility sentence"}); continue
        text=spans[0][0]
        actual,reason=classify_sentence(text,"eligibility")
        class_hits += actual==case["classification"]
        gold_positive=case["classification"] in {"eligibility_condition","eligibility_condition_candidate"}
        predicted_positive=actual in {"eligibility_condition","eligibility_condition_candidate"}
        positive_gold+=gold_positive; positive_pred+=predicted_positive; positive_hit+=gold_positive and predicted_positive
        mapping=map_condition(text,existing)
        predicted={x.get("attribute_key") for x in [mapping,*mapping.get("additional_attributes",[])] if x.get("attribute_key")}
        expected=set(case.get("attributes",[])); attr_gold+=len(expected); attr_hits+=len(expected & predicted)
        if actual!=case["classification"] or not expected<=predicted:
            errors.append({"scheme_id":case["scheme_id"],"scheme_name":record.get("name"),
                "source_sentence":text,"expected_classification":case["classification"],
                "actual_classification":actual,"classification_reason":reason,
                "missing_attributes":sorted(expected-predicted),"predicted_attributes":sorted(predicted)})

    synthetic=json.loads((BASE/"benchmark_cases.json").read_text(encoding="utf-8"))
    numeric_total=numeric_hit=neg_total=neg_hit=logic_total=logic_hit=kind_total=kind_hit=0
    synthetic_attr_total=synthetic_attr_hit=0
    logic_ops={"AND","OR","unless","exception","conditional","mixed_connectors","either_or","neither_nor"}
    for case in synthetic:
        parsed=extract_operator_value(case["text"])
        if case.get("attribute"):
            candidate=map_condition(case["text"],existing)
            keys={x.get("attribute_key") for x in [candidate,*candidate.get("additional_attributes",[])] if x.get("attribute_key")}
            synthetic_attr_total+=1; synthetic_attr_hit+=case["attribute"] in keys
        # Exceptions that combine multiple thresholds are expected to remain unresolved.
        expected=(case.get("operator"),case.get("value"),case.get("negated",False))
        actual=(parsed["operator"],parsed["value"],parsed["negated"])
        numeric_total+=1; numeric_hit+=expected==actual
        neg_total+=1; neg_hit+=case.get("negated",False)==parsed["negated"]
        status,_=classify_sentence(case["text"],"eligibility")
        kind=classify_kind(case["text"],"eligibility",status)
        kind_total+=1; kind_hit+=kind==case.get("kind")
        op=split_atoms(case["text"])[1].get("op")
        if case.get("logic") in logic_ops or case.get("logic")=="not":
            logic_total+=1; logic_hit+=op==case["logic"]
    custom_cases=[
        ("A valid ITI certificate is required.","x_iti_certificate"),
        ("The applicant must hold a recognized ITI certificate.","x_iti_certificate"),
        ("The applicant is currently enrolled in vocational training.","x_enrolled_vocational_training"),
        ("The applicant has completed vocational training.","x_completed_vocational_training"),
        ("The applicant holds a vocational certificate.","x_vocational_certificate"),
        ("The applicant must lease agricultural land.","land_lease_status"),
        ("The applicant must own agricultural land.","owns_agricultural_land"),
    ]
    custom_hits=0
    for text,expected in custom_cases:
        m=map_condition(text,existing)
        keys={x.get("attribute_key") for x in [m,*m.get("additional_attributes",[])] if x.get("attribute_key")}
        custom_hits+=expected in keys
    dedup_pairs=[(0,1,True),(0,2,False),(2,3,False),(3,4,False),(5,6,False)]
    custom_keys=[]
    for text,_ in custom_cases:
        m=map_condition(text,existing); custom_keys.append(m.get("attribute_key"))
    dedup_hits=sum((custom_keys[a]==custom_keys[b])==same for a,b,same in dedup_pairs)
    return {"real_scheme_sample_count":len(gold),"real_scheme_classification_accuracy":class_hits/max(len(gold)-len([e for e in errors if "error" in e]),1),
        "real_scheme_attribute_recall":attr_hits/max(attr_gold,1),"manual_attribute_count":attr_gold,"manual_attributes_found":attr_hits,
        "condition_precision":positive_hit/max(positive_pred,1),"condition_recall":positive_hit/max(positive_gold,1),
        "synthetic_case_count":len(synthetic),"operator_value_negation_exact":numeric_hit/max(numeric_total,1),
        "synthetic_attribute_recall":synthetic_attr_hit/max(synthetic_attr_total,1),
        "custom_attribute_mapping_accuracy":custom_hits/max(len(custom_cases),1),
        "custom_attribute_dedup_accuracy":dedup_hits/max(len(dedup_pairs),1),
        "negation_accuracy":neg_hit/max(neg_total,1),"logic_accuracy":logic_hit/max(logic_total,1),
        "condition_kind_accuracy":kind_hit/max(kind_total,1),
        "logic_cases":logic_total,"errors":errors}

def main():
    result=run_benchmark()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["real_scheme_classification_accuracy"]<0.90 or result["real_scheme_attribute_recall"]<0.90 or result["condition_precision"]<0.90 or result["condition_recall"]<0.90 or result["operator_value_negation_exact"]<0.90 or result["condition_kind_accuracy"]<0.90 or result["synthetic_attribute_recall"]<0.90 or result["custom_attribute_mapping_accuracy"]<0.90 or result["custom_attribute_dedup_accuracy"]<0.90 or result["logic_accuracy"]<0.90:
        raise SystemExit("Benchmark quality gate failed (minimum 90% on each reported measure).")

if __name__=="__main__": main()\n