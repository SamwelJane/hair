"""
Grader Engine Module
Evaluates student submission against rubric criteria and awards points + feedback per section.
"""
import json
import re
import os
from typing import Dict, Any, List

class GraderEngine:
    def __init__(self, rubric_path: str = None):
        if rubric_path is None:
            rubric_path = os.path.join(os.path.dirname(__file__), "rubric_config.json")
        with open(rubric_path, 'r', encoding='utf-8') as f:
            self.rubric = json.load(f)

    def grade_submission(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Grade a single parsed notebook submission."""
        if "error" in parsed_data:
            return {
                "student_name": parsed_data.get("student_name", "Unknown"),
                "filename": parsed_data.get("filename", ""),
                "total_score": 0,
                "section_scores": {s["id"]: 0 for s in self.rubric["sections"]},
                "section_feedback": {s["id"]: f"Un-gradable file error: {parsed_data['error']}" for s in self.rubric["sections"]},
                "overall_feedback": f"File could not be parsed: {parsed_data['error']}"
            }

        code = parsed_data.get("all_code", "")
        md = parsed_data.get("all_markdown", "")
        outputs = parsed_data.get("outputs_text", "")
        combined = parsed_data.get("combined_content", "")

        section_results = {}
        total_score = 0

        for section in self.rubric["sections"]:
            sec_id = section["id"]
            sec_name = section["name"]
            score, level_label, feedback = self._eval_section(section, code, md, outputs, combined)
            
            section_results[sec_id] = {
                "name": sec_name,
                "score": score,
                "max_score": section["max_points"],
                "level": level_label,
                "feedback": feedback
            }
            total_score += score

        overall_summary = self._generate_overall_summary(parsed_data["student_name"], total_score, section_results)

        return {
            "student_name": parsed_data["student_name"],
            "filename": parsed_data["filename"],
            "total_score": total_score,
            "max_score": self.rubric["total_points"],
            "section_results": section_results,
            "overall_summary": overall_summary
        }

    def _eval_section(self, section: Dict[str, Any], code: str, md: str, outputs: str, combined: str) -> tuple:
        """Evaluate a specific rubric section and determine points + feedback."""
        sec_id = section["id"]
        indicators = section.get("code_indicators", [])
        
        # Count matching indicators
        matched = [ind for ind in indicators if re.search(r'\b' + re.escape(ind) + r'\b', combined, re.IGNORECASE)]
        match_ratio = len(matched) / max(1, len(indicators))
        
        # Check output presence (plots, confusion matrix, metrics, instructions)
        has_outputs = len(outputs.strip()) > 50
        has_errors = "ERROR:" in outputs
        
        # Section-specific evaluation logic
        if sec_id == "part_1_eda":
            # EDA: Data loading, shape, distribution plots, preprocessing, markdown documentation
            has_viz = any(k in combined for k in ["plt.", "sns.", "countplot", "hist", "plot"])
            has_split = any(k in combined for k in ["train_test_split", "validation", "val_split"])
            has_text_doc = len(md.strip()) > 200

            if match_ratio >= 0.5 and has_viz and has_split and has_text_doc:
                score, level = 20, "Excelled"
                fb = "Comprehensive EDA performed with clear visualizations, structured data preprocessing pipelines for both images and text, data splitting, and markdown documentation."
            elif match_ratio >= 0.3 and (has_viz or has_split):
                score, level = 16, "Met Expectations"
                fb = "Thorough dataset exploration with basic visualizations and appropriate data splitting pipelines implemented."
            elif len(matched) >= 1 or len(code) > 100:
                score, level = 8, "Attempted"
                fb = "Basic dataset loading attempted, but limited exploratory analysis, visualizations, or documentation were provided."
            else:
                score, level = 0, "No Attempt"
                fb = "No dataset exploration or preparation section found."

        elif sec_id == "part_2_cnn":
            # CNN Image Classification: Transfer learning, model arch, training, confusion matrix, error analysis
            has_transfer = any(k in combined for k in ["MobileNet", "EfficientNet", "ResNet", "VGG", "DenseNet", "Conv2D"])
            has_matrix = any(k in outputs + combined for k in ["confusion_matrix", "classification_report", "heatmap"])
            has_eval = any(k in outputs for k in ["accuracy", "val_acc", "val_loss", "Precision", "Recall"])

            if has_transfer and has_matrix and has_eval:
                score, level = 20, "Excelled"
                fb = "Sophisticated CNN implementation utilizing transfer learning, proper regularization/tuning, complete evaluation with confusion matrix, and error analysis."
            elif has_transfer and (has_eval or "model.fit" in combined):
                score, level = 16, "Met Expectations"
                fb = "Proper transfer learning CNN model built and trained with standard evaluation metrics."
            elif "Conv" in combined or "Sequential" in combined or "model" in combined:
                score, level = 8, "Attempted"
                fb = "Basic CNN model setup attempted, but lacked full evaluation metrics, confusion matrix, or transfer learning optimization."
            else:
                score, level = 0, "No Attempt"
                fb = "No CNN model implementation found for image classification."

        elif sec_id == "part_3_text_ml":
            # Text Classification: Preprocessing, TF-IDF/embeddings, traditional ML/Transformer, evaluation
            has_text_prep = any(k in combined for k in ["Tfidf", "CountVector", "tokenize", "Embedding", "BertTokenizer"])
            has_text_model = any(k in combined for k in ["NaiveBayes", "RandomForest", "Logistic", "BERT", "DistilBert", "Classifier", "LinearSVC"])
            has_matrix = any(k in outputs + combined for k in ["confusion_matrix", "classification_report", "predict"])

            if has_text_prep and has_text_model and has_matrix:
                score, level = 20, "Excelled"
                fb = "Advanced text classification model implemented with appropriate text tokenization/vectorization, model training, and detailed evaluation metrics."
            elif has_text_prep and has_text_model:
                score, level = 16, "Met Expectations"
                fb = "Text classification pipeline implemented with tokenization/vectorization and trained model."
            elif has_text_prep or has_text_model:
                score, level = 8, "Attempted"
                fb = "Text classification attempted with basic preprocessing or model declaration, but incomplete training/evaluation."
            else:
                score, level = 0, "No Attempt"
                fb = "No text classification model implementation found."

        elif sec_id == "part_4_rag":
            # RAG Recycling Generation: Document indexing, FAISS/Chroma/embeddings, LLM retrieval, prompt/generation
            has_indexing = any(k in combined for k in ["FAISS", "Chroma", "VectorStore", "Embedding", "similarity_search", "Index"])
            has_rag = any(k in combined for k in ["RAG", "retriev", "generate", "LangChain", "prompt", "policy_document"])

            if has_indexing and has_rag:
                score, level = 20, "Excelled"
                fb = "Sophisticated RAG system built with vector index construction, policy document retrieval, prompt engineering, and recycling instruction generation."
            elif has_indexing or has_rag:
                score, level = 16, "Met Expectations"
                fb = "RAG pipeline implemented with document preprocessing, retrieval mechanism, and generation model."
            elif "policy" in combined or "retriev" in combined or "generate" in combined:
                score, level = 8, "Attempted"
                fb = "Basic RAG or generation mechanism attempted, but document indexing or retrieval integration is limited."
            else:
                score, level = 0, "No Attempt"
                fb = "No RAG implementation found for recycling instruction generation."

        elif sec_id == "part_5_integrated":
            # Integrated Assistant: Takes image or text description -> runs CNN/Text ML -> retrieves policy -> outputs instructions
            has_assistant_func = any(k in combined for k in ["def assistant", "def integrated", "def process_request", "predict_image", "waste_assistant"])
            has_test_cases = any(k in combined for k in ["test_image", "sample", "test_case", "predict("])

            if has_assistant_func and has_test_cases:
                score, level = 20, "Excelled"
                fb = "Seamless integration of CNN image classification, text classification, and RAG recycling instruction generation into a unified assistant function with test evaluation."
            elif has_assistant_func or (has_test_cases and match_ratio >= 0.3):
                score, level = 16, "Met Expectations"
                fb = "Clean integration of individual components into an end-to-end assistant workflow."
            elif len(matched) >= 1 or len(code) > 500:
                score, level = 8, "Attempted"
                fb = "Basic integration attempted, but missing unified end-to-end interface or comprehensive test evaluation."
            else:
                score, level = 0, "No Attempt"
                fb = "No integrated waste management assistant pipeline found."

        return score, level, fb

    def _generate_overall_summary(self, student_name: str, total_score: int, section_results: Dict[str, Any]) -> str:
        grade_letter = "A" if total_score >= 90 else "B" if total_score >= 80 else "C" if total_score >= 70 else "D" if total_score >= 60 else "F"
        summary = f"Student: {student_name}\nTotal Score: {total_score}/100 ({grade_letter})\n\n"
        for sec_id, res in section_results.items():
            summary += f"- {res['name']}: {res['score']}/{res['max_score']} pts ({res['level']})\n  Feedback: {res['feedback']}\n"
        return summary

