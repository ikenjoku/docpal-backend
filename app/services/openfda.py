# import requests

# BASE_URL = "https://api.fda.gov/drug/label.json"


# def fetch_drug(drug_name: str):
#     try:
#         response = requests.get(
#             BASE_URL,
#             params={
#                 "search": f"openfda.generic_name:{drug_name}",
#                 "limit": 1,
#             },
#             timeout=10,
#         )
#         response.raise_for_status()

#         data = response.json()
#         results = data.get("results", [])

#         if not results:
#             return {"error": "FDA data not found", "drug": drug_name}

#         return results[0]
#     except Exception:
#         return {
#             "error": "FDA data not found",
#             "drug": drug_name,
#         }

# backend/app/services/openfda.py

from __future__ import annotations

from typing import Any, Dict, List, Optional
import requests

# =============================================================================
# CONFIGURATION
# =============================================================================

OPENFDA_BASE_URL = "https://api.fda.gov/drug/label.json"
DEFAULT_TIMEOUT = 12


# =============================================================================
# FIELD PRIORITY MAP
# =============================================================================

# Core sections we care about for DocPal reasoning / comparison.
# All are optional in API responses.
PRIORITY_FIELDS = [
    "indications_and_usage",
    "contraindications",
    "warnings",
    "warnings_and_cautions",
    "boxed_warning",
    "drug_interactions",
    "adverse_reactions",
    "dosage_and_administration",
    "dosage_forms_and_strengths",
    "pregnancy",
    "pregnancy_or_breast_feeding",
    "nursing_mothers",
    "use_in_specific_populations",
    "geriatric_use",
    "pediatric_use",
    "overdosage",
    "clinical_pharmacology",
    "mechanism_of_action",
    "storage_and_handling",
    "how_supplied",
]


# =============================================================================
# HELPERS
# =============================================================================

def _request(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Internal GET request wrapper.
    """
    response = requests.get(
        OPENFDA_BASE_URL,
        params=params,
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def _extract_first_result(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Return first result object if available.
    """
    results = payload.get("results", [])
    if not results:
        return None
    return results[0]


def _safe_list(value: Any) -> List[str]:
    """
    Ensure section values are always normalized as list[str].
    """
    if value is None:
        return []

    if isinstance(value, list):
        return [str(v) for v in value]

    return [str(value)]


def _normalize_label(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize raw FDA record into DocPal-friendly structure.
    """
    openfda = result.get("openfda", {})

    normalized = {
        "meta": {
            "id": result.get("id"),
            "set_id": result.get("set_id"),
            "effective_time": result.get("effective_time"),
            "version": result.get("version"),
        },
        "openfda": {
            "brand_name": _safe_list(openfda.get("brand_name")),
            "generic_name": _safe_list(openfda.get("generic_name")),
            "manufacturer_name": _safe_list(openfda.get("manufacturer_name")),
            "product_type": _safe_list(openfda.get("product_type")),
            "route": _safe_list(openfda.get("route")),
            "substance_name": _safe_list(openfda.get("substance_name")),
            "pharm_class_epc": _safe_list(openfda.get("pharm_class_epc")),
            "pharm_class_moa": _safe_list(openfda.get("pharm_class_moa")),
            "rxcui": _safe_list(openfda.get("rxcui")),
        },
        "sections": {},
        "raw": result,
    }

    for field in PRIORITY_FIELDS:
        if field in result:
            normalized["sections"][field] = _safe_list(result.get(field))

    return normalized


# =============================================================================
# PUBLIC API
# =============================================================================

def fetch_fda_label(drug_name: str) -> Dict[str, Any]:
    """
    Fetch FDA label using generic name first,
    then fallback to brand name.

    Returns normalized structure.
    """
    normalized_name = drug_name.strip().lower()

    queries = [
        f'openfda.generic_name:"{normalized_name}"',
        f'openfda.brand_name:"{normalized_name}"',
    ]

    last_error = None

    for query in queries:
        try:
            payload = _request(
                {
                    "search": query,
                    "limit": 1,
                }
            )

            result = _extract_first_result(payload)

            if result:
                return _normalize_label(result)

        except requests.HTTPError as e:
            last_error = f"HTTP error: {str(e)}"

        except Exception as e:
            last_error = str(e)

    return {
        "error": last_error or f"No FDA data found for '{drug_name}'"
    }


def compare_fda_labels(
    drug_a: str,
    drug_b: str,
) -> Dict[str, Any]:
    """
    Convenience method for comparison workflows.
    """
    data_a = fetch_fda_label(drug_a)
    data_b = fetch_fda_label(drug_b)

    return {
        "drug_a": data_a,
        "drug_b": data_b,
    }


def summarize_sections(
    normalized_record: Dict[str, Any],
    fields: Optional[List[str]] = None,
) -> Dict[str, List[str]]:
    """
    Extract only requested sections for prompting.
    """
    available_sections = normalized_record.get("sections", {})

    if fields is None:
        return available_sections

    return {
        field: available_sections.get(field, [])
        for field in fields
    }