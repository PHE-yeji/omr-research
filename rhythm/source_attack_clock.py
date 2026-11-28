"""Prepare separate source geometry for conservative chord-attack scheduling.

Lobe proposals and their new head IDs are local to this pass. Existing output
passes retain their own geometry; no unaccepted lobe changes an earlier score.
"""
import cv2
from source_chord_lobes import augment
from beam_graph import detect
from beam_groups import consolidate
from source_mixed_attack_clock import plan as schedule,apply

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    gray=cv2.imread(str(image),0);seg=augment(gray,segmentation,beams['unit']);raw=detect(gray,seg);fresh=consolidate(gray,raw)
    proposal=schedule(image,primary,tokens,seg,fresh,spans,glyph_model)
    return {**proposal,'local_chord_segmentation':seg,'local_beams':fresh,'input_geometry_mutated':False,'source_values_and_simultaneous_columns_used':True}
