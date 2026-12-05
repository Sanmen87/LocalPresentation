"""Diagnose provider mojibake without recoding approved/model content."""
import hashlib,json

def suspicious(text):
    if len(text)<24 or (text.count('Р')+text.count('С'))/len(text)<.18:return False
    try:
        recovered=text.encode('cp1251').decode('utf-8')
        return len(recovered)<len(text)*.8 and any('А'<=c<='я' for c in recovered)
    except (UnicodeError,LookupError):return False

def diagnose(raw,wire=b'',decoded=None):
    try:value=json.loads(raw)
    except (ValueError,TypeError,RecursionError):value=raw
    def strings(v):
        if isinstance(v,str):return [v]
        if isinstance(v,list):return [s for x in v for s in strings(x)]
        if isinstance(v,dict):return [s for x in v.values() for s in strings(x)]
        return []
    matches=None
    if wire:
        try:matches=json.loads(wire.decode('utf-8'))==decoded
        except (UnicodeError,ValueError):matches=False
    try:values=strings(value)
    except RecursionError:values=[raw]
    return dict(suspicious_strings=sum(suspicious(s) for s in values),wire_utf8_matches_decoder=matches,wire_sha256=hashlib.sha256(wire).hexdigest() if wire else None,
                action='diagnostic only; content is never automatically recoded')
