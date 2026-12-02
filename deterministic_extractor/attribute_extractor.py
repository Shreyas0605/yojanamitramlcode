"""Public attribute matching API."""
from .attribute_registry import CUSTOM, detect_attribute, propose_from_condition

def map_condition(text, existing_attributes):
    mapped = detect_attribute(text, existing_attributes)
    def normalize(item):
        key=item.get("attribute_key")
        if not key: return item
        if key in existing_attributes:
            item["status"]="mapped_existing"
            return item
        if key.startswith("x_"):
            meta=CUSTOM.get(key.removeprefix("x_"))
            item["status"]="proposed_pending_review"
            item["proposed_label"]=meta[0] if meta else key.removeprefix("x_").replace("_"," ").title()
            item["proposed_description"]=meta[1] if meta else f"Whether the applicant satisfies the scheme-specific requirement {item['proposed_label'].lower()}"
            return item
        if item.get("status")=="proposed_pending_review":
            meta=CUSTOM.get(key.removeprefix("x_"))
            item["proposed_label"]=meta[0] if meta else key.removeprefix("x_").replace("_"," ").title()
            item["proposed_description"]=meta[1] if meta else f"Whether the applicant satisfies the scheme-specific requirement {item['proposed_label'].lower()}"
            return item
        # A standard key absent from the imported catalogue is not treated as approved.
        if item.get("status")=="mapped_existing_standard_key":
            return {**item,"status":"unmapped_needs_review"}
        return item
    main=normalize(mapped)
    main["additional_attributes"]=[normalize(x) for x in mapped.get("additional_attributes",[])]
    if main.get("attribute_key") is None:
        proposed=propose_from_condition(text,main)
        key,label,desc=proposed
        if key:
            main.update(attribute_key=key,status="proposed_pending_review",proposed_label=label,
                        proposed_description=desc)
    return main\n