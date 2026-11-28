"""Reusable stdlib-only CLI for verified existing continuation tag order."""
import argparse
import json
from pathlib import Path

from source_verified_tie_order import plan,apply

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
if args.output.exists():parser.error('Use a new output path; preserve original results.')
args.output.parent.mkdir(parents=True,exist_ok=True);proof=plan(args.input);audit=apply(proof,args.input,args.output);args.output.with_suffix('.tie-order-audit.json').write_text(json.dumps({'plan':proof,'audit':audit},indent=2));print(json.dumps({'candidate':str(args.output.resolve()),'changes':len(audit['changes']),'review_items':len(proof['review']),'only_existing_continuation_order_changed':True},indent=2))
