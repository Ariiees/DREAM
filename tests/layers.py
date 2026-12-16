"""Keep system and baseline modules independently importable."""
import ast
from pathlib import Path

root=Path(__file__).resolve().parents[1]
count=0
for directory in ("dream","baselines"):
    for file in sorted((root/directory).rglob("*.py")):
        count+=1
        for node in ast.walk(ast.parse(file.read_text())):
            names=[]
            if isinstance(node,ast.Import):
                names=[a.name for a in node.names]
            elif isinstance(node,ast.ImportFrom):
                names=[node.module or ""]
            elif isinstance(node,ast.Call) and (getattr(node.func,"id",None)=="__import__" or
                                               getattr(node.func,"attr",None)=="import_module"):
                if node.args and isinstance(node.args[0],ast.Constant):
                    names=[str(node.args[0].value)]
            for name in names:
                if name.split(".")[0] in ("evaluation","paper","results","experiments"):
                    raise AssertionError((file,node.lineno,name))
assert count>0
print(count,"system and control modules checked")
