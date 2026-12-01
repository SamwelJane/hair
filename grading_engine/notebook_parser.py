"""
Notebook Parser for Grading Engine
Parses Jupyter (.ipynb) notebooks and extracts code, markdown, outputs, and student identity.
"""
import json
import re
import os
from typing import Dict, Any, List

class NotebookParser:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.filename = os.path.basename(file_path)
        self.student_name = self._extract_student_name()
        self.raw_data = self._load_notebook()
        
    def _extract_student_name(self) -> str:
        """Extract student name from filename or initial clean name."""
        name = os.path.splitext(self.filename)[0]
        # Remove common prefixes/suffixes like assignment_, submission_, lab_
        name = re.sub(r'^(assignment|lab|submission|module5|module_5)_?', '', name, flags=re.IGNORECASE)
        name = name.replace('_', ' ').replace('-', ' ').title().strip()
        return name if name else "Unknown Student"

    def _load_notebook(self) -> Dict[str, Any]:
        """Load JSON notebook content safely."""
        try:
            with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"Failed to read notebook: {str(e)}", "cells": []}

    def parse(self) -> Dict[str, Any]:
        """Parse notebook structure into extracted text, code, outputs, and metadata."""
        if "error" in self.raw_data:
            return {
                "student_name": self.student_name,
                "filename": self.filename,
                "error": self.raw_data["error"],
                "all_code": "",
                "all_markdown": "",
                "outputs_text": "",
                "sections": {}
            }

        cells = self.raw_data.get("cells", [])
        all_code_lines = []
        all_md_lines = []
        all_outputs = []
        
        # Check header for explicit student name declaration (e.g., Name: Jane Doe)
        extracted_header_name = None

        for idx, cell in enumerate(cells):
            cell_type = cell.get("cell_type", "")
            source = "".join(cell.get("source", []))
            
            if cell_type == "markdown":
                all_md_lines.append(f"--- Cell {idx} ---\n{source}\n")
                if not extracted_header_name:
                    name_match = re.search(r'(?:Name|Student\s*Name|Submitted\s*By)\s*[:|-]\s*([A-Za-z\s]{3,30})', source, re.IGNORECASE)
                    if name_match:
                        extracted_header_name = name_match.group(1).strip()
            elif cell_type == "code":
                all_code_lines.append(f"# --- Cell {idx} ---\n{source}\n")
                # Extract text outputs from code execution
                outputs = cell.get("outputs", [])
                for out in outputs:
                    if "text" in out:
                        all_outputs.append("".join(out["text"]))
                    elif "data" in out and "text/plain" in out["data"]:
                        all_outputs.append("".join(out["data"]["text/plain"]))
                    elif out.get("output_type") == "error":
                        ename = out.get("ename", "Error")
                        eval = out.get("evalue", "")
                        all_outputs.append(f"ERROR: {ename} - {eval}")

        final_student_name = extracted_header_name if extracted_header_name else self.student_name

        full_code = "\n".join(all_code_lines)
        full_md = "\n".join(all_md_lines)
        full_output = "\n".join(all_outputs)

        return {
            "student_name": final_student_name,
            "filename": self.filename,
            "total_cells": len(cells),
            "all_code": full_code,
            "all_markdown": full_md,
            "outputs_text": full_output,
            "combined_content": f"# MARKDOWN:\n{full_md}\n\n# CODE:\n{full_code}\n\n# OUTPUTS:\n{full_output}"
        }

