#!/usr/bin/env python3
"""
Extract ground truth from batch-eval.js to a clean JSON format.
This makes it easier for Python benchmark scripts to access test data.
"""

import json
import re
import sys
from pathlib import Path


def extract_cases_from_js(js_content):
    """Extract the cases array from JavaScript content."""
    # Use manual parsing which is more reliable for this specific format
    return parse_cases_manually(js_content)


def parse_cases_manually(js_content):
    """Manual parsing as fallback."""
    # Find all case objects
    case_pattern = r'\{\s*name:\s*"([^"]+)",\s*sourceLang:\s*"([^"]+)",\s*expected:\s*"([^"]*)",\s*url:\s*localImage\("([^"]+)"\),\s*operation:\s*"([^"]+)"\s*\}'
    
    matches = re.findall(case_pattern, js_content)
    
    cases = []
    for i, (name, source_lang, expected, filename, operation) in enumerate(matches, 1):
        cases.append({
            "id": i,
            "name": name,
            "sourceLang": source_lang,
            "expected": expected,
            "filename": filename,
            "operation": operation
        })
    
    return cases


def create_ground_truth_json(output_path=None):
    """Create the ground truth JSON file."""
    # Paths
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    batch_eval_path = script_dir / "batch-eval.js"
    
    if output_path is None:
        output_path = repo_root / "test_data" / "ground_truth.json"
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Read batch-eval.js
    print(f"Reading {batch_eval_path}...")
    with open(batch_eval_path, 'r', encoding='utf-8') as f:
        js_content = f.read()
    
    # Extract cases
    print("Extracting test cases...")
    cases = extract_cases_from_js(js_content)
    
    # Build ground truth structure
    ground_truth = {
        "version": "1.0",
        "description": "Ground truth for Indic OCR benchmark",
        "extracted_from": "scripts/batch-eval.js",
        "total_tests": len(cases),
        "images_base_path": "../indian-scene-text-dataset/Images",
        "test_cases": []
    }
    
    # Process each case
    for case in cases:
        test_case = {
            "id": case.get("id", len(ground_truth["test_cases"]) + 1),
            "name": case["name"],
            "language": case["sourceLang"],
            "expected_text": case["expected"],
            "filename": case["filename"],
            "operation": case["operation"],
            "image_path": f"../indian-scene-text-dataset/Images/{case['filename']}"
        }
        ground_truth["test_cases"].append(test_case)
    
    # Add metadata about languages
    languages = {}
    for case in ground_truth["test_cases"]:
        lang = case["language"]
        if lang not in languages:
            languages[lang] = {
                "name": get_language_name(lang),
                "script": get_script_name(lang),
                "test_count": 0
            }
        languages[lang]["test_count"] += 1
    
    ground_truth["languages"] = languages
    
    # Write JSON file
    print(f"Writing {output_path}...")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(ground_truth, f, indent=2, ensure_ascii=False)
    
    print(f"Successfully extracted {len(cases)} test cases")
    print(f"✓ Languages covered: {', '.join(languages.keys())}")
    print(f"✓ Output saved to: {output_path}")
    
    return ground_truth


def get_language_name(code):
    """Get full language name from ISO code."""
    names = {
        "hin": "Hindi",
        "tam": "Tamil",
        "tel": "Telugu",
        "mal": "Malayalam",
        "pan": "Punjabi",
        "eng": "English"
    }
    return names.get(code, code)


def get_script_name(code):
    """Get script name from language code."""
    scripts = {
        "hin": "Devanagari",
        "tam": "Tamil",
        "tel": "Telugu",
        "mal": "Malayalam",
        "pan": "Gurmukhi",
        "eng": "Latin"
    }
    return scripts.get(code, "Unknown")


if __name__ == "__main__":
    try:
        ground_truth = create_ground_truth_json()
        print("\nGround truth extraction complete!")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
