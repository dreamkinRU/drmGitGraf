"""Compare explicit typed contracts; static declarations are not runtime evidence."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Contract:
    name: str
    arguments: tuple
    result: str

def compare_contracts(rust, typescript):
    def index(rows):
        result = {}
        for row in rows:
            if not isinstance(row, Contract) or not row.name or row.name in result:
                raise ValueError("invalid or duplicate command")
            if not row.result or any(not isinstance(a,tuple) or len(a)!=2 or not all(isinstance(v,str) and v for v in a) for a in row.arguments):
                raise ValueError("invalid typed signature")
            if len({a[0] for a in row.arguments}) != len(row.arguments):
                raise ValueError("duplicate argument")
            result[row.name] = (tuple(sorted(row.arguments)),row.result)
        return result
    a,b=index(rust),index(typescript)
    return tuple(sorted(name for name in a.keys() | b.keys() if a.get(name)!=b.get(name)))
