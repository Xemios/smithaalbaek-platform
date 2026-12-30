from __future__ import annotations

from pathlib import Path
import weasyprint


def main() -> None:
    pdf_dir = Path(__file__).parent
    html_path = pdf_dir / "template.html"
    out_path = pdf_dir / "Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf"
    doc = weasyprint.HTML(filename=str(html_path)).render()
    page_count = len(doc.pages)
    doc.write_pdf(str(out_path))
    print(f"Generated {out_path} ({page_count} page(s))")
    if page_count != 1:
        raise SystemExit(f"ERROR: Expected strictly 1 page, got {page_count} pages!")


if __name__ == "__main__":
    main()
