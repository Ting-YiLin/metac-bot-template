"""Direct model provider bridge with bounded, visible retry behavior."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Callable
import requests


@dataclass
class ProviderFailure(Exception):
    provider: str
    status_code: int | None
    retry_after_seconds: float | None
    error_type: str


def _retry_after(response) -> float | None:
    raw = response.headers.get("Retry-After")
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        try:
            when = parsedate_to_datetime(raw)
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            return max(0.0, (when-datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def _structured(text: str) -> dict:
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("OUTPUT_NOT_OBJECT")
    required = {"forecast", "concise_reason", "strongest_counterexample", "resolution_concerns", "evidence_refs"}
    if not required.issubset(value) or not isinstance(value["forecast"], dict) or not isinstance(value["evidence_refs"], list):
        raise ValueError("OUTPUT_SCHEMA_INVALID")
    return value


def _arena_call(api_key, model, prompt, timeout, session):
    r = session.post("https://api.arena.ai/v1/chat/completions",
        headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json"},
        json={"model":model,"messages":[{"role":"user","content":prompt}],
              "response_format":{"type":"json_object"},"max_tokens":1600},timeout=timeout)
    if not 200 <= r.status_code < 300:
        raise ProviderFailure("arena",r.status_code,_retry_after(r),"HTTP_ERROR")
    body=r.json(); choices=body.get("choices") or []
    if not choices: raise ValueError("ARENA_CHOICES_MISSING")
    content=(choices[0].get("message") or {}).get("content")
    if not isinstance(content,str): raise ValueError("ARENA_CONTENT_MISSING")
    return _structured(content),body.get("model"),body.get("usage")


def _gemini_call(api_key, model, prompt, timeout, session):
    r=session.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key":api_key,"Content-Type":"application/json"},
        json={"contents":[{"role":"user","parts":[{"text":prompt}]}],
              "generationConfig":{"responseMimeType":"application/json",
                                  "thinkingConfig":{"thinkingLevel":"HIGH"},
                                  "maxOutputTokens":2000}},timeout=timeout)
    if not 200 <= r.status_code < 300:
        raise ProviderFailure("gemini",r.status_code,_retry_after(r),"HTTP_ERROR")
    body=r.json(); candidates=body.get("candidates") or []
    parts=((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    content="".join(p.get("text","") for p in parts if isinstance(p,dict))
    if not content: raise ValueError("GEMINI_CONTENT_MISSING")
    return _structured(content),body.get("modelVersion",model),body.get("usageMetadata")


def call_once(provider, api_key, model, prompt, timeout=60, session=requests):
    if not api_key: raise ProviderFailure(provider,None,None,"MISSING_KEY")
    if provider=="arena": return _arena_call(api_key,model,prompt,timeout,session)
    if provider=="gemini": return _gemini_call(api_key,model,prompt,timeout,session)
    raise ValueError("UNKNOWN_PROVIDER")


def call_with_one_retry(provider, api_key, model, prompt, deadline_monotonic,
                        timeout=60, session=requests,
                        monotonic:Callable[[],float]=time.monotonic,
                        sleep:Callable[[float],None]=time.sleep):
    """At most two actual generation requests; no SDK or hidden retry."""
    attempts=[]
    for index in range(2):
        now=monotonic()
        if now>=deadline_monotonic: break
        started=now
        try:
            value,returned,usage=call_once(provider,api_key,model,prompt,
                min(timeout,max(.1,deadline_monotonic-started)),session)
            attempts.append({"attempt":index+1,"status":"SUCCESS","elapsed_seconds":max(0,monotonic()-started)})
            return {"ok":True,"output":value,"model_returned":returned,"usage":usage,"attempts":attempts}
        except ProviderFailure as exc:
            attempts.append({"attempt":index+1,"status":"FAILED","http_status":exc.status_code,
                             "error_type":exc.error_type,"elapsed_seconds":max(0,monotonic()-started)})
            delay=max(60.0,exc.retry_after_seconds or 0.0)
        except Exception as exc:
            attempts.append({"attempt":index+1,"status":"FAILED","http_status":None,
                             "error_type":type(exc).__name__,"elapsed_seconds":max(0,monotonic()-started)})
            delay=60.0
        if index==0:
            if deadline_monotonic-monotonic()<=delay:
                return {"ok":False,"output":None,"model_returned":None,"usage":None,
                        "attempts":attempts,"skipped":"RETRY_BUDGET_EXHAUSTED"}
            sleep(delay)
    return {"ok":False,"output":None,"model_returned":None,"usage":None,
            "attempts":attempts,"skipped":"DEADLINE_OR_FAILED"}
