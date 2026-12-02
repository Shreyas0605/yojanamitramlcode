"""Sentence-level coverage accounting; no source sentence is silently discarded."""
from __future__ import annotations
from .text_processor import sentences
from .condition_detector import classify_sentence

def examine_record(record: dict, source_fields: tuple):
    examined=[]
    statuses={
        "eligibility_condition":"eligibility_condition_extracted",
        "eligibility_condition_candidate":"eligibility_condition_extracted_needs_review",
        "exclusion":"exclusion_extracted",
        "exception":"exception_extracted",
        "priority_condition":"priority_condition_extracted",
        "non_eligibility_information":"non_eligibility_information",
        "supporting_document_or_evidence":"supporting_document_or_evidence",
        "post_approval_or_selection_obligation":"post_approval_or_selection_obligation",
        "ambiguous_requiring_review":"ambiguous_statement_requiring_review",
    }
    for field in source_fields:
        body=record.get(field)
        for idx,(text,start,end) in enumerate(sentences(body)):
            status,reason=classify_sentence(text,field)
            examined.append({"source_field":field,"sentence_index":idx,"source_start":start,
                             "source_end":end,"source_sentence":text,"classification":status,
                             "classification_reason":reason,"extraction_status":statuses.get(status,"unrecognised_statement_requiring_review")})
    return examined\n