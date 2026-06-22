from meal_module import logic_impact_level, plot_employment_metrics, StrategicObjectivesLogic, LogicShortTermOutcomes, Outputs, Activities, Monitoring, AHEEN_DRS_MEALDashboard
import os
import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
import openai
from openai import OpenAIError, RateLimitError
from openai import OpenAI

from io import StringIO
import sys



# Load environment variables
load_dotenv()

# Secure DB and API setup
engine = create_engine(os.getenv("DB_URL"))
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)


def MEAL_report(year, save_dir="MEAL_Reports"):
    """
    Generates MEAL Report for a given year.

    Parameters:
    - year (int): The reporting year
    - save_dir (str): Directory to save outputs (data, figures, metadata)

    Returns:
    - report_dict (dict): Collected outputs for later PDF reporting
    """
    os.makedirs(save_dir, exist_ok=True)
    report = {
        "year": year,
        "Sections": []
    }

    # === Core Logic Functions (Logical Framework) ===
    # Section 1: Impact
    impact_data = logic_impact_level()

    # Process Workforce Integration
    if "workforce_integration" in impact_data:
        wf = impact_data["workforce_integration"]
        data_df = wf["data"]

        # Save CSV
        data_path = os.path.join(save_dir, f"workforce_integration_{year}.csv")
        data_df.to_csv(data_path, index=False)

        # # Save figure
        # fig_path = os.path.join(save_dir, f"employment_rate_{year}.png")
        # wf["visualization"].savefig(fig_path)
        # plt.close()

        fig_path = "MEAL_Reports/Impact/employment_rate.png"

        report["Sections"].append({
            "title": "Workforce Integration",
            "description": "Integration of Refugee and Displaced Persons (RDPs) into the workforce.",
            "image_path": fig_path,
            "table": data_df.to_dict(orient="records")
        })

    # Process Quality of Life
    if "quality_of_life" in impact_data:
        qol = impact_data["quality_of_life"]
        report["Sections"].append({
            "title": "Quality of Life",
            "description": qol.get("note", "Improvement in quality of life through education and employment."),
            "image_path": None,
            "table": None
        })
    else:
        print("ℹ️ Quality of Life data not available in impact_data.")

    
    # Section 2: Strategic Objectives
    # Initialize and run
    so_logic = StrategicObjectivesLogic(engine, total_bursaries=50, policy_count=None)
    results = so_logic.run_all()

    # Optionally convert results to a dataframe (if flat structure)
    so_df = pd.DataFrame([
        {"Objective": so, "Metric": k, "Value": v}
        for so, metrics in results.items()
        for k, v in metrics.items()
    ])

    report["Sections"].append({
    "title": "Strategic Objectives",
    "description": "Evaluation of key strategic objectives including bursaries, policy influence, and reach.",
    "image_path": None,
    "table": so_df.to_dict(orient="records")
    })

    # Section 3: Short-Term Outcomes
    sto_logic = LogicShortTermOutcomes(engine)
    sto_results = sto_logic.run_all()
    # --- STO 1 Subsection ---
    report["Sections"].append({
        "title": "Digital vs On-Campus Course Access",
        "description": "Analysis of digital vs on-campus courses, and distribution by university.",
        "image_path": sto_results["STO_1_figures"]["bar"],  # main visualization
        "table": sto_results["STO_1_summary"].to_dict(orient="records")
    })

    report["Sections"].append({
    "title": "Course Mode Breakdown",
    "description": "Pie chart showing proportion of digital vs on-campus courses.",
    "image_path": sto_results["STO_1_figures"]["pie"],
    "table": sto_results["STO_1_university_breakdown"].to_dict(orient="records")
    })

    # --- STO 3 Subsection ---
    report["Sections"].append({
        "title": "STO 3: Scholarship and Mentorship Baseline",
        "description": "Tracking scholars in A&E, SEL, and RRM programs in 2024.",
        "image_path": sto_results["STO_3_figures"]["scholar_bar"],
        "table": sto_results["STO_3_summary"].to_dict(orient="records")
    })

    # Section 4: Outputs
    # Capture output
    old_stdout = sys.stdout
    new_stdout = StringIO()
    sys.stdout = new_stdout

    outputs = Outputs(engine)
    output_trend_df = outputs.run_all_outputs(start_year=2024, end_year=2025)

    # Restore stdout
    sys.stdout = old_stdout
    output_text = new_stdout.getvalue()

    # Make sure the image is actually saved during `run_all_outputs`
    image_path = "MEAL_Reports/Training_Trends/training_trends_dual_axis.png"
    description = output_text  # This now contains all the printed output

    # Add to report
    report["Sections"].append({
        "title": "Outputs", 
        "description": description,  
        "image_path": image_path,
        "table": output_trend_df.to_dict(orient="records")
    })

    # Section 5: Activities
    activities = Activities(engine)
    activities_data = activities.run_all()
    
    # Extract outputs
    summary_5_df, detailed_5_df = activities_data["Activities_5"]
    summary_6_df, trends_6_df = activities_data["Activities_6"]

    activities_images = ["MEAL_Reports/Activities_5/learning_hub_access_Diploma CI_2.png",
                             "MEAL_Reports/Activities_5/learning_hub_access_DIPLOMA IN DISASTER MANAGEMENT_1.png",
                             "MEAL_Reports/Activities_5/learning_hub_access_DIPLOMA IN IT_1.png",
                             "MEAL_Reports/Activities_6/faculty_certification_trends.png"]
    
    
    report["Sections"].append({
    "title": "Activities: Learning Hub Access",
    "description": "Summary of % access to Learning Hubs by enrolled students across diplomas.",
    "image_path": activities_images[:3],
    "table": summary_5_df.to_dict(orient="records")
    })

    report["Sections"].append({
        "title": "Activities: Faculty Certification",
        "description": "Faculty digital certification trends and completion rates from 2024 onwards.",
        "image_path": [activities_images[-1]],
        "table": trends_6_df.to_dict(orient="records")
    })
    
    # Section 6: Monitoring
    monitor = Monitoring(engine, openai_client=client)
    monitoring_results = monitor.run_all_pillars(ai_assist=True)

    # Flatten the dict into a list of rows
    flat_monitoring_data = []
    for pillar, metrics in monitoring_results.items():
        for metric, value in metrics.items():
            flat_monitoring_data.append({
                "Pillar": pillar,
                "Metric": metric,
                "Value": value
            })

    monitoring_df = pd.DataFrame(flat_monitoring_data)
    report["Sections"].append({
        "title": "Monitoring",
        "description": "Monitoring and evaluation activities conducted in the reporting period.",
        "image_path": None,  # No specific image for monitoring
        "table": monitoring_df.to_dict(orient="records")
    })

    # Section 7: AHEEN DRS MEAL Dashboard
    dashboard = AHEEN_DRS_MEALDashboard(engine, client)
    
     # Run any analysis
    coverage = dashboard.get_scholarship_coverage()
    df_completion = dashboard.get_completion_status_stats()
    dashboard.plot_completion_status_pie(df_completion)
    
    
    impact_summaries = dashboard.fetch_all_impact_summaries()
    feedback_list = dashboard.fetch_all_feedback()
    df_courses = dashboard.fetch_relevant_courses()
    dashboard.plot_pillar_distribution(df_courses)
    dashboard.get_equity_metrics()

    
    dashboard_images = ["MEAL_Reports/Monitoring/completion_status_pie.png",
                        "MEAL_Reports/Monitoring/equity_metrics.png",
                        "MEAL_Reports/Monitoring/pillar_distribution.png",]                      
    
    # Add section to report
    report["Sections"].append({
        "title": "AHEEN DRS MEAL Dashboard",
        "description": "Dashboard metrics and insights for the AHEEN DRS program, including completion, equity, and thematic coverage.",
        "image_path": dashboard_images,
        "table": coverage.to_dict(orient="records") if hasattr(coverage, 'to_dict') else []
    })


    print(report.keys())
    print(report["Sections"][0].keys())

    print(f"✅ Assembled {len(report['Sections'])} sections into the MEAL report.")
    for s in report["Sections"]:
        print(f"- {s['title']}")


    
    return report



