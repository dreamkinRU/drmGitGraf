"""Restricted source declaration comparison; unsupported syntax fails closed."""
import re

NAMES=("Status","Gpu","Hardware","HistoryItem")

def camel(name):
    first,*rest=name.split("_")
    return first+"".join(x.title() for x in rest)

def rust_type(value):
    value=value.strip()
    if value.startswith("Option<") and value.endswith(">"):
        return rust_type(value[7:-1])+"|null"
    if value.startswith("Vec<") and value.endswith(">"):
        return rust_type(value[4:-1])+"[]"
    if value in ("String","bool","usize"):
        return {"String":"string","bool":"boolean","usize":"number"}[value]
    if value in NAMES:
        return value
    raise ValueError("unsupported Rust type: "+value)

def fields(body, separator, convert, rename):
    result={}
    for item in body.split(separator):
        if not item.strip():
            continue
        name,typ=item.strip().split(":",1)
        name=rename(name.strip())
        if not re.fullmatch(r"[A-Za-z_]\w*",name) or name in result:
            raise ValueError("invalid or duplicate field")
        result[name]=convert(typ)
    return result

def compare_structures(rust,typescript):
    differences=[]
    for name in NAMES:
        r=re.findall(r'#\[derive\(Serialize\)\]\s*#\[serde\(rename_all = "camelCase"\)\]\s*struct '+name+r'\s*\{([^{}]*)\}',rust)
        t=re.findall(r'\btype '+name+r'\s*=\s*\{([^{}]*)\}',typescript)
        if len(r)!=1 or len(t)!=1:
            raise ValueError("missing or ambiguous declaration: "+name)
        a=fields(r[0],",",rust_type,camel)
        b=fields(t[0],";",lambda v:re.sub(r"\s+","",v),lambda v:v)
        for key in sorted(a.keys()|b.keys()):
            if a.get(key)!=b.get(key):
                differences.append((name,key,a.get(key),b.get(key)))
    return tuple(differences)
