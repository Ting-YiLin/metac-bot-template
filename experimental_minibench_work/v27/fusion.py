"""V2.7 evidence binding and same-grid arithmetic forecast fusion."""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

from all_types_adapter import _validate_cdf, cdf_grid


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def evidence_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _member(member: dict, question_id: int, digest: str) -> tuple[str, dict]:
    if not isinstance(member, dict):
        raise ValueError("MEMBER_NOT_OBJECT")
    if member.get("member") not in ("A", "B", "C"):
        raise ValueError("MEMBER_ID_INVALID")
    if member.get("question_id") != question_id:
        raise ValueError("MEMBER_QUESTION_MISMATCH")
    if member.get("evidence_sha256") != digest:
        raise ValueError("MEMBER_EVIDENCE_MISMATCH")
    if not isinstance(member.get("completed_at_utc"), str):
        raise ValueError("MEMBER_COMPLETION_MISSING")
    if not isinstance(member.get("forecast"), dict):
        raise ValueError("MEMBER_FORECAST_MISSING")
    return member["member"], member["forecast"]


def _mean(vectors: list[list[float]]) -> list[float]:
    if not vectors or any(len(v) != len(vectors[0]) for v in vectors):
        raise ValueError("VECTOR_LENGTH_MISMATCH")
    result = [sum(float(v[i]) for v in vectors) / len(vectors)
              for i in range(len(vectors[0]))]
    if not all(math.isfinite(x) for x in result):
        raise ValueError("NONFINITE_FUSION_RESULT")
    return result


def fuse_binary(members: list[dict], question_id: int, digest: str) -> tuple[dict, list[str]]:
    vectors, ids = [], []
    for item in members:
        member_id, forecast = _member(item, question_id, digest)
        p = forecast.get("p_yes")
        if set(forecast) != {"p_yes"} or type(p) not in (int, float) or not math.isfinite(p) or not .001 <= p <= .999:
            raise ValueError("BINARY_FORECAST_INVALID")
        vectors.append([1-float(p), float(p)])
        ids.append(member_id)
    if not vectors:
        raise ValueError("NO_VALID_MEMBERS")
    mixed = _mean(vectors)[1]
    if not .001 <= mixed <= .999:
        raise ValueError("BINARY_FUSION_OUT_OF_RANGE")
    return {"p_yes": mixed}, ids


def fuse_multiple_choice(members: list[dict], question_id: int,
                         digest: str, option_ids: list[str]) -> tuple[dict, list[str]]:
    if len(option_ids) < 2 or len(set(option_ids)) != len(option_ids):
        raise ValueError("OPTION_GRID_INVALID")
    vectors, ids = [], []
    for item in members:
        member_id, forecast = _member(item, question_id, digest)
        values = forecast.get("option_probabilities")
        if not isinstance(values, dict) or set(values) != set(option_ids):
            raise ValueError("OPTION_LABELS_DO_NOT_MATCH")
        vector = [values[x] for x in option_ids]
        if any(type(x) not in (int, float) or not math.isfinite(x) or x < .001 for x in vector):
            raise ValueError("OPTION_PROBABILITY_INVALID")
        if abs(sum(vector)-1) > .00001:
            raise ValueError("OPTION_PROBABILITIES_DO_NOT_SUM_TO_ONE")
        vectors.append([float(x) for x in vector])
        ids.append(member_id)
    if not vectors:
        raise ValueError("NO_VALID_MEMBERS")
    result = _mean(vectors)
    total = sum(result)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("FUSION_NORMALIZER_INVALID")
    result = [x/total for x in result]
    return {"option_probabilities": dict(zip(option_ids, result))}, ids


def fuse_cdf(members: list[dict], question: Any, question_id: int,
             digest: str) -> tuple[dict, list[str]]:
    if type(question).__name__ not in ("NumericQuestion", "DateQuestion", "DiscreteQuestion"):
        raise ValueError("CDF_FUSION_WRONG_TYPE")
    grid = cdf_grid(question)
    vectors, ids = [], []
    for item in members:
        member_id, forecast = _member(item, question_id, digest)
        if set(forecast) != {"continuous_cdf", "cdf_grid"} or forecast["cdf_grid"] != grid:
            raise ValueError("CDF_GRID_MISMATCH")
        vector = forecast["continuous_cdf"]
        if not isinstance(vector, list):
            raise ValueError("CDF_NOT_LIST")
        _validate_cdf(vector, question)
        vectors.append([float(x) for x in vector])
        ids.append(member_id)
    if not vectors:
        raise ValueError("NO_VALID_MEMBERS")
    result = _mean(vectors)
    _validate_cdf(result, question)
    return {"continuous_cdf": result, "cdf_grid": grid}, ids


def median(vectors: list[list[float]]) -> list[float]:
    if not vectors or any(len(v) != len(vectors[0]) for v in vectors):
        raise ValueError("VECTOR_LENGTH_MISMATCH")
    out = []
    for col in zip(*vectors):
        x = sorted(float(v) for v in col)
        n = len(x)
        out.append(x[n//2] if n % 2 else (x[n//2-1]+x[n//2])/2)
    return out


def binary_logit_mean(probabilities: list[float]) -> float | None:
    if not probabilities:
        return None
    if any(type(p) not in (int, float) or not math.isfinite(p) or not .001 <= p <= .999 for p in probabilities):
        raise ValueError("LOGIT_INPUT_INVALID")
    logit = sum(math.log(p/(1-p)) for p in probabilities) / len(probabilities)
    return 1/(1+math.exp(-logit))


def validate_v3_contract(data: dict) -> None:
    if not isinstance(data, dict) or data.get("schema_version") != 3:
        raise ValueError("V3_SCHEMA_REQUIRED")
    if data.get("forecast_author") != "ENSEMBLE_ARITHMETIC":
        raise ValueError("INVALID_ENSEMBLE_AUTHOR")
    members = data.get("ensemble_members")
    if not isinstance(members, list) or not members or len(members) > 3:
        raise ValueError("ENSEMBLE_MEMBERS_INVALID")
    ids = [x.get("member") for x in members if isinstance(x, dict)]
    if len(ids) != len(members) or len(set(ids)) != len(ids) or any(x not in ("A", "B", "C") for x in ids):
        raise ValueError("ENSEMBLE_MEMBER_IDS_INVALID")
    if "A" not in ids:
        raise ValueError("PRIMARY_MEMBER_A_REQUIRED")
    qid=data.get("question_id")
    digest=data.get("evidence_sha256")
    if type(qid) is not int or not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
        raise ValueError("ENSEMBLE_BINDING_MISSING")
    for item in members:
        _member(item,qid,digest)
        if item.get("forecast") is None or not isinstance(item.get("model_requested"),str):
            raise ValueError("ENSEMBLE_MODEL_PROVENANCE_MISSING")
    if "continuous_cdf" in data and ("percentiles" in data or not isinstance(data["continuous_cdf"], list)):
        raise ValueError("DIRECT_CDF_CONTRACT_INVALID")
    if "continuous_cdf" in data and not isinstance(data.get("cdf_grid"),dict):
        raise ValueError("DIRECT_CDF_GRID_MISSING")
