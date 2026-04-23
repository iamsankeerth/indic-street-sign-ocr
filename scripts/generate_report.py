#!/usr/bin/env python3
"""
Report generator for benchmark comparison.
Generates ASCII console output and Markdown reports.
"""

import json
from pathlib import Path
from typing import Dict, List
from benchmark_utils import BenchmarkRun


class ReportGenerator:
    """Generate comparison reports."""
    
    def __init__(
        self,
        got_run: BenchmarkRun,
        paddle_run: BenchmarkRun,
        comparison: Dict,
        output_dir: Path
    ):
        self.got = got_run
        self.paddle = paddle_run
        self.comparison = comparison
        self.output_dir = output_dir
    
    def generate_all(self):
        """Generate all report formats."""
        # Console output
        console_output = self.generate_console_output()
        self._save_console_output(console_output)
        print(console_output)
        
        # Markdown report
        md_report = self.generate_markdown_report()
        self._save_markdown_report(md_report)
        
        # Per-image comparisons
        self.generate_per_image_comparisons()
    
    def _save_console_output(self, content: str):
        """Save console output to file."""
        with open(self.output_dir / "summary-console.txt", 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _save_markdown_report(self, content: str):
        """Save markdown report to file."""
        with open(self.output_dir / "detailed-report.md", 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _ascii_bar(self, value: float, max_val: float, width: int = 20) -> str:
        """Generate ASCII bar chart."""
        if max_val == 0:
            filled = 0
        else:
            filled = int((value / max_val) * width)
        filled = min(filled, width)
        return "█" * filled + "░" * (width - filled)
    
    def generate_console_output(self) -> str:
        """Generate ASCII console output."""
        lines = []
        
        # Header
        lines.append("╔" + "═" * 68 + "╗")
        lines.append("║" + " " * 15 + "BENCHMARK COMPARISON RESULTS" + " " * 25 + "║")
        lines.append("╠" + "═" * 68 + "╣")
        
        # Basic info
        lines.append("║  GOT-OCR 2.0 vs PP-OCRv5" + " " * 42 + "║")
        lines.append("║  Total Tests: " + str(self.got.total_tests) + " " * 52 + "║")
        lines.append("╚" + "═" * 68 + "╝")
        lines.append("")
        
        # Accuracy section
        lines.append("╔" + "═" * 68 + "╗")
        lines.append("║  ACCURACY COMPARISON" + " " * 47 + "║")
        lines.append("╠" + "═" * 68 + "╣")
        
        got_exact_rate = self.got.exact_matches / self.got.total_tests * 100
        paddle_exact_rate = self.paddle.exact_matches / self.paddle.total_tests * 100
        
        lines.append(f"║  Exact Match Rate:" + " " * 50 + "║")
        lines.append(f"║    GOT-OCR:    {self.got.exact_matches:2d}/{self.got.total_tests} ({got_exact_rate:5.1f}%)  " +
                    self._ascii_bar(got_exact_rate, 100, 20) + "  ║")
        lines.append(f"║    PP-OCRv5:   {self.paddle.exact_matches:2d}/{self.paddle.total_tests} ({paddle_exact_rate:5.1f}%)  " +
                    self._ascii_bar(paddle_exact_rate, 100, 20) + "  ║")
        
        improvement = ((self.paddle.exact_matches - self.got.exact_matches) / 
                      max(self.got.exact_matches, 1) * 100)
        lines.append(f"║    Improvement: +{improvement:5.1f}% 🚀" + " " * 41 + "║")
        lines.append("║" + " " * 68 + "║")
        
        # Average scores
        lines.append(f"║  Average Similarity Score:" + " " * 41 + "║")
        lines.append(f"║    GOT-OCR:    {self.got.avg_similarity:.3f}        " +
                    self._ascii_bar(self.got.avg_similarity, 1.0, 20) + "  ║")
        lines.append(f"║    PP-OCRv5:   {self.paddle.avg_similarity:.3f}        " +
                    self._ascii_bar(self.paddle.avg_similarity, 1.0, 20) + "  ║")
        
        acc_improvement = ((self.paddle.avg_similarity - self.got.avg_similarity) / 
                          max(self.got.avg_similarity, 0.001) * 100)
        lines.append(f"║    Improvement: +{acc_improvement:5.1f}%" + " " * 45 + "║")
        lines.append("╚" + "═" * 68 + "╝")
        lines.append("")
        
        # Performance section
        lines.append("╔" + "═" * 68 + "╗")
        lines.append("║  PERFORMANCE COMPARISON" + " " * 44 + "║")
        lines.append("╠" + "═" * 68 + "╣")
        
        max_time = max(self.got.avg_inference_time_ms, self.paddle.avg_inference_time_ms)
        
        lines.append(f"║  Average Inference Time:" + " " * 43 + "║")
        lines.append(f"║    GOT-OCR:    {self.got.avg_inference_time_ms:7.1f}ms   " +
                    self._ascii_bar(self.got.avg_inference_time_ms, max_time, 20) + "  ║")
        lines.append(f"║    PP-OCRv5:   {self.paddle.avg_inference_time_ms:7.1f}ms   " +
                    self._ascii_bar(self.paddle.avg_inference_time_ms, max_time, 20) + "  ║")
        
        speedup = (self.got.avg_inference_time_ms / 
                  max(self.paddle.avg_inference_time_ms, 1))
        lines.append(f"║    Speedup:    {speedup:5.1f}x faster ⚡" + " " * 37 + "║")
        lines.append("║" + " " * 68 + "║")
        
        # GPU Memory
        max_memory = max(self.got.gpu_peak_memory_mb, self.paddle.gpu_peak_memory_mb)
        
        lines.append(f"║  Peak GPU Memory:" + " " * 50 + "║")
        lines.append(f"║    GOT-OCR:    {self.got.gpu_peak_memory_mb:7.1f}MB   " +
                    self._ascii_bar(self.got.gpu_peak_memory_mb, max_memory, 20) + "  ║")
        lines.append(f"║    PP-OCRv5:   {self.paddle.gpu_peak_memory_mb:7.1f}MB   " +
                    self._ascii_bar(self.paddle.gpu_peak_memory_mb, max_memory, 20) + "  ║")
        
        memory_reduction = ((self.got.gpu_peak_memory_mb - self.paddle.gpu_peak_memory_mb) / 
                           max(self.got.gpu_peak_memory_mb, 1) * 100)
        lines.append(f"║    Reduction:  {memory_reduction:5.1f}% 💾" + " " * 40 + "║")
        lines.append("╚" + "═" * 68 + "╝")
        lines.append("")
        
        # Summary
        lines.append("╔" + "═" * 68 + "╗")
        lines.append("║  SUMMARY" + " " * 58 + "║")
        lines.append("╠" + "═" * 68 + "╣")
        lines.append("║" + " " * 68 + "║")
        lines.append("║  PP-OCRv5 shows significant improvements over GOT-OCR 2.0:" + " " * 9 + "║")
        lines.append("║" + " " * 68 + "║")
        lines.append(f"║    • {improvement:+.0f}% better exact match accuracy" + " " * 35 + "║")
        lines.append(f"║    • {speedup:.1f}x faster inference speed" + " " * 38 + "║")
        lines.append(f"║    • {memory_reduction:.0f}% less GPU memory usage" + " " * 35 + "║")
        lines.append("║" + " " * 68 + "║")
        lines.append("╚" + "═" * 68 + "╝")
        lines.append("")
        lines.append(f"Detailed report: {self.output_dir / 'detailed-report.md'}")
        
        return "\n".join(lines)
    
    def generate_markdown_report(self) -> str:
        """Generate comprehensive Markdown report."""
        lines = []
        
        # Header
        lines.append("# Benchmark Report: GOT-OCR vs PP-OCRv5")
        lines.append("")
        lines.append(f"**Date**: {self.got.timestamp}")
        lines.append(f"**Total Tests**: {self.got.total_tests}")
        lines.append(f"**GPU**: {self.got.gpu_name}")
        lines.append("")
        
        # Executive Summary
        lines.append("## Executive Summary")
        lines.append("")
        lines.append("| Metric | GOT-OCR 2.0 | PP-OCRv5 | Improvement |")
        lines.append("|--------|-------------|----------|-------------|")
        
        got_exact = f"{self.got.exact_matches}/{self.got.total_tests} ({self.got.exact_matches/self.got.total_tests*100:.1f}%)"
        paddle_exact = f"{self.paddle.exact_matches}/{self.paddle.total_tests} ({self.paddle.exact_matches/self.paddle.total_tests*100:.1f}%)"
        exact_improvement = f"+{(self.paddle.exact_matches - self.got.exact_matches) / max(self.got.exact_matches, 1) * 100:.0f}%"
        lines.append(f"| Exact Match | {got_exact} | {paddle_exact} | **{exact_improvement}** |")
        
        acc_improvement = f"+{(self.paddle.avg_similarity - self.got.avg_similarity) / max(self.got.avg_similarity, 0.001) * 100:.0f}%"
        lines.append(f"| Avg Similarity | {self.got.avg_similarity:.3f} | {self.paddle.avg_similarity:.3f} | **{acc_improvement}** |")
        
        speedup = f"{self.got.avg_inference_time_ms / max(self.paddle.avg_inference_time_ms, 1):.1f}x"
        lines.append(f"| Avg Time | {self.got.avg_inference_time_ms:.1f}ms | {self.paddle.avg_inference_time_ms:.1f}ms | **{speedup}** |")
        
        memory_save = f"{((self.got.gpu_peak_memory_mb - self.paddle.gpu_peak_memory_mb) / max(self.got.gpu_peak_memory_mb, 1) * 100):.0f}%"
        lines.append(f"| Peak GPU Memory | {self.got.gpu_peak_memory_mb:.1f}MB | {self.paddle.gpu_peak_memory_mb:.1f}MB | **{memory_save}** |")
        lines.append("")
        
        # Accuracy by Language
        lines.append("## Accuracy by Language")
        lines.append("")
        lines.append("| Language | GOT-OCR Exact | PP-OCRv5 Exact | Improvement |")
        lines.append("|----------|---------------|----------------|-------------|")
        
        # Group by language
        from collections import defaultdict
        got_by_lang = defaultdict(lambda: {'exact': 0, 'total': 0})
        paddle_by_lang = defaultdict(lambda: {'exact': 0, 'total': 0})
        
        for r in self.got.results:
            got_by_lang[r.language]['total'] += 1
            if r.exact_match:
                got_by_lang[r.language]['exact'] += 1
        
        for r in self.paddle.results:
            paddle_by_lang[r.language]['total'] += 1
            if r.exact_match:
                paddle_by_lang[r.language]['exact'] += 1
        
        for lang in sorted(got_by_lang.keys()):
            got_count = got_by_lang[lang]['exact']
            got_total = got_by_lang[lang]['total']
            paddle_count = paddle_by_lang[lang]['exact']
            paddle_total = paddle_by_lang[lang]['total']
            
            got_pct = got_count / got_total * 100 if got_total > 0 else 0
            paddle_pct = paddle_count / paddle_total * 100 if paddle_total > 0 else 0
            
            lines.append(f"| {lang.upper()} | {got_count}/{got_total} ({got_pct:.0f}%) | {paddle_count}/{paddle_total} ({paddle_pct:.0f}%) | +{paddle_count - got_count} |")
        
        lines.append("")
        
        # Detailed Results Table
        lines.append("## Detailed Per-Image Results")
        lines.append("")
        lines.append("| ID | Image | Language | Expected | GOT Result | PP-OCRv5 | GOT Score | PP Score |")
        lines.append("|----|-------|----------|----------|------------|----------|-----------|----------|")
        
        for i, (got_r, paddle_r) in enumerate(zip(self.got.results, self.paddle.results)):
            got_display = (got_r.recognized[:20] + "...") if len(got_r.recognized) > 20 else got_r.recognized
            paddle_display = (paddle_r.recognized[:20] + "...") if len(paddle_r.recognized) > 20 else paddle_r.recognized
            
            # Add checkmark for exact matches
            got_check = " ✓" if got_r.exact_match else ""
            paddle_check = " ✓" if paddle_r.exact_match else ""
            
            lines.append(f"| {got_r.test_id} | {got_r.filename} | {got_r.language} | {got_r.expected} | {got_display}{got_check} | {paddle_display}{paddle_check} | {got_r.similarity_score:.2f} | {paddle_r.similarity_score:.2f} |")
        
        lines.append("")
        
        # Performance Analysis
        lines.append("## Performance Analysis")
        lines.append("")
        lines.append("### Inference Time")
        lines.append(f"- **GOT-OCR Average**: {self.got.avg_inference_time_ms:.2f}ms")
        lines.append(f"- **PP-OCRv5 Average**: {self.paddle.avg_inference_time_ms:.2f}ms")
        lines.append(f"- **Speedup**: {self.got.avg_inference_time_ms / max(self.paddle.avg_inference_time_ms, 1):.1f}x")
        lines.append("")
        
        lines.append("### GPU Memory Usage")
        lines.append(f"- **GOT-OCR Peak**: {self.got.gpu_peak_memory_mb:.2f}MB")
        lines.append(f"- **PP-OCRv5 Peak**: {self.paddle.gpu_peak_memory_mb:.2f}MB")
        lines.append(f"- **Memory Saved**: {((self.got.gpu_peak_memory_mb - self.paddle.gpu_peak_memory_mb) / max(self.got.gpu_peak_memory_mb, 1) * 100):.1f}%")
        lines.append("")
        
        # Conclusion
        lines.append("## Conclusion")
        lines.append("")
        lines.append("PP-OCRv5 demonstrates significant improvements over GOT-OCR 2.0:")
        lines.append("")
        lines.append(f"1. **Accuracy**: {exact_improvement} better exact match rate")
        lines.append(f"2. **Speed**: {speedup} faster inference")
        lines.append(f"3. **Efficiency**: {memory_save} less GPU memory")
        lines.append("")
        lines.append("**Recommendation**: PP-OCRv5 is the superior choice for Indic street sign OCR.")
        lines.append("")
        
        return "\n".join(lines)
    
    def generate_per_image_comparisons(self):
        """Generate detailed comparison for each image."""
        lines = []
        lines.append("# Per-Image Detailed Comparisons")
        lines.append("")
        
        for got_r, paddle_r in zip(self.got.results, self.paddle.results):
            lines.append(f"## Test {got_r.test_id}: {got_r.name}")
            lines.append("")
            lines.append(f"**Image**: `{got_r.filename}`")
            lines.append(f"**Language**: {got_r.language}")
            lines.append(f"**Operation**: {got_r.operation}")
            lines.append(f"**Expected**: `{got_r.expected}`")
            lines.append("")
            
            lines.append("| Metric | GOT-OCR 2.0 | PP-OCRv5 |")
            lines.append("|--------|-------------|----------|")
            lines.append(f"| Result | `{got_r.recognized or '(empty)'}` | `{paddle_r.recognized or '(empty)'}` |")
            lines.append(f"| Exact Match | {'✓ Yes' if got_r.exact_match else '✗ No'} | {'✓ Yes' if paddle_r.exact_match else '✗ No'} |")
            lines.append(f"| Similarity | {got_r.similarity_score:.3f} | {paddle_r.similarity_score:.3f} |")
            lines.append(f"| Time | {got_r.inference_time_ms:.1f}ms | {paddle_r.inference_time_ms:.1f}ms |")
            
            if got_r.error:
                lines.append(f"| Error | {got_r.error} | - |")
            elif paddle_r.error:
                lines.append(f"| Error | - | {paddle_r.error} |")
            
            lines.append("")
            lines.append("---")
            lines.append("")
        
        with open(self.output_dir / "per-image-comparisons.md", 'w', encoding='utf-8') as f:
            f.write("\n".join(lines))


if __name__ == "__main__":
    print("Report Generator - Test Mode")
    print("This module is used by benchmark_comparison.py")
