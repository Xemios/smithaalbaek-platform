from __future__ import annotations

from pathlib import Path
import weasyprint

TARGETS = [
    ("template.html", "Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf"),
    ("template-en.html", "Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf"),
    ("template-engineering-en.html", "Calvin-Smith-Aalbaek-Engineering-EN.pdf"),
    ("template-automation-da.html", "Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf"),
]


def main() -> None:
    pdf_dir = Path(__file__).parent
    for template_name, pdf_name in TARGETS:
        html_path = pdf_dir / template_name
        out_path = pdf_dir / pdf_name
        doc = weasyprint.HTML(filename=str(html_path)).render()
        page_count = len(doc.pages)
        doc.write_pdf(str(out_path))
        print(f"Generated {out_path.name} ({page_count} page(s), {out_path.stat().st_size} bytes)")
        if page_count != 1:
            raise SystemExit(
                f"ERROR: Expected strictly 1 page for {out_path.name}, got {page_count} pages!"
            )


if __name__ == "__main__":
    main()
