from meal_report import MEAL_report
from generate_pdf import generate_pdf_report

report_dict = MEAL_report(2025)
generate_pdf_report(report_dict, output_path="MEAL_Report_2025.pdf")