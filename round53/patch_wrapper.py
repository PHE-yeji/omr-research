from pathlib import Path
p=Path(__file__).resolve().parents[1]/'run_source_supported.py';s=p.read_text()
old="ap.add_argument('--no-lane-clock',action='store_true');a=ap.parse_args()";new="ap.add_argument('--no-lane-clock',action='store_true');ap.add_argument('--no-chord-clock',action='store_true');a=ap.parse_args()";assert old in s;s=s.replace(old,new)
old="'source_lane_clock_enabled':not a.no_lane_clock,";new="'source_lane_clock_enabled':not a.no_lane_clock,'source_stem_chord_enabled':not a.no_chord_clock,";assert old in s;s=s.replace(old,new);p.write_text(s)
