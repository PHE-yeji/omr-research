"""Keep the complete context-preserving export with the source numeral veto."""
import crossstaff_clock_export as owning
from source_crossstaff_clock_v2 import plan

def apply(*args,**kwargs):
    saved=owning.replan
    try:
        owning.replan=plan
        return owning.apply(*args,**kwargs)
    finally:owning.replan=saved
