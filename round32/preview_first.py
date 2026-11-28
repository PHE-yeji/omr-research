from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32';OUT.mkdir(exist_ok=True)
with fitz.open(ROOT/'round29/unseen-op55no2/chopin-nocturne-op55-2.pdf')as doc:
    page=doc[0];page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(OUT/'first-page-preview.png');print({'pages':len(doc),'first_page_size':list(page.rect)})
