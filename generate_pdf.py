from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
import os
import pandas as pd
from pathlib import Path

def generate_pdf_report(report_dict, output_path="MEAL_Report.pdf"):
    print("🧾 Report Dict Structure Preview:")
    print("Year:", report_dict.get("year"))
    print("Sections Count:", len(report_dict.get("Sections", [])))

    year = report_dict["year"]
    raw_Sections = report_dict["Sections"]

    rendered_Sections = []

    def normalize_paths(paths):
        if not paths:
            return []
        if isinstance(paths, str):
            # Ensure the path exists and is absolute
            path = Path(paths)
            if not path.exists():
                print(f"⚠️ Warning: Image path does not exist: {path}")
                return []
            return [str(path.resolve())]
        elif isinstance(paths, (list, tuple)):
            valid_paths = []
            for p in paths:
                path = Path(p)
                if path.exists():
                    valid_paths.append(str(path.resolve()))
                else:
                    print(f"⚠️ Warning: Image path does not exist: {path}")
            return valid_paths
        return []

    for i, sec in enumerate(raw_Sections):
        print(f"Section {i+1}: {sec.get('title')}")
        
        # Process images
        image_paths = normalize_paths(sec.get("image_path", []))
        print(f"Found {len(image_paths)} images for this section")

        # Process table data
        if isinstance(sec.get("table"), list) and len(sec["table"]) > 0:
            df = pd.DataFrame(sec["table"])
            table_html = df.to_html(index=False, classes="table-bordered")
        else:
            table_html = "<p><i>No data table available.</i></p>"

        rendered_Sections.append({
            "title": f"{i+1}. {sec['title']}",
            "description": sec.get("description", ""),
            "images": image_paths,
            "table_html": table_html
        })

    # Load template
    env = Environment(loader=FileSystemLoader("templates"))
    try:
        template = env.get_template("report_template.html")
    except Exception as e:
        print("❌ Template loading failed:", e)
        return

    # Render HTML
    html_out = template.render(
        year=year,
        sections=rendered_Sections
    )

    # Save HTML for debugging
    with open("preview.html", "w") as f:
        f.write(html_out)

    # Generate PDF with proper base_url
    HTML(
        string=html_out,
        base_url=str(Path().resolve())  # Use current directory as base
    ).write_pdf(output_path)

    print(f"✅ PDF generation complete: {output_path}")