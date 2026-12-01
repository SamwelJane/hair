"""
Batch Processor for Grading Engine
Handles bulk grading of student submissions in a folder and exports CSV summary + JSON detailed report.
"""
import os
import csv
import json
import zipfile
import glob
import re
from typing import List, Dict, Any
from notebook_parser import NotebookParser
from grader_engine import GraderEngine

class BatchGrader:
    def __init__(self, submissions_dir: str, output_dir: str = None):
        self.submissions_dir = submissions_dir
        self.output_dir = output_dir if output_dir else submissions_dir
        self.grader = GraderEngine()

    def find_submission_files(self) -> List[str]:
        """Find all .ipynb (and extracted .ipynb from .zip) files in the submissions directory."""
        files = []
        for root, _, filenames in os.walk(self.submissions_dir):
            for filename in filenames:
                if filename.endswith('.ipynb') and not filename.startswith('.'):
                    files.append(os.path.join(root, filename))
                elif filename.endswith('.zip'):
                    # Extract zip file to a temp subfolder if not already extracted
                    zip_path = os.path.join(root, filename)
                    extract_target = os.path.join(root, f"_extracted_{os.path.splitext(filename)[0]}")
                    if not os.path.exists(extract_target):
                        try:
                            with zipfile.ZipFile(zip_path, 'r') as z:
                                z.extractall(extract_target)
                        except Exception as e:
                            print(f"Failed to unzip {filename}: {e}")
                    # Look for notebooks inside extracted zip
                    for zroot, _, zfilenames in os.walk(extract_target):
                        for zfile in zfilenames:
                            if zfile.endswith('.ipynb') and not zfile.startswith('.'):
                                files.append(os.path.join(zroot, zfile))
        return list(set(files))

    def run_batch_grading(self) -> Dict[str, Any]:
        """Grade all student files and generate reports."""
        files = self.find_submission_files()
        print(f"Found {len(files)} student notebook submission(s) in {self.submissions_dir}")

        all_results = []
        reports_dir = os.path.join(self.output_dir, "student_reports")
        os.makedirs(reports_dir, exist_ok=True)

        for file_path in files:
            parser = NotebookParser(file_path)
            parsed_data = parser.parse()
            result = self.grader.grade_submission(parsed_data)
            all_results.append(result)

            # Export individual markdown report
            report_filename = f"{re.sub(r'[^a-zA-Z0-9_]', '_', result['student_name'])}_grade_report.md"
            report_path = os.path.join(reports_dir, report_filename)
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(self._format_markdown_report(result))

        # Sort results by student name
        all_results.sort(key=lambda x: x['student_name'])

        # Export CSV Summary
        csv_path = os.path.join(self.output_dir, "student_grades_summary.csv")
        self._export_csv(all_results, csv_path)

        # Export JSON Detailed Report
        json_path = os.path.join(self.output_dir, "student_grades_detailed.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2)

        print(f"\n--- Batch Grading Complete ---")
        print(f"Summary CSV generated: {csv_path}")
        print(f"Detailed JSON generated: {json_path}")
        print(f"Individual Markdown Reports in: {reports_dir}")

        return {
            "total_students": len(all_results),
            "csv_path": csv_path,
            "json_path": json_path,
            "reports_dir": reports_dir,
            "results": all_results
        }

    def _export_csv(self, results: List[Dict[str, Any]], csv_path: str):
        """Write master CSV file with rubric section breakdown."""
        fieldnames = [
            "Student Name", 
            "Filename", 
            "Part 1: Dataset Exploration (20)",
            "Part 2: CNN Image Model (20)",
            "Part 3: Text ML Model (20)",
            "Part 4: RAG Recycling Instructions (20)",
            "Part 5: Integrated Assistant (20)",
            "Total Score (100)",
            "Letter Grade",
            "Feedback Summary"
        ]

        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for r in results:
                sec = r.get("section_results", {})
                score = r.get("total_score", 0)
                grade_letter = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"

                writer.writerow({
                    "Student Name": r.get("student_name", "Unknown"),
                    "Filename": r.get("filename", ""),
                    "Part 1: Dataset Exploration (20)": sec.get("part_1_eda", {}).get("score", 0),
                    "Part 2: CNN Image Model (20)": sec.get("part_2_cnn", {}).get("score", 0),
                    "Part 3: Text ML Model (20)": sec.get("part_3_text_ml", {}).get("score", 0),
                    "Part 4: RAG Recycling Instructions (20)": sec.get("part_4_rag", {}).get("score", 0),
                    "Part 5: Integrated Assistant (20)": sec.get("part_5_integrated", {}).get("score", 0),
                    "Total Score (100)": score,
                    "Letter Grade": grade_letter,
                    "Feedback Summary": f"P1: {sec.get('part_1_eda', {}).get('level', '')} | P2: {sec.get('part_2_cnn', {}).get('level', '')} | P3: {sec.get('part_3_text_ml', {}).get('level', '')} | P4: {sec.get('part_4_rag', {}).get('level', '')} | P5: {sec.get('part_5_integrated', {}).get('level', '')}"
                })

    def _format_markdown_report(self, r: Dict[str, Any]) -> str:
        """Format an individual student grade report in Markdown."""
        score = r.get("total_score", 0)
        grade_letter = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"

        md = f"# EcoSort Assignment Grade Report\n\n"
        md += f"**Student Name:** {r.get('student_name', 'Unknown')}\n"
        md += f"**Submission File:** `{r.get('filename', '')}`\n"
        md += f"**Total Score:** **{score}/100** (Grade: **{grade_letter}**)\n\n"
        md += f"## Detailed Section Breakdown\n\n"

        for sec_id, sec in r.get("section_results", {}).items():
            md += f"### {sec['name']} — {sec['score']}/{sec['max_score']} pts ({sec['level']})\n"
            md += f"**Feedback:** {sec['feedback']}\n\n"

        return md
