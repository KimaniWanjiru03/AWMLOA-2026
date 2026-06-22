
# === Imports and Setup ===

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import create_engine
from dotenv import load_dotenv
import os
from textwrap import wrap
from datetime import datetime, timedelta
from collections import Counter
import openai
from openai import OpenAIError, RateLimitError
from openai import OpenAI

import io
import sys

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Secure DB and API setup
engine = create_engine(os.getenv("DB_URL"))
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

# === Core Logic Functions ===

def logic_impact_level():
    """
    Extracts, analyzes and visualizes Impact-level metrics from the Logic Framework
    Returns: Dictionary containing DataFrames and plots for each indicator
    """
    results = {}

    # 1. Workforce Integration Metric (Quantitative): Number of graduates that got employed
    workforce_df = pd.read_sql("""
        SELECT 
        COUNT(*) AS total_students,
        COUNT(employment_date) AS employed_count,
        COUNT(employment_date) * 100.0 / COUNT(*) AS employment_rate
        FROM higher_education.students  
    """, engine)

    results['workforce_integration'] = {
        'data': workforce_df,
        'visualization': plot_employment_metrics(workforce_df)
    }

    # 2. Quality of Life Metric (Placeholder for qualitative)
    results['quality_of_life'] = {
        'data': None,
        'note': "Qualitative data from RLOs will be integrated here"
    }

    return results


def plot_employment_metrics(df, save_dir="MEAL_Reports/Impact"):
    """Generates visualization for employment metrics"""
    os.makedirs(save_dir, exist_ok=True)
    plt.figure(figsize=(10, 6))

    # Current employment rate
    plt.bar(['Employment Rate'], 
            df['employment_rate'], 
            color=['#4C72B0'] if df['employment_rate'].iloc[0] > 50 else ['#DD8452'])

    # Reference lines
    plt.axhline(y=50, color='gray', linestyle='--', alpha=0.5)
    plt.axhline(y=75, color='green', linestyle=':', alpha=0.5, label='Target')

    # Annotations
    plt.text(0, df['employment_rate'].iloc[0] + 2, 
             f"{df['employment_rate'].iloc[0]:.1f}% of {df['total_students'].iloc[0]} RDPs",
             ha='center')

    plt.title("\n".join(wrap(
        "Impact: Sustainable Economic Integration of RDPs through Education and Employment", 
        60)))
    plt.ylabel("Percentage Employed")
    plt.ylim(0, 100)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{save_dir}/employment_rate.png")
    print(f"Saved employment rate plot to {save_dir}/employment_rate.png")
    # plt.show()
    plt.close()

    return plt.gcf()

# if __name__ == "__main__":
#     impact_results = logic_impact_level()
    
#     # Save outputs
#     impact_results['workforce_integration']['data'].to_csv("workforce_integration.csv")
#     impact_results['workforce_integration']['visualization'].savefig("employment_rate.png")
    
#     # Display results
#     print(impact_results['workforce_integration']['data'])
#     plt.show()

# === STRATEGIC OBJECTIVES ===

class StrategicObjectivesLogic:
    def __init__(self, engine, total_bursaries=50, policy_count=None):
        self.engine = engine
        self.total_bursaries = total_bursaries
        self.policy_count = policy_count
        self.current_year = 2025  # Modify as needed

    def logic_SO1(self):
        query_secondary = """
        SELECT participant_id, current_grade, start_date
        FROM athletics_education.participants
        """
        df = pd.read_sql(query_secondary, self.engine)

        valid_grades = ['Grade 7', 'Grade 8', 'Grade 9', 'Grade 10', 'Grade 11', 'Grade 12',
                        'Form 1', 'Form 2', 'Form 3', 'Form 4']
        df = df[df['current_grade'].isin(valid_grades)].copy()
        df['system'] = df['current_grade'].apply(lambda x: 'cbc' if 'Grade' in x else '844')
        df['level_number'] = df['current_grade'].str.extract(r'(\d+)').astype(int)

        def calculate_expected_completion(row):
            return self.current_year + (12 - row['level_number']) if row['system'] == 'cbc' else self.current_year + (4 - row['level_number'])

        df['expected_completion_year'] = df.apply(calculate_expected_completion, axis=1)
        df['actual_completion_year'] = 0  # Placeholder
        df['completed_on_time'] = df['expected_completion_year'] == df['actual_completion_year']

        completion_rate = df['completed_on_time'].sum() * 100.0 / len(df) if len(df) > 0 else 0

        query_tertiary = """
        SELECT student_id, progress
        FROM higher_education.students
        """
        df_tertiary = pd.read_sql(query_tertiary, self.engine)
        df_tertiary['transitioned'] = df_tertiary['progress'].str.upper() != 'US'
        transition_rate = df_tertiary['transitioned'].sum() * 100.0 / len(df_tertiary) if len(df_tertiary) > 0 else 0

        return {
            "completion_rate": round(completion_rate, 2),
            "transition_rate": round(transition_rate, 2)
        }

    def logic_SO2(self):
        query = """
        SELECT student_id, graduation_date, employment_date
        FROM higher_education.students
        """
        df = pd.read_sql(query, self.engine)
        df['graduation_date'] = pd.to_datetime(df['graduation_date'], errors='coerce')
        df['employment_date'] = pd.to_datetime(df['employment_date'], errors='coerce')
        df['employment_delay'] = (df['employment_date'] - df['graduation_date']).dt.days

        df_employed_timely = df[
            df['employment_date'].notna() &
            (df['employment_delay'] >= 0) &
            (df['employment_delay'] <= 365)
        ]
        timely_employment_rate = len(df_employed_timely) * 100.0 / len(df) if len(df) > 0 else 0

        return {
            "timely_employment_rate": round(timely_employment_rate, 2),
            "Number of employer partnerships": None  # Placeholder
        }

    def logic_SO3(self):
        query = """
        SELECT rlo_name, start_date
        FROM higher_education.rlo_mapping
        """
        df = pd.read_sql(query, self.engine)
        total_rlo_count = len(df)
        df_active = df[df['start_date'].notna()]
        active_rlo_list = df_active['rlo_name'].tolist()
        rlo_program_percentage = round(len(df_active) * 100.0 / total_rlo_count, 2) if total_rlo_count > 0 else 0

        return {
            "Number of national policies revised and implemented": self.policy_count,
            "% of RLOs managing HE/employment programs": rlo_program_percentage,
            "Active RLOs": active_rlo_list,
            "Total RLOs": total_rlo_count
        }

    def logic_SO4(self):
        query_a = """
        SELECT staff_id, completion_status
        FROM "AHEEN_DRS".training_outcome
        """
        query_b = """
        SELECT staff_id, status
        FROM "AHEEN_DRS".applications
        """
        df_a = pd.read_sql(query_a, self.engine)
        df_b = pd.read_sql(query_b, self.engine)

        df_completed = df_a[df_a['completion_status'].str.lower() == 'completed']
        unique_completed = df_completed['staff_id'].nunique()
        total_completed = len(df_completed)

        df_accepted = df_b[df_b['status'].str.lower() == 'accepted']
        accepted_count = len(df_accepted)
        bursary_coverage = round(accepted_count * 100.0 / self.total_bursaries, 2) if self.total_bursaries else 0

        return {
            "Unique staff who completed at least one course": unique_completed,
            "Total completed courses (all entries)": total_completed,
            "Accepted bursary applications": accepted_count,
            "Bursary usage (% accepted)": bursary_coverage,
            "Total bursaries available": self.total_bursaries
        }

    def run_all(self):
        return {
            "SO1": self.logic_SO1(),
            "SO2": self.logic_SO2(),
            "SO3": self.logic_SO3(),
            "SO4": self.logic_SO4()
        }
    

# # Initialize and run
# so_logic = StrategicObjectivesLogic(engine, total_bursaries=50, policy_count=None)
# results = so_logic.run_all()

# # Print results
# for so, output in results.items():
#     print(f"\n--- {so} Results ---")
#     for key, value in output.items():
#         print(f"{key}: {value}")


# === SHORT-TERM OUTCOMES ===
class LogicShortTermOutcomes:
    def __init__(self, engine):
        self.engine = engine
        self.university_name_map = {
            1: "University of Nairobi",
            2: "Kenyatta University",
            3: "City University of Mogadishu",
            4: "University of Juba",
            5: "Hope Africa University",
        }

    def STO_1(self, save_dir="MEAL_Reports/STO_1"):
        print("\n🔹 STO 1: Baseline Digital vs On-Campus Course Analysis")
        os.makedirs(save_dir, exist_ok=True)

        results = {}
        avenue_summary_df = pd.read_sql("""
            SELECT course_avenue, COUNT(*) AS total_courses
            FROM higher_education.diploma_degree_avenue
            GROUP BY course_avenue
        """, self.engine)

        university_breakdown_df = pd.read_sql("""
            SELECT university_id, course_avenue, COUNT(*) AS total_courses
            FROM higher_education.diploma_degree_avenue
            GROUP BY university_id, course_avenue
        """, self.engine)

        university_breakdown_df['university_name'] = university_breakdown_df['university_id'].map(self.university_name_map)

        # Pie chart
        pie_data = avenue_summary_df.set_index('course_avenue')['total_courses']
        pie_fig_path = os.path.join(save_dir, "digital_vs_oncampus_pie.png")
        pie_data.plot.pie(autopct='%1.1f%%', startangle=140, figsize=(6, 6), colors=['#4CAF50', '#FFC107'])
        plt.title("Digital vs On-Campus Courses (2024–2025)")
        plt.ylabel("")
        plt.tight_layout()
        plt.savefig(pie_fig_path)
        plt.close()
        # plt.show()

        # Bar chart
        bar_fig_path = os.path.join(save_dir, "course_avenue_by_university.png")
        plt.figure(figsize=(10, 6))
        sns.barplot(data=university_breakdown_df, x='university_name', y='total_courses',
                    hue='course_avenue', palette='Set2')
        plt.title("Course Avenue Breakdown by University (2024–2025)")
        plt.xlabel("University")
        plt.ylabel("Number of Courses")
        plt.xticks(rotation=30, ha='right')
        plt.tight_layout()
        plt.savefig(bar_fig_path)
        plt.close()
        print(f"Course avenue breakdown bar chart saved to: {bar_fig_path}")
        # plt.show()

        # Compile results
        results['digital_course_baseline'] = {
            'avenue_summary': avenue_summary_df,
            'university_breakdown': university_breakdown_df,
            'figures': {
                'pie': pie_fig_path,
                'bar': bar_fig_path
        }
        }

        return results['digital_course_baseline']


        # return {
        #     "summary": avenue_summary_df,
        #     "breakdown": university_breakdown_df
        # }

    def STO_3(self, save_dir="MEAL_Reports/STO_3"):
        print("\n🔹 STO 3: Scholarship and Mentorship Baseline Tracking (2024)")
        os.makedirs(save_dir, exist_ok=True)

        # A&E
        ae_df = pd.read_sql("""
            SELECT participant_id, school, start_date
            FROM athletics_education.participants
        """, self.engine)
        ae_df['is_ae'] = True
        ae_df['is_sel'] = True
        ae_df['is_rrm'] = False
        ae_df['source'] = 'A&E program'
        ae_df = ae_df.rename(columns={'participant_id': 'student_id'})
        ae_df['year'] = ae_df['start_date']

        # RRM
        rrm_df = pd.read_sql("""
            SELECT student_id, university_id, start_date
            FROM higher_education.students
            WHERE university_id = 4
        """, self.engine)
        rrm_df['is_ae'] = False
        rrm_df['is_sel'] = False
        rrm_df['is_rrm'] = True
        rrm_df['source'] = 'Higher Education'
        rrm_df = rrm_df.rename(columns={'university_id': 'school'})
        rrm_df['start_date'] = pd.to_datetime(rrm_df['start_date'], errors='coerce')
        rrm_df['year'] = rrm_df['start_date'].dt.year

        df_2024 = pd.concat([
            ae_df[['student_id', 'school', 'start_date', 'is_ae', 'is_sel', 'is_rrm', 'source', 'year']],
            rrm_df[['student_id', 'school', 'start_date', 'is_ae', 'is_sel', 'is_rrm', 'source', 'year']]
        ], ignore_index=True)

        df_2024.to_csv("scholarship_tracking_2024.csv", index=False)

        summary_df = df_2024.groupby('year')[['is_ae', 'is_sel', 'is_rrm']].sum().reset_index()
        summary_df.columns = ['year', 'A&E Scholars', 'SEL Scholars', 'RRM Scholars']
        summary_df['Total Scholars'] = summary_df[['A&E Scholars', 'SEL Scholars', 'RRM Scholars']].sum(axis=1)
        summary_df['A&E % Increase'] = summary_df['A&E Scholars'].pct_change() * 100
        summary_df['SEL % Increase'] = summary_df['SEL Scholars'].pct_change() * 100
        summary_df['RRM % Increase'] = summary_df['RRM Scholars'].pct_change() * 100
        summary_df['Total % Increase'] = summary_df['Total Scholars'].pct_change() * 100

        # Bar chart
        scholar_bar_fig_path = os.path.join(save_dir, "scholarship_mentorship_bar.png")
        summary_df.set_index('year')[['A&E Scholars', 'SEL Scholars', 'RRM Scholars']].plot(kind='bar')
        plt.title("Scholarship & Mentorship Coverage by Year")
        plt.ylabel("Number of Scholars")
        plt.xticks(rotation=0)
        plt.tight_layout()
        plt.savefig(scholar_bar_fig_path)
        print(f"Scholarship & Mentorship bar chart saved to: {scholar_bar_fig_path}")
        # plt.show()
        plt.close()

        return df_2024, summary_df, scholar_bar_fig_path

    def run_all(self):
        """
        Runs all STO analyses and prints summaries and plots.
        """
        print("📘 Running Logic Short-Term Outcome Analysis...\n")

        sto1_result = self.STO_1()
        df_2024, sto3_summary, scholar_bar_fig_path = self.STO_3()

        print("\n📌 STO 1 Summary:\n", sto1_result["avenue_summary"])
        print("\n📌 STO 1 University Breakdown:\n", sto1_result["university_breakdown"])
        print("\n📌 STO 3 Scholarship Summary:\n", sto3_summary)

        print("\n✅ Report complete.")

        return {
            "STO_1_summary": sto1_result["avenue_summary"],
            "STO_1_university_breakdown": sto1_result["university_breakdown"],
            "STO_1_figures": sto1_result["figures"],
            "STO_3_data": df_2024,
            "STO_3_summary": sto3_summary,
            "STO_3_figures": { "scholar_bar": scholar_bar_fig_path}  
        }


# # Step 1: Instantiate the class
# logic_outcomes = LogicShortTermOutcomes(engine)

# # Step 2: Run everything in one go
# report_short_term_outcomes = logic_outcomes.run_all()

# === OUTPUT ===

class Outputs:
    def __init__(self, engine, scholarship_csv_path="scholarship_tracking_2024.csv"):
        self.engine = engine
        self.scholarship_df = pd.read_csv(scholarship_csv_path)
        self.output_text = "" # to store printed output
        # self.scholarship_df['start_date'] = pd.to_datetime(self.scholarship_df['start_date'], errors='coerce')
        # print(self.scholarship_df.head())
        
    
    def _capture_output(self, func, *args, **kwargs):
        # Redirect stdout to capture print statements
        old_stdout = sys.stdout
        new_stdout = io.StringIO()
        sys.stdout = new_stdout
        
        # Call the function
        result = func(*args, **kwargs)
        
        # Restore stdout and save output
        sys.stdout = old_stdout
        self.output_text += new_stdout.getvalue()
        
        return result
    
    def _Output_1(self, year):
        return self._capture_output(self.Output_1, year)
    
    def Output_1(self, year):
        """
        Outputs the number of scholarships newly issued in a given year.

        For 2024, includes scholarships issued before or in 2024 (active as of 2024).
        For other years, only counts those newly issued in that year.
        """
        if year == 2024:
            count = self.scholarship_df[self.scholarship_df['year'] <= 2024].shape[0]
        else:
            count = self.scholarship_df[self.scholarship_df['year'] == year].shape[0]

        print(f"Output 1: A total of {count} scholarship(s) were issued in {year}.")
        return count
    
    def _Output_2(self, year):
        return self._capture_output(self.Output_2, year)

    def Output_2(self, year):
        """
        Reports faculty training metrics:
        1. Total trainings started in the specified year
        2. Total trainings completed in the specified year
        """
        query = """
            SELECT participant_id, start_date, end_date, completion_status
            FROM higher_education.adun_training_courses
            WHERE start_date IS NOT NULL
        """
        df = pd.read_sql(query, self.engine)
        df['start_date'] = pd.to_datetime(df['start_date'], errors='coerce')
        df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')
        df = df.dropna(subset=['start_date'])
        df['start_year'] = df['start_date'].dt.year
        df['end_year'] = df['end_date'].dt.year

        start_count = df[df['start_year'] == year].shape[0]
        completed_mask = (df['end_year'] == year) & (df['completion_status'].str.lower() == 'completed')
        completion_count = df[completed_mask].shape[0]

        print(f"Output 2: {start_count} faculty members started training in {year}.")
        print(f"Output 2: {completion_count} faculty members completed training in {year}.")

        return {
            'year': year,
            'trainings_started': start_count,
            'trainings_completed': completion_count
        }
    
    def _Output_4(self, year):
        return self._capture_output(self.Output_4_all_years, year)

    def Output_4_all_years(self, start_impl_year=2024, end_impl_year=2032):
        """
        Computes year-over-year % increase in digital trainings (started and completed),
        using March–Feb as the implementation year window.
        """
        query = """
            SELECT participant_id, start_date, end_date, completion_status
            FROM higher_education.adun_training_courses
            WHERE start_date IS NOT NULL
        """
        df = pd.read_sql(query, self.engine)
        df['start_date'] = pd.to_datetime(df['start_date'], errors='coerce')
        df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')

        year_data = []

        for year in range(start_impl_year, end_impl_year):
            start_window = pd.Timestamp(f"{year}-03-01")
            end_window = pd.Timestamp(f"{year+1}-02-28")

            started_count = df[(df['start_date'] >= start_window) & (df['start_date'] <= end_window)].shape[0]
            completed_count = df[
                (df['end_date'] >= start_window) & 
                (df['end_date'] <= end_window) & 
                (df['completion_status'].str.lower() == 'completed')
            ].shape[0]

            year_data.append({
                'implementation_year': f"{year}-{year+1}",
                'started_count': started_count,
                'completed_count': completed_count
            })

        year_df = pd.DataFrame(year_data)

        def compute_pct_increase(column):
            pct_change = [None]
            for i in range(1, len(year_df)):
                prev = year_df.loc[i-1, column]
                curr = year_df.loc[i, column]
                pct_change.append(None if prev == 0 else ((curr - prev) / prev) * 100)
            return pct_change

        year_df['started_pct_increase'] = compute_pct_increase('started_count')
        year_df['completed_pct_increase'] = compute_pct_increase('completed_count')

        non_zero_started = year_df[year_df['started_count'] > 0]
        if len(non_zero_started) >= 2:
            first = non_zero_started.iloc[0]['started_count']
            last = non_zero_started.iloc[-1]['started_count']
            overall_pct = ((last - first) / first) * 100
        else:
            overall_pct = None

        print("\nOutput 4 – Yearly Trainings and % Increases:")
        print(year_df.to_string(index=False))
        if overall_pct is not None:
            print(f"\nOverall % increase in trainings (started) from {non_zero_started.iloc[0]['implementation_year']} to {non_zero_started.iloc[-1]['implementation_year']}: {overall_pct:.2f}%")
        else:
            print("\nInsufficient data to compute overall % increase.")

        return year_df, overall_pct

    def plot_dual_axis_training_trends(self, year_df, save_dir="MEAL_Reports/Training_Trends"):
        """
        Plots dual-axis chart showing number of trainings (started & completed)
        and yearly % increase.
        """
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, "training_trends_dual_axis.png")
        fig, ax1 = plt.subplots(figsize=(14, 6))

        width = 0.4
        x = range(len(year_df))
        ax1.bar([i - width/2 for i in x], year_df['started_count'], width=width, label='Started', color='skyblue')
        ax1.bar([i + width/2 for i in x], year_df['completed_count'], width=width, label='Completed', color='lightgreen')

        ax1.set_ylabel("Number of Trainings")
        ax1.set_xlabel("Implementation Year")
        ax1.set_xticks(x)
        ax1.set_xticklabels(year_df['implementation_year'], rotation=45)
        ax1.legend(loc="upper left")

        ax2 = ax1.twinx()
        ax2.plot(x, year_df['started_pct_increase'], marker='o', linestyle='--', color='blue', label='% Increase (Started)')
        ax2.plot(x, year_df['completed_pct_increase'], marker='x', linestyle='--', color='green', label='% Increase (Completed)')
        ax2.set_ylabel("% Increase")
        ax2.legend(loc="upper right")

        plt.title("Digital Trainings: Count and % Increase (Started vs Completed)")
        plt.tight_layout()
        plt.grid(axis='x', linestyle='--', alpha=0.4)
        plt.savefig(save_path)
        plt.close()
        print(f"Training trends dual-axis chart saved to: {save_path}")
        # plt.show()

    def run_all_outputs(self, start_year=2024, end_year=2026):
        """
        Runs Output_1, Output_2 for selected years, Output_4_all_years, and plotting.
        """
        print("📘 Running Outputs Report...\n")

        for year in range(start_year, end_year + 1):
            self.Output_1(year)
            self.Output_2(year)

        year_df, overall_pct = self.Output_4_all_years()
        self.plot_dual_axis_training_trends(year_df)
        

        print("\n✅ Outputs report complete.")
        return year_df


# # Step 1: Instantiate the class
# outputs = Outputs(engine)

# # Step 2: Run the full report
# output_trend_df = outputs.run_all_outputs(start_year=2024, end_year=2025)
# output_trend_df

# === ACTIVITIES ===

class Activities:
    def __init__(self, engine, scholarship_csv_path="scholarship_tracking_2024.csv"):
        self.engine = engine
        self.scholarship_df = pd.read_csv(scholarship_csv_path)

    def Activities_1(self, year):
        """
        Output 1-style: Total scholarships newly issued in a given year.
        """
        if year == 2024:
            count = self.scholarship_df[self.scholarship_df['year'] <= 2024].shape[0]
        else:
            count = self.scholarship_df[self.scholarship_df['year'] == year].shape[0]

        print(f"Activities 1: A total of {count} scholarship(s) were issued in {year}.")
        return count

    def Activities_5(self, save_dir="MEAL_Reports/Activities_5"):
        """
        Computes % of RDP students accessing learning hubs + breakdowns & plots.
        """
        os.makedirs(save_dir, exist_ok=True)
        
        # --- Step 1 ---
        enrollment_df = pd.read_sql("""
            SELECT diploma_admitted AS course, COUNT(*) AS total_enrolled
            FROM higher_education.students
            WHERE university_id IN (1, 2)
            GROUP BY diploma_admitted
        """, self.engine)
        total_enrollment = enrollment_df['total_enrolled'].sum()

        # --- Step 2 ---
        attendance_df = pd.read_sql("""
            SELECT rlo_id, course, cohort, semester, attendance_date, no_ph
            FROM higher_education.learning_hub_access
        """, self.engine)
        attendance_df['attendance_date'] = pd.to_datetime(attendance_df['attendance_date'])

        # --- Step 3-4 ---
        grouped = attendance_df.groupby(['course', 'cohort', 'semester'])['no_ph'].mean().reset_index()
        grouped = grouped.rename(columns={'no_ph': 'avg_attendance'})
        merged = pd.merge(grouped, enrollment_df, on='course', how='left')
        merged['%_access'] = (merged['avg_attendance'] / merged['total_enrolled']) * 100

        # --- Step 5 ---
        def compute_pct(group):
            group = group.sort_values('semester')
            group['%_change_access'] = group['%_access'].pct_change().fillna(0)
            return group

        detailed_df = merged.groupby(['course', 'cohort']).apply(compute_pct).reset_index(drop=True)

        # --- Step 6 ---
        overall_avg_attendance = merged['avg_attendance'].sum()
        overall_pct_access = overall_avg_attendance / total_enrollment * 100

        summary_df = pd.DataFrame({
            'total_enrolled': [total_enrollment],
            'avg_attendance': [overall_avg_attendance],
            'overall_%_access': [overall_pct_access]
        })

        print("\nActivities 5 – Learning Hub Summary:")
        print(summary_df.to_string(index=False))

        # --- Step 7 ---
        for (course, cohort), group in detailed_df.groupby(['course', 'cohort']):
            fig, ax1 = plt.subplots(figsize=(10, 5))
            ax2 = ax1.twinx()

            sns.barplot(data=group, x='semester', y='avg_attendance', ax=ax1, color='lightblue')
            ax2.plot(group['semester'], group['%_access'], color='green', marker='o', label='% Access')
            ax2.plot(group['semester'], group['%_change_access']*100, color='red', linestyle='--', marker='x', label='% Change')

            ax1.set_ylabel('Avg Attendance')
            ax2.set_ylabel('% Access / % Change')
            ax1.set_title(f'Learning Hub Access: {course}, Cohort {cohort}')
            ax1.set_xlabel('Semester')
            ax2.legend(loc='upper left')
            plt.tight_layout()
            plt.savefig(f"{save_dir}/learning_hub_access_{course}_{cohort}.png")
            plt.close()
            print(f"Learning Hub access plot saved for {course}, Cohort {cohort}.")
            # plt.show()

        return summary_df, detailed_df

    def Activities_6(self, start_year=2024, end_year=2032, save_dir="MEAL_Reports/Activities_6"):
        """
        Computes % of faculty completing digital certification, with trends and visualizations.
        """
        os.makedirs(save_dir, exist_ok=True)
        df = pd.read_sql("""
            SELECT participant_id, start_date, end_date, completion_status
            FROM higher_education.adun_training_courses
        """, self.engine)

        df['start_date'] = pd.to_datetime(df['start_date'], errors='coerce')
        df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')
        df = df.dropna(subset=['start_date'])

        total_enrolled = df.shape[0]
        total_completed = df[
            (df['completion_status'].str.lower() == 'completed') &
            (df['end_date'].notnull())
        ].shape[0]
        pct_completion = (total_completed / total_enrolled) * 100 if total_enrolled else 0

        summary_df = pd.DataFrame({
            'total_enrolled': [total_enrolled],
            'total_completed': [total_completed],
            '%_completion': [pct_completion]
        })

        print("\nActivities 6 – Faculty Certification Summary:")
        print(summary_df.to_string(index=False))

        df['year'] = df['start_date'].dt.year
        df['completed_flag'] = (
            (df['completion_status'].str.lower() == 'completed') &
            (df['end_date'].notnull())
        )

        yearly_data = []
        for year in range(start_year, end_year):
            enrolled = df[df['year'] == year].shape[0]
            completed = df[(df['year'] == year) & (df['completed_flag'])].shape[0]
            pct = (completed / enrolled * 100) if enrolled > 0 else None
            yearly_data.append({
                'year': year,
                'enrolled': enrolled,
                'completed': completed,
                '%_completion': pct
            })

        trends_df = pd.DataFrame(yearly_data)

        def pct_change(col):
            result = [None]
            for i in range(1, len(trends_df)):
                prev = trends_df.loc[i-1, col]
                curr = trends_df.loc[i, col]
                result.append(((curr - prev) / prev) * 100 if prev else None)
            return result

        trends_df['enroll_pct_change'] = pct_change('enrolled')
        trends_df['complete_pct_change'] = pct_change('completed')

        print("\nYearly Certification Trends:")
        print(trends_df.to_string(index=False))

        save_path = os.path.join(save_dir, "faculty_certification_trends.png")
        fig, ax1 = plt.subplots(figsize=(12, 6))
        x = trends_df['year']

        ax1.bar(x - 0.2, trends_df['enrolled'], width=0.4, label='Enrolled', color='skyblue')
        ax1.bar(x + 0.2, trends_df['completed'], width=0.4, label='Completed', color='lightgreen')
        ax1.set_ylabel("Faculty Count")
        ax1.set_xlabel("Year")
        ax1.legend(loc='upper left')

        ax2 = ax1.twinx()
        ax2.plot(x, trends_df['%_completion'], color='darkgreen', marker='o', label='% Completion')
        ax2.set_ylabel("% Completion Rate")
        ax2.legend(loc='upper right')

        plt.title("Faculty Digital Certification Trends")
        plt.grid(axis='x', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()
        print(f"Faculty certification trends plot saved to: {save_path}")
        # plt.show()

        return summary_df, trends_df

    def run_all(self):
        """
        Runs all Activity functions in order and returns a complete report.
        """
        print("\n====== RUNNING ALL ACTIVITIES ======\n")
        results = {}
        results['Activities_1'] = {
            2024: self.Activities_1(2024),
            2025: self.Activities_1(2025)
        }
        results['Activities_5'] = self.Activities_5()
        results['Activities_6'] = self.Activities_6()
        print("\n====== COMPLETED ALL ACTIVITIES ======\n")
        return results


# activities = Activities(engine)
# activities_report = activities.run_all()

# === MONITORING ===

class Monitoring:
    def __init__(self, engine, openai_client=None):
        self.engine = engine
        self.client = openai_client

    def pillar_1(self):
        results = {}
        secondary_grades = [
            'Grade 7', 'Grade 8', 'Grade 9', 'Grade 10', 'Grade 11', 'Grade 12',
            'Form 1', 'Form 2', 'Form 3', 'Form 4'
        ]
        query_1 = f"""
            SELECT COUNT(*) AS enrolled_secondary
            FROM athletics_education.participants
            WHERE (current_grade) IN ({','.join(["'" + grade + "'" for grade in secondary_grades])})
        """
        enrolled_df = pd.read_sql(query_1, con=self.engine)
        results["Number of RDPs in secondary education"] = int(enrolled_df['enrolled_secondary'][0])

        so_logic = StrategicObjectivesLogic(self.engine)
        so1_results = so_logic.logic_SO1()
        results["% of RDP learners completing secondary education"] = so1_results.get("completion_rate", "Data not available")

        results["Number of teachers trained (inclusive + digital pedagogy)"] = "Planned – not yet commenced"
        return results

    def pillar_2(self):
        results = {}
        university_name_map = {
            1: "University of Nairobi",
            2: "Kenyatta University",
            3: "City University of Mogadishu",
            4: "University of Juba",
            5: "Hope Africa University",
        }

        so_logic = StrategicObjectivesLogic(self.engine)
        so1_results = so_logic.logic_SO1()
        transition_rate = so1_results.get("transition_rate", "Data not available")
        results["% of RDPs transitioning to tertiary education"] = round(transition_rate, 2) if isinstance(transition_rate, (float, int)) else transition_rate

        query_students = """
            SELECT student_id, start_date, progress, university_id, graduation_date
            FROM higher_education.students
        """
        query_progress = """
            SELECT student_id, quarter, progress
            FROM higher_education.student_quarterly_progress
        """
        df_students = pd.read_sql(query_students, self.engine)
        df_progress = pd.read_sql(query_progress, self.engine)
        total_students = len(df_students)
        retained_q1 = df_students[df_students['progress'].str.upper() != 'US']
        q1_retention_rate = round(len(retained_q1) * 100.0 / total_students, 2) if total_students > 0 else 0
        results["Q1 retention rate (%): overall"] = q1_retention_rate

        if not df_progress.empty:
            df_progress['progress'] = df_progress['progress'].str.upper()
            df_progress = df_progress.merge(df_students[['student_id', 'university_id']], on='student_id', how='left')
            unique_quarters = sorted(df_progress['quarter'].dropna().unique())
            quarter_label_map = {q: f"Q{i+2}" for i, q in enumerate(unique_quarters)}
            for uni_id in df_progress['university_id'].dropna().unique():
                df_uni = df_progress[df_progress['university_id'] == uni_id]
                enrolled_uni = df_students[df_students['university_id'] == uni_id]
                total_uni_students = len(enrolled_uni)
                uni_name = university_name_map.get(int(uni_id), f"University {int(uni_id)}")
                for q in unique_quarters:
                    df_q = df_uni[df_uni['quarter'] == q]
                    retained = df_q[df_q['progress'] != 'US']['student_id'].nunique()
                    retention_rate = round(retained * 100.0 / total_uni_students, 2) if total_uni_students > 0 else 0
                    label = quarter_label_map.get(q, str(q))
                    results[f"{uni_name} - {label} retention rate (%)"] = retention_rate

        today = pd.Timestamp.today()
        df_students['graduation_date'] = pd.to_datetime(df_students.get('graduation_date'), errors='coerce')
        df_graduated = df_students[
            df_students['graduation_date'].notna() &
            (df_students['graduation_date'] < today)
        ]
        graduation_rate = round(len(df_graduated) * 100.0 / total_students, 2) if total_students > 0 else 0

        results["Graduation rate (all universities)"] = graduation_rate
        results["Total Enrolled"] = total_students
        results["Total Graduated"] = len(df_graduated)
        return results

    def pillar_3(self, ai_assist=True):
        results = {}
        query = """
            SELECT student_id, graduation_date, employment_date, gender, work_contract_info
            FROM higher_education.students
        """
        df = pd.read_sql(query, self.engine)
        # df['graduation_date'] = pd.to_datetime(df['graduation_date'], errors='coerce')
        # df['employment_date'] = pd.to_datetime(df['employment_date'], errors='coerce')
        graduates = df[df['graduation_date'].notna()]
        employed = graduates[graduates['employment_date'].notna()]
        total_employed = len(employed)
        results["% of RDP graduates securing employment"] = round(total_employed * 100.0 / len(graduates), 2) if len(graduates) > 0 else "No data"

        if ai_assist and self.client and total_employed > 0:
            dignified_responses = []
            policy_responses = []
            finance_gender_responses = []

            for _, row in employed.iterrows():
                contract_text = row['work_contract_info'] or ""
                gender = row['gender'] or "Unspecified"

                dignified_prompt = self.prompt_dignified_work(contract_text)
                policy_prompt = self.prompt_refugee_friendly_policy(contract_text)
                finance_prompt = self.prompt_sustainable_financing(contract_text, gender)

                dignified_responses.append(self.query_openai(dignified_prompt))
                policy_responses.append(self.query_openai(policy_prompt))
                finance_gender_responses.append(self.query_openai(finance_prompt))

            dignified_count = Counter(dignified_responses).get("DIGNIFIED", 0)
            results["% of RDP employed in dignified work"] = round(dignified_count * 100.0 / total_employed, 2)
            results["Examples of dignified results"] = [r for r in dignified_responses if r == "DIGNIFIED"][:3]

            friendly_count = Counter(policy_responses).get("FRIENDLY", 0)
            results["% of employers adopting refugee-friendly policies"] = round(friendly_count * 100.0 / total_employed, 2)
            results["Examples of friendly responses"] = [r for r in policy_responses if r == "FRIENDLY"][:3]

            finance_results = [r for r in finance_gender_responses if "BENEFITED" in r]
            female_count = sum(1 for r in finance_results if "female" in r.lower())
            results["Proportion of female RDPs w/ sustainable financing"] = round(female_count * 100.0 / len(finance_results), 2) if finance_results else "No data"
            results["# Total sustainable finance beneficiaries (AI)"] = len(finance_results)
            results["# Female beneficiaries (AI)"] = female_count
        else:
            results["% of RDP employed in dignified work"] = "Pending AI review"
            results["% of employers adopting refugee-friendly policies"] = "Pending AI review"
            results["Proportion of female RDPs w/ sustainable financing"] = "Pending AI review"
        return results

    def pillar_4(self):
        results = {}
        query_students = """
            SELECT student_id, gender
            FROM higher_education.students
        """
        df = pd.read_sql(query_students, self.engine)
        total_students = len(df)
        num_females = len(df[df['gender'].str.upper() == 'F']) if 'gender' in df.columns else 0
        female_pct = round((num_females * 100.0 / total_students), 2) if total_students > 0 else "No data"

        results["% of female RDPs in tertiary education"] = female_pct
        results["Total students"] = total_students
        results["Total female students"] = num_females
        results["Number of PWDs accessing assistive learning support"] = "Pending data (no PWDs registered yet)"
        results["Number of gender & disability audits conducted"] = "Planned – not yet commenced"
        return results

    def query_openai(self, prompt, model="gpt-4", temperature=0.2):
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"ERROR: {e}"

    def prompt_dignified_work(self, text):
        return f"""
            You are an employment and labour rights expert familiar with refugee labour laws in East Africa.
            Below is a contract description for a graduate:
            {text}
            Based on this, determine if the job is **dignified** using these criteria:
            - Contract stability (not casual, not exploitative)
            - Fair wages
            - Safe working conditions
            - Reasonable working hours
            - Respect of labour rights
            Respond only with:
            - \"DIGNIFIED\" if it meets most criteria,
            - \"NOT DIGNIFIED\" if it doesn't,
            - \"UNCLEAR\" if there is not enough information.
        """

    def prompt_refugee_friendly_policy(self, text):
        return f"""
            You are assessing whether an employer follows **refugee-friendly labour policies** based on their employment contract text.
            Below is the employer's job contract excerpt:
            {text}
            Identify if the employer supports refugee inclusion through any of the following:
            - Explicit mention of inclusive hiring
            - Work permits support
            - Non-discrimination statements
            - Cultural sensitivity or refugee support programs
            Return just:
            - \"FRIENDLY\"
            - \"NOT FRIENDLY\"
            - \"UNCLEAR\"
        """

    def prompt_sustainable_financing(self, text, gender):
        return f"""
            You are reviewing a job offer for signs of **sustainable financing benefits**, like:
            - Microfinance access
            - Loan forgiveness
            - Education funding
            - Job-linked financing
            - Long-term stability mechanisms
            Below is the contract text:
            {text}
            Based on the content, say:
            - \"BENEFITED\" if such support is mentioned
            - \"NOT BENEFITED\" if clearly missing
            - \"UNCLEAR\" if not sure
            Also, this graduate identifies as {gender}.
            Return your response in this format:
            Gender: {gender}, Financing: <BENEFITED / NOT BENEFITED / UNCLEAR>
        """

    def run_all_pillars(self, ai_assist=True):
        all_results = {
            "Pillar 1: Secondary Education Retention & Completion": self.pillar_1(),
            "Pillar 2: Transition to & Completion of Tertiary Education": self.pillar_2(),
            "Pillar 3: Transition to Dignified & Fulfilling Work": self.pillar_3(ai_assist=ai_assist),
            "Pillar 4: Gender and Disability Inclusion": self.pillar_4()
        }

        for title, result in all_results.items():
            print(f"\n--- {title} ---")
            for key, value in result.items():
                if isinstance(value, float):
                    print(f"{key}: {value:.2f}%")
                elif isinstance(value, list):
                    print(f"{key}: {', '.join(value)}")
                else:
                    print(f"{key}: {value}")

        return all_results

# monitor = Monitoring(engine, openai_client=client)
# monitor.run_all_pillars(ai_assist=True)  # or False if you want to skip OpenAI prompts

# === AHEEN-DRS ===

class AHEEN_DRS_MEALDashboard:
    def __init__(self, engine, client):
        self.engine = engine
        self.client = client

    def get_scholarship_coverage(self):
        query = """
            SELECT s.gender, s.work_station, s.role_title,
                COUNT(a.application_id) AS total_applicants,
                SUM(CASE WHEN a.status = 'Accepted' THEN 1 ELSE 0 END) AS accepted_slots
            FROM "AHEEN_DRS".applications a
            JOIN "AHEEN_DRS".staff s ON a.staff_id = s.staff_id
            GROUP BY s.gender, s.work_station, s.role_title
            ORDER BY s.gender, s.work_station, s.role_title;
        """
        return pd.read_sql(query, self.engine)
    
    def get_completion_status_stats(self):
        # Query updated to use completion_status directly
        query = """
            WITH status_counts AS (
                SELECT
                    LOWER(TRIM(completion_status)) AS status,
                    COUNT(*) AS count
                FROM "AHEEN_DRS".training_outcome
                GROUP BY LOWER(TRIM(completion_status))
            ),
            accepted_total AS (
                SELECT COUNT(*) AS total
                FROM "AHEEN_DRS".applications
                WHERE status = 'Accepted'
            )
            SELECT 
                sc.status,
                sc.count,
                at.total,
                ROUND(sc.count * 100.0 / NULLIF(at.total, 0), 2) AS percentage
            FROM status_counts sc
            CROSS JOIN accepted_total at
        """
        df = pd.read_sql(query, self.engine)
        # print(df.head())
        # Add 'not_started' if there is a gap
        total_recorded = df['count'].sum()
        total_expected = df['total'].iloc[0]
        not_started = total_expected - total_recorded

        if not_started > 0:
            df = pd.concat([df, pd.DataFrame([{
                "status": "not_started",
                "count": not_started,
                "total": total_expected,
                "percentage": round(not_started * 100.0 / total_expected, 2)
            }])], ignore_index=True)

        return df


    def plot_completion_status_pie(self, df, save_dir="MEAL_Reports/Monitoring"):
        os.makedirs(save_dir, exist_ok=True)
        plt.figure(figsize=(8, 6))
        plt.pie(
            df['count'],
            labels=df['status'].str.capitalize(),
            autopct='%1.1f%%',
            colors=plt.cm.Pastel2.colors,
            startangle=140
        )
        plt.title("Training Completion Status Distribution")
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, "completion_status_pie.png"))
        print("Completion status pie chart saved to:", os.path.join(save_dir, "completion_status_pie.png"))
        plt.close()
        # plt.show()

        return df[['status', 'count', 'percentage']]  # return summary table for reporting


    def fetch_all_impact_summaries(self):
        query = """
            SELECT impact_summary
            FROM "AHEEN_DRS".training_outcome
            WHERE impact_summary IS NOT NULL AND LENGTH(TRIM(impact_summary)) > 20
        """
        df = pd.read_sql(query, self.engine)
        return df["impact_summary"].tolist()

    def summarize_all_impact_summaries(self, summaries):
        prompt = f"""
        You are a MEAL analyst reviewing staff training impact. Below is a list of training impact summaries from different staff members:

        {chr(10).join(f"{i+1}. {s}" for i, s in enumerate(summaries))}

        Please:
        1. Provide a single overall impact score from 0 (no impact) to 1 (transformative impact).
        2. Write a short qualitative summary of the main impact themes.
        3. Suggest 2–3 specific areas for improvement.

        Respond in the format:
        Score: <float>
        Summary: <impact summary>
        Suggestions: <list of improvement suggestions>
        """
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()

    def shirika_relevance_ratio(self):
        query = """
        SELECT
            COUNT(*) FILTER (WHERE LOWER(TRIM(relevant_to_shirika_plan)) = 'yes') AS relevant_count,
            COUNT(*) AS total_courses,
            ROUND(
                COUNT(*) FILTER (WHERE LOWER(TRIM(relevant_to_shirika_plan)) = 'yes') * 100.0 /
                NULLIF(COUNT(*), 0), 2
            ) AS relevance_percentage
        FROM "AHEEN_DRS".courses
        """
        return pd.read_sql(query, self.engine)

    def fetch_relevant_courses(self):
        query = """
            SELECT course_id, course_title, relevant_to_shirika_plan
            FROM "AHEEN_DRS".courses
            WHERE LOWER(TRIM(relevant_to_shirika_plan)) = 'yes'
        """
        return pd.read_sql(query, self.engine)

    def classify_shirika_pillar(self, text, model='gpt-4'):
        pillars = [
            "Systems Building & Policy",
            "Integrated Service Delivery",
            "Skills Development",
            "Natural Resource Management",
            "Sustainable Economic Development",
            "Durable Solutions & Pathways"
        ]
        prompt = f"""
        The following course title or description is considered relevant to the Shirika Plan. Categorize it into the **most appropriate Shirika Plan pillar** from this list:

        {', '.join(pillars)}

        Course: {text}

        Return only the pillar name.
        """
        response = self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )
        return response.choices[0].message.content.strip()

    def plot_pillar_distribution(self, df, save_dir="MEAL_Reports/Monitoring"):
        os.makedirs(save_dir, exist_ok=True)
        df['classified_pillar'] = df["course_title"].apply(self.classify_shirika_pillar)
        distribution = df["classified_pillar"].value_counts().sort_values(ascending=False)

        plt.figure(figsize=(10, 8))
        plt.pie(distribution, labels=distribution.index, autopct='%1.1f%%',
                startangle=140, colors=plt.cm.Pastel1.colors)
        plt.title("Shirika Plan Pillar Distribution (Relevant Courses)")
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, "pillar_distribution.png"))
        print("Pillar distribution pie chart saved to:", os.path.join(save_dir, "pillar_distribution.png"))
        plt.close()
        # plt.show()

    def get_equity_metrics(self, save_dir="MEAL_Reports/Monitoring"):
        os.makedirs(save_dir, exist_ok=True)
        query = """
            SELECT s.gender, s.work_station, COUNT(*) AS accepted_count
            FROM "AHEEN_DRS".applications a
            JOIN "AHEEN_DRS".staff s ON a.staff_id = s.staff_id
            WHERE a.status = 'Accepted'
            GROUP BY s.gender, s.work_station
            ORDER BY s.work_station, s.gender;
        """
        df = pd.read_sql(query, self.engine)
        plt.figure(figsize=(10, 6))
        sns.barplot(data=df, x="work_station", y="accepted_count", hue="gender", palette="Set2")
        plt.title("Equity Metrics: Accepted Applicants by Gender and Work Station")
        plt.xlabel("Work Station")
        plt.ylabel("Number of Accepted Applications")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, "equity_metrics.png"))
        print("Equity metrics bar chart saved to:", os.path.join(save_dir, "equity_metrics.png"))
        plt.close()
        # plt.show()
        return df

    def fetch_all_feedback(self):
        query = """
        SELECT feedback_text
        FROM "AHEEN_DRS".feedback
        WHERE feedback_text IS NOT NULL AND LENGTH(TRIM(feedback_text)) > 20
        """
        df = pd.read_sql(query, self.engine)
        return df["feedback_text"].tolist()

    def analyze_all_feedback(self, feedback_list):
        prompt = f"""
        You are reviewing participant feedback on various training programs. Here are their comments:

        {chr(10).join(f"{i+1}. {text}" for i, text in enumerate(feedback_list))}

        Please:
        1. Provide an overall summary of satisfaction and relevance across feedback.
        2. Suggest 3 key areas for improvement based on recurring themes.
        3. Highlight any additional insights or unexpected issues raised.

        Format your response as:
        Satisfaction Summary: ...
        Relevance Summary: ...
        Suggestions: ...
        Other Notable Feedback: ...
        """
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()

# # Create dashboard
# dashboard = AHEEN_DRS_MEALDashboard(engine, client)

# # Run any analysis
# coverage = dashboard.get_scholarship_coverage()
# print(coverage)

# # completion_rate = dashboard.get_completion_rate()
# # print(completion_rate)
# df_completion = dashboard.get_completion_status_stats()
# summary = dashboard.plot_completion_status_pie(df_completion)
# # print(df_completion)
# print(summary)

# # Qualitative impact summary
# impact_summaries = dashboard.fetch_all_impact_summaries()
# print(dashboard.summarize_all_impact_summaries(impact_summaries))

# # Feedback synthesis
# feedback_list = dashboard.fetch_all_feedback()
# print(dashboard.analyze_all_feedback(feedback_list))

# # Pillar pie chart
# df_courses = dashboard.fetch_relevant_courses()
# dashboard.plot_pillar_distribution(df_courses)

# # Equity metrics bar chart
# dashboard.get_equity_metrics()
