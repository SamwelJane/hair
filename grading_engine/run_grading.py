"""
CLI Entrypoint for Automated Assignment Grading Engine.
Usage:
    python run_grading.py --dir "C:\\Users\\user\\Desktop\\module_5_assignments"
"""
import sys
import os
import argparse

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from batch_processor import BatchGrader

def main():
    parser = argparse.ArgumentParser(description="Automated Grading Engine for EcoSort Waste Assistant Assignment")
    parser.add_argument("--dir", type=str, default=r"C:\Users\user\Desktop\module_5_assignments", help="Directory containing student submission files (.ipynb, .zip)")
    parser.add_argument("--out", type=str, default=None, help="Output directory for CSV and markdown reports")
    
    args = parser.parse_args()

    target_dir = args.dir
    output_dir = args.out if args.out else target_dir

    if not os.path.exists(target_dir):
        print(f"Error: Submission directory '{target_dir}' does not exist.")
        sys.exit(1)

    print("==========================================================")
    print(" EcoSort Integrated Waste Assistant - Grading Engine")
    print("==========================================================")
    print(f"Scanning directory: {target_dir}")

    batch_grader = BatchGrader(submissions_dir=target_dir, output_dir=output_dir)
    results = batch_grader.run_batch_grading()

    if results["total_students"] == 0:
        print("\n[NOTE] No .ipynb submission files found yet in the specified folder.")
        print("Place student .ipynb files (or zip archives) in the folder and run this script again:")
        print(f"  python run_grading.py --dir \"{target_dir}\"")
    else:
        print("\nGrading process finished successfully!")
        print(f"Total Graded: {results['total_students']} students")
        print(f"Summary CSV: {results['csv_path']}")

if __name__ == "__main__":
    main()

