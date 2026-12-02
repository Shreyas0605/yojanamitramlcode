"""Resumable, deterministic full-catalogue processor."""
from __future__ import annotations
import argparse, gzip, hashlib, json, os, re, sys, time, traceback
from pathlib import Path
from typing import Iterator

from . import config
from .attribute_extractor import map_condition
from .attribute_registry import load_existing, CUSTOM
from .completeness_checker import examine_record
from .condition_detector import classify_kind, classify_sentence, extract_operator_value, split_atoms
from .text_processor import clean_text, sentences
from .validator import validate_condition

def sha256_file(p: Path):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

class CatalogueError(RuntimeError): pass

def _decode_root_array(path: Path, key: str) -> Iterator[dict]:
    """Incrementally decode one named top-level array from the root JSON object."""
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path,"rt",encoding="utf-8") as f:
        buf=""; pos=0; found=False; eof=False; decoder=json.JSONDecoder()
        while not found and not eof:
            chunk=f.read(65536)
            if not chunk: eof=True
            # Retain only a small overlap while scanning past preceding arrays.
            buf=(buf[-256:] if key not in {"schemes"} else buf)+chunk
            match=re.search(r'"'+re.escape(key)+r'"\s*:\s*\[',buf)
            if match:
                pos=match.end(); found=True
            elif key!="schemes": buf=buf[-256:]
        if not found: raise CatalogueError(f"Root JSON does not contain a top-level {key!r} array")
        while True:
            while True:
                while pos<len(buf) and (buf[pos].isspace() or buf[pos]==","): pos+=1
                if pos<len(buf): break
                chunk=f.read(65536)
                if not chunk: raise CatalogueError("Unexpected EOF in schemes array")
                buf=buf[pos:]+chunk; pos=0
            if buf[pos]=="]": return
            try:
                obj,end=decoder.raw_decode(buf,pos)
            except json.JSONDecodeError:
                chunk=f.read(65536)
                if not chunk: raise CatalogueError("Malformed scheme JSON near array offset")
                # Preserve a bounded suffix if a long record crosses chunks.
                if pos>0: buf=buf[pos:]+chunk; pos=0
                else: buf+=chunk
                continue
            if not isinstance(obj,dict): raise CatalogueError("Every scheme record must be an object")
            yield obj
            pos=end
            if pos>1_000_000:
                buf=buf[pos:]; pos=0

def _decode_schemes(path: Path) -> Iterator[dict]:
    """Incrementally decode the root `schemes` array."""
    yield from _decode_root_array(path,"schemes")

def _load_legacy_condition_index(path: Path):
    """Read legacy catalogue rules for comparison only; never writes them back."""
    by_scheme={}; unassigned=[]
    for row in _decode_root_array(path,"conditions"):
        sid=row.get("scheme_id")
        item={"legacy_condition_id":row.get("id"),"scheme_id":sid,"field":row.get("field"),
            "operator":row.get("operator"),"value":row.get("value"),
            "condition_type":row.get("condition_type"),"confidence":row.get("confidence"),
            "source_fragment":row.get("source_fragment"),"source":row.get("source"),
            "is_ambiguous":row.get("is_ambiguous"),"notes":row.get("notes")}
        if sid is None: unassigned.append(item)
        else: by_scheme.setdefault(str(sid),[]).append(item)
    return {"by_scheme":by_scheme,"unassigned":unassigned,"total":sum(map(len,by_scheme.values()))+len(unassigned)}

def count_catalogue(path: Path) -> int:
    return sum(1 for _ in _decode_schemes(path))

def _norm_dup(text):
    return re.sub(r"[^a-z0-9]+"," ",text.lower()).strip()

def extract_scheme(record: dict, existing_attrs: dict, legacy_conditions=()):
    sid=record.get("id")
    if sid is None: raise ValueError("scheme record lacks id")
    sid=str(sid); name=record.get("name") or f"Scheme {sid}"
    examined=examine_record(record,config.SOURCE_FIELDS)
    structured_snapshot={k:record.get(k) for k in config.STRUCTURED_RULE_FIELDS if record.get(k) is not None}
    conditions=[]; unresolved=[]; seen={}; used_standard=set(); used_custom=set(); dup_count=0
    for row in examined:
        status=row["classification"]
        if status not in {"eligibility_condition","eligibility_condition_candidate","exclusion","exception","priority_condition","ambiguous_requiring_review"}:
            continue
        source=row["source_sentence"]
        norm=_norm_dup(source)
        if norm in seen:
            row["classification"]="duplicate_statement"; row["extraction_status"]="duplicate_statement"; row["duplicate_of"]=seen[norm]; dup_count+=1
            continue
        initial_status,reason=classify_sentence(source,row["source_field"])
        atoms,logic=split_atoms(source)
        # If the conservative splitter cannot safely scope a conjunction, keep the intact source sentence.
        if logic.get("review_required") and logic.get("op") in {"mixed_connectors","unknown"}:
            atoms=[source]
        for atom_index,atom in enumerate(atoms):
            mapping=map_condition(atom,existing_attrs)
            parsed=extract_operator_value(atom)
            kind=classify_kind(atom,row["source_field"],status)
            logic_id=f"{sid}:{row['source_field']}:{row['sentence_index']}"
            review=(status=="ambiguous_requiring_review" or logic.get("review_required") or
                    not mapping.get("attribute_key") or mapping.get("status")=="unmapped_needs_review" or
                    any(not x.get("attribute_key") or x.get("status") in {"unmapped_needs_review","proposed_pending_review"} for x in mapping.get("additional_attributes",[])) or
                    parsed["confidence"]=="none" and any(k in atom.lower() for k in ("age","income","percent","acre","years")))
            condition_id=hashlib.sha256(f"{sid}|{row['source_field']}|{row['source_start']}|{atom_index}|{_norm_dup(atom)}".encode()).hexdigest()[:20]
            c={"condition_id":condition_id,"scheme_id":record.get("id"),"scheme_name":name,
                "source_field":row["source_field"],"source_sentence":source,
                "source_sentence_index":row["sentence_index"],"source_char_start":row["source_start"],
                "source_char_end":row["source_end"],"condition_text":atom,"kind":kind,
                "attribute_mapping":mapping,"operator":parsed["operator"],"value":parsed["value"],
                "source_classification":status,"unit":parsed["unit"],"period":parsed.get("period"),
                "negated":parsed["negated"],"exception_text":_exception_text(source),
                "logic_group":{"id":logic_id,"expression":logic,"atom_index":atom_index,"atom_count":len(atoms)},
                "extraction_method":"deterministic_regex_phrase_logic_v1",
                "confidence":_confidence(status,mapping,parsed,logic),
                "status":"custom_attribute_proposal_pending_review" if any(x.get("status")=="proposed_pending_review" for x in [mapping,*mapping.get("additional_attributes",[])]) else "condition_needs_human_review" if review else "deterministic_candidate",
                "review_required":bool(review)}
            val_errors=validate_condition(c)
            if val_errors:
                c["status"]="invalid_needs_review"; c["review_required"]=True
                c["validation_errors"]=val_errors
            conditions.append(c)
            for mapped_attr in [mapping, *mapping.get("additional_attributes",[])]:
                key=mapped_attr.get("attribute_key")
                status=(existing_attrs.get(key) or {}).get("status") if key else None
                if mapped_attr.get("status")=="proposed_pending_review":
                    used_custom.add(mapped_attr.get("attribute_key"))
                elif mapped_attr.get("attribute_key"):
                    if status=="existing_custom": used_custom.add(key)
                    else: used_standard.add(key)
            if c["review_required"]:
                unresolved.append({"scheme_id":record.get("id"),"scheme_name":name,
                    "source_field":row["source_field"],"source_sentence":source,
                    "condition_id":condition_id,"reason":_unresolved_reason(status,mapping,parsed,logic)})
        seen[norm]=conditions[-len(atoms)]["condition_id"] if atoms else None
        unresolved_for_row=any(x.get("condition_id") and x.get("source_field")==row["source_field"] and x.get("source_sentence")==source for x in unresolved)
        if status=="ambiguous_requiring_review": row["extraction_status"]="ambiguous_statement_requiring_review"
        elif unresolved_for_row: row["extraction_status"]="eligibility_condition_extracted_needs_review"
        else: row["extraction_status"]="eligibility_condition_extracted"
    # Legacy rules are retained as side-by-side references, never injected into
    # the independently extracted condition list.
    for legacy in legacy_conditions:
        fragment=_norm_dup(legacy.get("source_fragment") or "")
        matched=any(fragment and (fragment in _norm_dup(r["source_sentence"]) or _norm_dup(r["source_sentence"]) in fragment)
                    for r in examined if r["source_field"] in {"eligibility","exclusions"})
        legacy["comparison_status"]="text_overlap" if matched else "no_direct_text_overlap"
    extra=CounterStatus(examined)
    return {"scheme_id":record.get("id"),"scheme_name":name,"conditions":conditions,
        "statement_audit":examined,"unresolved":unresolved,"legacy_conditions_for_comparison":list(legacy_conditions),
        "existing_structured_rule_snapshot":structured_snapshot,
        "summary":{"scheme_id":record.get("id"),"scheme_name":name,
            "total_source_statements_examined":len(examined),"eligibility_conditions_extracted":sum(c["source_classification"] in {"eligibility_condition","eligibility_condition_candidate"} for c in conditions),
            "eligibility_condition_candidates":sum(c["source_classification"]=="eligibility_condition_candidate" for c in conditions),
            "exclusions":sum(c["kind"]=="exclusion" for c in conditions),"exceptions":sum(c["kind"]=="exception" for c in conditions),
            "priority_conditions":sum(c["kind"]=="priority" for c in conditions),
            "standard_attributes":len(used_standard),"custom_attributes":len(used_custom),
            "legacy_condition_count":len(legacy_conditions),
            "structured_rule_field_count":len(structured_snapshot),
            "unresolved_statements":sum(r["classification"]=="ambiguous_requiring_review" or r.get("extraction_status")=="eligibility_condition_extracted_needs_review" for r in examined),
            "duplicate_statements":dup_count,"extraction_status":"completed_with_review" if unresolved or any(r["classification"]=="ambiguous_requiring_review" for r in examined) else "completed"},
        "used_standard_attributes":sorted(used_standard),"used_custom_attributes":sorted(k for k in used_custom if k)}

class CounterStatus:
    """Reserved readable name for source status counters (kept out of output model)."""
    def __init__(self, rows): self.rows=rows

def _exception_text(s):
    m=re.search(r"\b(?:except(?: that| for)?|unless|provided that|subject to|however)\b.*",s,re.I)
    return m.group(0).strip() if m else None

def _confidence(status,mapping,parsed,logic):
    if status=="ambiguous_requiring_review" or logic.get("review_required"): return "low"
    if mapping.get("status")=="unmapped_needs_review" or parsed["confidence"]=="none": return "low"
    if mapping.get("status")=="proposed_pending_review": return "medium"
    return "high" if parsed["confidence"]=="high" or parsed["operator"] is None else "medium"

def _unresolved_reason(status,mapping,parsed,logic):
    reasons=[]
    if status=="ambiguous_requiring_review": reasons.append("sentence classification ambiguous")
    if not mapping.get("attribute_key"): reasons.append("no safe standard/custom attribute mapping")
    if any(x.get("status")=="proposed_pending_review" for x in [mapping,*mapping.get("additional_attributes",[])]): reasons.append("custom attribute proposal requires human review")
    if logic.get("review_required"): reasons.append("logic scope uncertain")
    if parsed["confidence"]=="none": reasons.append("attribute value/operator not resolved")
    return "; ".join(reasons) or "deterministic result needs validation"

def _atomic_json(path: Path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    with tmp.open("w",encoding="utf-8",newline="\n") as f:
        json.dump(obj,f,ensure_ascii=False,separators=(",",":")); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)

def run(input_path: Path, output_dir: Path, batch_size: int=config.CHECKPOINT_EVERY, retry_limit: int=config.RETRY_LIMIT):
    input_path=input_path.resolve(); output_dir=output_dir.resolve()
    if not input_path.exists(): raise FileNotFoundError(input_path)
    input_hash=sha256_file(input_path)
    output_dir.mkdir(parents=True,exist_ok=True)
    # Keep each input/version run isolated so a new catalogue or extractor
    # version never overwrites the previous run's completed artifacts.
    run_dir=output_dir/f"{config.VERSION}_{input_hash[:12]}"
    run_dir.mkdir(parents=True,exist_ok=True)
    records_dir=run_dir/"checkpoint_records"; records_dir.mkdir(parents=True,exist_ok=True)
    state_path=run_dir/"checkpoint.json"
    state={"extractor_version":config.VERSION,"input_sha256":input_hash,"processed_ids":[],"failed_ids":[],"updated_at":None}
    if state_path.exists():
        saved=json.loads(state_path.read_text(encoding="utf-8"))
        if saved.get("input_sha256")==input_hash and saved.get("extractor_version")==config.VERSION:
            state=saved
    expected=count_catalogue(input_path)
    existing_attrs=load_existing(config.ROOT)
    legacy_index_data=_load_legacy_condition_index(input_path)
    legacy_index=legacy_index_data["by_scheme"]
    retries={}
    completed=set(map(str,state.get("processed_ids",[])))
    errors={str(x.get("scheme_id")):x for x in state.get("failed_ids",[]) if isinstance(x,dict)}
    started=time.time(); seen_ids=set(); since=0
    for i,record in enumerate(_decode_schemes(input_path),1):
        sid=record.get("id")
        if sid is None:
            errors[f"missing-{i}"]={"scheme_id":None,"error":"missing id","record_index":i}; continue
        skey=str(sid)
        if skey in seen_ids:
            errors[skey]={"scheme_id":sid,"error":"duplicate scheme id in source","record_index":i}; continue
        seen_ids.add(skey)
        if skey in completed and (records_dir/f"{_filekey(skey)}.json").exists():
            continue
        for attempt in range(retry_limit+1):
            try:
                result=extract_scheme(record,existing_attrs,legacy_index.get(skey,[]))
                _atomic_json(records_dir/f"{_filekey(skey)}.json",result)
                completed.add(skey); errors.pop(skey,None); since+=1
                break
            except Exception as e:
                retries[skey]=retries.get(skey,0)+1
                if attempt>=retry_limit:
                    errors[skey]={"scheme_id":sid,"scheme_name":record.get("name"),"error":f"{type(e).__name__}: {e}","attempts":attempt+1,"traceback":traceback.format_exc(limit=3)}
        if since>=batch_size:
            state=_state_obj(input_hash,completed,errors); _atomic_json(state_path,state); since=0
            print(f"processed {len(completed)}/{expected} schemes; {len(errors)} failed",flush=True)
    # Final checkpoint after scan, including source count mismatch and duplicate IDs.
    state=_state_obj(input_hash,completed,errors); _atomic_json(state_path,state)
    unique_processed=len(completed); failed=list(errors.values())
    legacy_orphans=list(legacy_index_data["unassigned"])
    for sid,rows in legacy_index.items():
        if sid not in seen_ids:
            legacy_orphans.extend({**row,"comparison_status":"scheme_not_found"} for row in rows)
        elif sid not in completed:
            legacy_orphans.extend({**row,"comparison_status":"scheme_processing_failed"} for row in rows)
    _write_outputs(run_dir,records_dir,existing_attrs,input_path,input_hash,expected,unique_processed,failed,time.time()-started,retries,
                   legacy_orphans,legacy_index_data["total"])
    return {"expected":expected,"processed":unique_processed,"failed":len(failed),"input_sha256":input_hash,
            "output_dir":str(run_dir),"duration_seconds":round(time.time()-started,3)}

def _filekey(s): return re.sub(r"[^a-zA-Z0-9_-]","_",s)

def _state_obj(input_hash,completed,errors):
    return {"extractor_version":config.VERSION,"input_sha256":input_hash,"processed_ids":sorted(completed),
        "failed_ids":list(errors.values()),"updated_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}

def _write_outputs(out,record_dir,existing,input_path,input_hash,expected,processed,failed,duration,retries,legacy_unassigned=(),legacy_total=None):
    cond_path=out/"extracted_conditions.json"; summary=[]; unresolved=[]; errors=list(failed)
    condition_record_count=0; ambiguous_condition_candidate_count=0
    temp=cond_path.with_suffix(".json.tmp")
    with temp.open("w",encoding="utf-8",newline="\n") as f:
        f.write("["); first=True
        for p in sorted(record_dir.glob("*.json")):
            try: record=json.loads(p.read_text(encoding="utf-8"))
            except Exception as e: errors.append({"file":p.name,"error":f"invalid checkpoint record: {e}"}); continue
            summary.append(record["summary"]); unresolved.extend(record.get("unresolved",[]))
            for c in record.get("conditions",[]):
                condition_record_count+=1
                if c.get("source_classification")=="ambiguous_requiring_review": ambiguous_condition_candidate_count+=1
                if not first: f.write(",")
                json.dump(c,f,ensure_ascii=False,separators=(",",":")); first=False
        f.write("]"); f.flush(); os.fsync(f.fileno())
    os.replace(temp,cond_path)
    # Consolidate source/attribute usage and proposed custom attributes with full citations.
    registry={k:dict(v) for k,v in existing.items()}
    custom_usage={}; standards=set(); proposed_occurrences=0
    for p in record_dir.glob("*.json"):
        try: rec=json.loads(p.read_text(encoding="utf-8"))
        except Exception: continue
        for c in rec.get("conditions",[]):
            m=c.get("attribute_mapping") or {}
            for attr in [m, *m.get("additional_attributes",[])]:
                key=attr.get("attribute_key")
                if not key: continue
                if (registry.get(key) or {}).get("status")=="existing_standard": standards.add(key)
                if attr.get("status")=="proposed_pending_review":
                    proposed_occurrences+=1
                    entry=custom_usage.setdefault(key,{"id":key,"label":attr.get("proposed_label") or key,"description":attr.get("proposed_description") or "","data_type":_custom_type(key),"allowed_values":None,"range":None,"synonyms":[],"category":_custom_category(key),"verification_method":"human review and scheme-source evidence","related_attributes":[],"distinction_notes":"Proposed by deterministic phrase rule; approve only after review.","source_schemes":[],"confidence_or_status":"proposed_pending_review","human_review_required":True,"source_references":[]})
                    if c["scheme_id"] not in entry["source_schemes"]: entry["source_schemes"].append(c["scheme_id"])
                    ref={"scheme_id":c["scheme_id"],"source_field":c["source_field"],"source_sentence":c["source_sentence"],"condition_id":c["condition_id"]}
                    if ref not in entry["source_references"]: entry["source_references"].append(ref)
    attr_out={"existing_attributes":list(registry.values()),"proposed_custom_attributes":list(custom_usage.values()),
              "counts":{"existing":len(registry),"existing_standard":sum(v.get("status")=="existing_standard" for v in registry.values()),
                "existing_custom":sum(v.get("status")=="existing_custom" for v in registry.values()),"proposed_unique":len(custom_usage)}}
    _atomic_json(out/"extracted_attributes.json",attr_out)
    _atomic_json(out/"scheme_extraction_summary.json",{"source_schemes":expected,"processed_schemes":processed,"records":summary})
    _atomic_json(out/"unresolved_conditions.json",{"total":len(unresolved),"items":unresolved})
    _atomic_json(out/"extraction_errors.json",{"total":len(errors),"items":errors,"retry_attempts":retries})
    legacy_rows=[]; structured_rows=[]
    for p in sorted(record_dir.glob("*.json")):
        try:
            rec=json.loads(p.read_text(encoding="utf-8"))
            legacy_rows.extend(rec.get("legacy_conditions_for_comparison",[]))
            structured_rows.append({"scheme_id":rec["scheme_id"],"scheme_name":rec["scheme_name"],"fields":rec.get("existing_structured_rule_snapshot",{})})
        except Exception: pass
    for legacy in legacy_unassigned:
        status=legacy.get("comparison_status") or "missing_scheme_id"
        legacy_rows.append({**legacy,"comparison_status":status})
    _atomic_json(out/"legacy_condition_comparison.json",{"total_legacy_conditions":legacy_total if legacy_total is not None else len(legacy_rows),
        "assigned_to_scheme_count":len(legacy_rows)-len(legacy_unassigned),
        "missing_scheme_id_count":sum(x.get("scheme_id") is None for x in legacy_unassigned),
        "scheme_not_found_count":sum(x.get("comparison_status")=="scheme_not_found" for x in legacy_unassigned),
        "scheme_processing_failed_count":sum(x.get("comparison_status")=="scheme_processing_failed" for x in legacy_unassigned),
        "items":legacy_rows})
    _atomic_json(out/"stored_scheme_attributes.json",{"total_schemes":len(structured_rows),"field_names":list(config.STRUCTURED_RULE_FIELDS),"records":structured_rows})
    output_names=["extracted_conditions.json","extracted_attributes.json","scheme_extraction_summary.json","unresolved_conditions.json","extraction_errors.json","legacy_condition_comparison.json","stored_scheme_attributes.json"]
    hashes={name:sha256_file(out/name) for name in output_names}
    manifest={"extractor":"YojanaMitra independent deterministic eligibility extractor","version":config.VERSION,
      "generated_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"input_path":str(input_path),"input_sha256":input_hash,
      "input_scheme_records":expected,"processed_scheme_records":processed,"failed_scheme_records":len(errors),
      "source_statement_count":sum(r.get("total_source_statements_examined",0) for r in summary),
      "structured_rule_field_count":sum(r.get("structured_rule_field_count",0) for r in summary),
      "legacy_condition_count":legacy_total if legacy_total is not None else len(legacy_rows),
      "legacy_condition_missing_scheme_id_count":sum(x.get("scheme_id") is None for x in legacy_unassigned),
      "legacy_condition_scheme_not_found_count":sum(x.get("comparison_status")=="scheme_not_found" for x in legacy_unassigned),
      "legacy_condition_scheme_processing_failed_count":sum(x.get("comparison_status")=="scheme_processing_failed" for x in legacy_unassigned),
      "source_fields_examined":list(config.SOURCE_FIELDS),"structured_rule_fields_preserved":list(config.STRUCTURED_RULE_FIELDS),
      "condition_count":condition_record_count,
      "classified_condition_count":sum(r.get("eligibility_conditions_extracted",0)+r.get("exclusions",0)+r.get("exceptions",0)+r.get("priority_conditions",0) for r in summary),
      "ambiguous_condition_candidate_count":ambiguous_condition_candidate_count,
      "excluded_count":sum(r.get("exclusions",0) for r in summary),"exception_count":sum(r.get("exceptions",0) for r in summary),
      "unique_standard_attributes_used":len(standards),"unique_custom_attributes_proposed":len(custom_usage),
      "custom_attribute_proposal_occurrences":proposed_occurrences,
      "duplicate_attributes_prevented":max(0,proposed_occurrences-len(custom_usage)),
      "unresolved_count":len(unresolved),"processing_duration_seconds":round(duration,3),
      "output_sha256":hashes,"checkpoint_state":"checkpoint.json","batch_resumable":True,
      "processing_complete":processed==expected and not errors}
    _atomic_json(out/"extraction_manifest.json",manifest)

def _custom_type(key):
    name=key.removeprefix("x_")
    return CUSTOM.get(name,(None,None,"text",None))[2]
def _custom_category(key):
    name=key.removeprefix("x_")
    return CUSTOM.get(name,(None,None,None,"other"))[3]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=config.DEFAULT_INPUT)
    p.add_argument("--output-dir",type=Path,default=config.DEFAULT_OUTPUT)
    p.add_argument("--checkpoint-every",type=int,default=config.CHECKPOINT_EVERY)
    p.add_argument("--retry-limit",type=int,default=config.RETRY_LIMIT)
    a=p.parse_args(argv)
    print(json.dumps(run(a.input,a.output_dir,a.checkpoint_every,a.retry_limit),ensure_ascii=False,indent=2))
if __name__=="__main__": main()\n