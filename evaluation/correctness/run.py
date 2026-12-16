"""§6.1. Test source order, complete serialized messages, clocks and recorded files."""
from dream.verify import verify
from evaluation.common import execute
from evaluation.common.archives import build_all

def measure(src,name,path,args,dest):
    arms,_=build_all(src,name,path,args.profiles,args.refit,args.per_topic is None)
    for profile,row in arms.items():
        if profile in ("default","max","direct-max"):
            check=verify(src,path/profile)
            if check["ordered_sha256"]!=row["ordered_sha256"]:
                raise ValueError("Independent reopen changed the ordered digest")
            row["source_verification"]=check
    return dict(arms=arms)

if __name__=="__main__":
    execute(__file__,measure)
