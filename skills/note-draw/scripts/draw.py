"""Render the algorithm atlas or a single case into a chosen asset directory."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import quote

from note_draw import Plan
from note_draw.attention import flash
from note_draw.geometry import plane, spatial
from note_draw.gpu import gemm, hardware
from note_draw.numeric import algebra, methods
from note_draw.systems import neural, trees, distributed

GROUPS = {
    algebra:"la01 la02 la03 la04 la05",
    methods:"nm01 nm02 nm03 nm04",
    plane:"cg01 cg02 cg03 cg04 cg05",
    spatial:"3d01 3d02 3d03 3d04 3d05",
    gemm:"gpu01",hardware:"gpu02 gpu03 gpu04",
    neural:"ai01 ai02 ai03 ai05",flash:"ai04",
    trees:"ds01 ds02", distributed:"dc01 dc02",
}
CASES=sorted(key for group in GROUPS.values() for key in group.split())

def pages(case,config=None):
    counts=Counter()
    for build,ids in GROUPS.items():
        if case!="all" and case not in ids.split():continue
        if build is gemm and config is not None:
            if not isinstance(config,dict) or not {"m","n","k"}<=config.keys() or config.keys()-{"m","n","k","focus"}:
                raise ValueError("spec requires m, n, k arrays and optional focus [i,j]")
            focus=config.get("focus")
            if focus is not None and (not isinstance(focus,list) or len(focus)!=2 or not all(type(v)==int for v in focus)):raise ValueError("focus must be [i,j]")
            stream=gemm(Plan.make(config["m"],config["n"],config["k"]),focus)
        else:stream=build()
        for p in stream:
            key=p.key.partition("/")[0].replace(" ","").lower()
            if key not in ids.split():raise ValueError(f"unregistered page {key}")
            if case not in ("all",key):continue
            counts[key]+=1
            yield f"{key}-{counts[key]:02d}",p
    if not counts:raise ValueError("no matching page")

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case",choices=CASES+["all"])
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--spec",type=Path,help="gpu01 JSON: m,n,k partitions and optional focus [i,j]")
    parser.add_argument("--formats",nargs="+",choices=["svg","png","pdf"],default=["svg","png"])
    parser.add_argument("--prefix",default="")
    parser.add_argument("--proof",type=Path)
    parser.add_argument("--relative-to",type=Path,help="print Markdown relative to this note file")
    parser.add_argument("--force",action="store_true",help="replace matching generated files")
    args=parser.parse_args(argv)
    if args.spec and args.case!="gpu01":parser.error("--spec is for gpu01 only")
    if not re.fullmatch(r"[\w-]*",args.prefix):parser.error("invalid prefix")
    if args.relative_to and not {"svg","png"}.intersection(args.formats):parser.error("Markdown needs svg or png")
    config=json.loads(args.spec.read_text(encoding="utf-8-sig")) if args.spec else None
    if args.spec and config is None:parser.error("empty spec")
    # Render before publishing so a failing audit or name conflict leaves assets untouched.
    with tempfile.TemporaryDirectory() as tmp:
        pending=[]
        messages=[]
        for key,p in pages(args.case,config):
            stem=args.prefix+key
            base=Path(tmp)/stem
            p.save(base,args.formats,Path(tmp) if args.proof else None)
            for ext in dict.fromkeys(args.formats):
                src=base.with_suffix("."+ext)
                pending.append((src,args.out/src.name))
            if args.proof:
                src=base.with_suffix(".proof.png")
                pending.append((src,args.proof/src.name))
            if args.relative_to:
                ext="svg" if "svg" in args.formats else "png"
                target=args.out/(stem+"."+ext)
                rel=Path(os.path.relpath(target,args.relative_to.parent)).as_posix()
                messages.append(f"![{p.fig.texts[1].get_text()}]({quote(rel,safe='/.-_')})")
            else:messages.append(str(args.out/stem))
        for _,dst in pending:
            if dst.is_symlink() or dst.exists() and (not args.force or not dst.is_file()):raise FileExistsError(dst)
        for src,dst in pending:
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open("wb" if args.force else "xb") as file:file.write(src.read_bytes())
        print("\n".join(messages))

if __name__=="__main__":
    try:main()
    except (ValueError,TypeError,IndexError,OSError,UserWarning) as exc:sys.exit(f"note-draw: {exc}")
