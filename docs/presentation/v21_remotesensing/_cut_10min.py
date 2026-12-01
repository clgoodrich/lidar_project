"""Cut v21 (45 slides) to a 10-minute talk: title + 11 content slides + references.
Run: python docs/presentation/v21_remotesensing/_cut_10min.py
Output: docs/presentation/v21_remotesensing/RemoteSensing_option2_v21_10min.pptx"""
from pathlib import Path
from pptx import Presentation
D = Path(__file__).resolve().parent
KEEP = [1, 3, 9, 19, 20, 30, 33, 34, 35, 37, 38, 39, 43]   # v21 slide numbers
p = Presentation(D / "RemoteSensing_option2_v21.pptx")
lst = p.slides._sldIdLst
ids = list(lst)
for i, sid in enumerate(ids, 1):
    if i not in KEEP:
        p.part.drop_rel(sid.rId)
        lst.remove(sid)
out = D / "RemoteSensing_option2_v21_10min.pptx"
p.save(out)
print("saved", out, len(p.slides), "slides", round(out.stat().st_size / 1e6, 1), "MB")
