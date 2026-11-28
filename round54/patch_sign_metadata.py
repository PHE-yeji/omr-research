from pathlib import Path
p=Path(__file__).resolve().parent/'source_tie_sign_exclusion.py';s=p.read_text();old="'head_kind_competed_hollow_and_filled':True,";assert old in s;s=s.replace(old,"'head_kind_competed_hollow_and_filled':True,'positively_owned_pixel_exclusions':owned_exclusions,");p.write_text(s)
