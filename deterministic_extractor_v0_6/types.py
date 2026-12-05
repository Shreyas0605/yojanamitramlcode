from enum import Enum

class SourceClass(str, Enum):
    MANDATORY_ELIGIBILITY = "mandatory_eligibility"
    CONDITIONAL_ELIGIBILITY = "conditional_eligibility"
    EXCLUSION = "exclusion"
    EXCEPTION_RELAXATION = "exception_relaxation"
    PRIORITY = "priority"
    SUPPORTING_DOCUMENT = "supporting_document"
    APPLICATION_PROCEDURE = "application_procedure"
    BENEFIT = "benefit"
    BENEFIT_CALCULATION = "benefit_calculation"
    POST_APPROVAL_OBLIGATION = "post_approval_obligation"
    GENERAL_DESCRIPTION = "general_description"
    AMBIGUOUS = "ambiguous_requiring_review"

class ConditionKind(str, Enum):
    ELIGIBILITY = "eligibility"
    EXCLUSION = "exclusion"
    EXCEPTION = "exception"
    PRIORITY = "priority"

class AttributeStatus(str, Enum):
    EXISTING_STANDARD = "existing_standard"
    EXISTING_CUSTOM = "existing_custom"
    PROPOSED_PENDING_REVIEW = "proposed_pending_review"
    UNMAPPED_REVIEW = "unmapped_needs_review"

class ReviewStatus(str, Enum):
    NOT_REQUIRED = "not_required"
    REQUIRED = "required"
    INVALID = "invalid"

SOURCE_CLASSES = {x.value for x in SourceClass}
CONDITION_KINDS = {x.value for x in ConditionKind}
ATTRIBUTE_STATUSES = {x.value for x in AttributeStatus}
REVIEW_STATUSES = {x.value for x in ReviewStatus}
