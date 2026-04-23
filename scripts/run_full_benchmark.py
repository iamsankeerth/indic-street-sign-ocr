#!/usr/bin/env python3
"""
Full benchmark comparison: GOT-OCR vs PP-OCRv5
Runs 120 tests total (20 images × 2 backends × 3 runs)
"""

import sys
import json
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import unicodedata

sys.path.insert(0, str(Path(__file__).parent))

from benchmark_utils import (
    TestResult, BenchmarkRun, calculate_similarity,
    is_exact_match, ProgressBar
)
from gpu_monitor import create_monitor


class OCRBackendTester:
    """Test a single OCR backend."""
    
    def __init__(self, backend_name: str, port: int):
        self.backend_name = backend_name
        self.port = port
        self.base_url = f"http://127.0.0.1:{port}"
    
    def is_available(self) -> bool:
        try:
            response = urllib.request.urlopen(
                f"{self.base_url}/health", timeout=5
            )
            data = json.loads(response.read().decode('utf-8'))
            return data.get('ok', False)
        except:
            return False
    
    def recognize(self, image_data_url: str, source_lang: str, operation: str = "normal") -> Dict:
        payload = json.dumps({
            "imageDataUrl": image_data_url,
            "sourceLang": source_lang,
            "targetLang": "eng",
            "operation": operation
        }).encode('utf-8')
        
        req = urllib.request.Request(
            f"{self.base_url}/recognize",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        response = urllib.request.urlopen(req, timeout=120)
        return json.loads(response.read().decode('utf-8'))


class FullBenchmarkRunner:
    """Run full benchmark comparing both backends."""
    
    def __init__(self, runs_per_test: int = 3):
        self.runs_per_test = runs_per_test
        self.got_backend = OCRBackendTester("GOT-OCR", 5055)
        self.paddle_backend = OCRBackendTester("PaddleOCR", 5057)
        self.output_dir = Path("benchmark-results") / datetime.now().strftime("%Y-%m-%d-%H%M%S")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def load_ground_truth(self) -> List[Dict]:
        gt_path = Path(__file__).parent.parent / "test_data" / "ground_truth.json"
        with open(gt_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('test_cases', [])
    
    def load_image_as_data_url(self, image_path: str) -> str:
        from PIL import Image
        import io
        import base64
        
        repo_root = Path(__file__).parent.parent
        full_path = repo_root / image_path
        
        img = Image.open(full_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=95)
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return f"data:image/jpeg;base64,{b64}"
    
    def run_single_test(self, backend: OCRBackendTester, test_case: Dict, 
                       gpu_monitor) -> TestResult:
        result = TestResult(
            test_id=test_case['id'],
            test_name=test_case['name'],
            language=test_case['language'],
            expected=test_case['expected_text'],
            recognized="",
            operation=test_case['operation'],
            filename=test_case['filename'],
            backend=backend.backend_name
        )
        
        try:
            image_data_url = self.load_image_as_data_url(test_case['image_path'])
            
            if backend.backend_name == "PaddleOCR":
                gpu_monitor.start()
            
            start_time = time.time()
            response = backend.recognize(
                image_data_url,
                test_case['language'],
                test_case['operation']
            )
            inference_time = (time.time() - start_time) * 1000
            
            if backend.backend_name == "PaddleOCR":
                gpu_data = gpu_monitor.stop()
                if gpu_data:
                    memory_values = [d.get('memory_used_mb', 0) for d in gpu_data]
                    if memory_values:
                        result.gpu_peak_memory_mb = max(memory_values)
                        result.gpu_avg_memory_mb = sum(memory_values) / len(memory_values)
            
            if response.get('ok'):
                result.recognized = response.get('recognizedText', '')
                result.confidence = response.get('confidence')
                result.num_detections = len(response.get('detections', []))
                result.inference_time_ms = inference_time
                
                result.similarity_score = calculate_similarity(
                    result.expected, result.recognized
                )
                result.exact_match = is_exact_match(
                    result.expected, result.recognized
                )
            else:
                result.error = response.get('error', 'Unknown error')
                
        except Exception as e:
            result.error = str(e)
            if backend.backend_name == "PaddleOCR":
                gpu_monitor.stop()
        
        return result
    
    def run_backend_benchmark(self, backend: OCRBackendTester, test_cases: List[Dict],
                              progress: ProgressBar) -> List[BenchmarkRun]:
        runs = []
        
        for run_num in range(1, self.runs_per_test + 1):
            print(f"\n  {backend.backend_name} - Run {run_num}/{self.runs_per_test}")
            
            run = BenchmarkRun(
                backend=backend.backend_name,
                timestamp=datetime.now().isoformat(),
                total_tests=len(test_cases)
            )
            
            gpu_monitor = create_monitor(gpu_id=0, interval=0.5)
            run_start = time.time()
            
            for test_case in test_cases:
                result = self.run_single_test(backend, test_case, gpu_monitor)
                run.results.append(result)
                progress.update(1)
            
            run.total_time_seconds = time.time() - run_start
            run.calculate_summary()
            
            if backend.backend_name == "PaddleOCR":
                summary = gpu_monitor.get_summary()
                run.gpu_name = summary.get('gpu_name', 'Unknown')
                run.gpu_peak_memory_mb = summary.get('peak_memory_mb', 0)
                run.gpu_avg_memory_mb = summary.get('avg_memory_mb', 0)
            
            runs.append(run)
            run.save(self.output_dir / f"results-{backend.backend_name.lower()}-run-{run_num}.json")
        
        return runs
    
    def average_results(self, runs: List[BenchmarkRun]) -> BenchmarkRun:
        if not runs:
            return BenchmarkRun(backend="", timestamp="", total_tests=0)
        
        avg_run = BenchmarkRun(
            backend=runs[0].backend,
            timestamp=runs[0].timestamp,
            total_tests=runs[0].total_tests
        )
        
        # Aggregate stats
        similarities = []
        times = []
        memories = []
        exact_count = 0
        
        for run in runs:
            for result in run.results:
                similarities.append(result.similarity_score)
                times.append(result.inference_time_ms)
                memories.append(result.gpu_peak_memory_mb)
                if result.exact_match:
                    exact_count += 1
        
        avg_run.exact_matches = exact_count // len(runs) if runs else 0
        avg_run.avg_similarity = sum(similarities) / len(similarities) if similarities else 0
        avg_run.avg_inference_time_ms = sum(times) / len(times) if times else 0
        avg_run.gpu_peak_memory_mb = max(memories) if memories else 0
        avg_run.gpu_avg_memory_mb = sum(memories) / len(memories) if memories else 0
        avg_run.total_time_seconds = sum(r.total_time_seconds for r in runs) / len(runs)
        avg_run.gpu_name = runs[0].gpu_name if runs else ""
        avg_run.results = runs[0].results if runs else []
        
        return avg_run
    
    def generate_comparison_report(self, got_run: BenchmarkRun, paddle_run: BenchmarkRun):
        """Generate comparison report."""
        lines = []
        
        # Calculate improvements
        got_exact_rate = got_run.exact_matches / got_run.total_tests * 100
        paddle_exact_rate = paddle_run.exact_matches / paddle_run.total_tests * 100
        exact_improvement = ((paddle_exact_rate - got_exact_rate) / max(got_exact_rate, 1)) * 100
        
        acc_improvement = ((paddle_run.avg_similarity - got_run.avg_similarity) / 
                          max(got_run.avg_similarity, 0.001)) * 100
        
        speedup = got_run.avg_inference_time_ms / max(paddle_run.avg_inference_time_ms, 1)
        
        memory_reduction = ((got_run.gpu_peak_memory_mb - paddle_run.gpu_peak_memory_mb) / 
                           max(got_run.gpu_peak_memory_mb, 1)) * 100
        
        lines.append("=" * 70)
        lines.append("FULL BENCHMARK COMPARISON: GOT-OCR vs PP-OCRv5")
        lines.append("=" * 70)
        lines.append("")
        lines.append(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append(f"Total Tests: {got_run.total_tests} images x 3 runs = {got_run.total_tests * 3} tests per backend")
        lines.append("")
        
        lines.append("ACCURACY COMPARISON:")
        lines.append(f"  GOT-OCR:     {got_run.exact_matches}/{got_run.total_tests} exact matches ({got_exact_rate:.1f}%)")
        lines.append(f"  PP-OCRv5:    {paddle_run.exact_matches}/{paddle_run.total_tests} exact matches ({paddle_exact_rate:.1f}%)")
        lines.append(f"  Improvement: {exact_improvement:+.0f}%")
        lines.append("")
        
        lines.append("SIMILARITY SCORE:")
        lines.append(f"  GOT-OCR:     {got_run.avg_similarity:.3f}")
        lines.append(f"  PP-OCRv5:    {paddle_run.avg_similarity:.3f}")
        lines.append(f"  Improvement: {acc_improvement:+.0f}%")
        lines.append("")
        
        lines.append("PERFORMANCE:")
        lines.append(f"  GOT-OCR:     {got_run.avg_inference_time_ms/1000:.2f}s avg")
        lines.append(f"  PP-OCRv5:    {paddle_run.avg_inference_time_ms/1000:.2f}s avg")
        lines.append(f"  Speedup:     {speedup:.1f}x faster")
        lines.append("")
        
        lines.append("GPU MEMORY (PP-OCRv5 only):")
        lines.append(f"  GOT-OCR:     {got_run.gpu_peak_memory_mb:.0f}MB")
        lines.append(f"  PP-OCRv5:    {paddle_run.gpu_peak_memory_mb:.0f}MB")
        lines.append(f"  Reduction:   {memory_reduction:.0f}%")
        lines.append("")
        
        lines.append("PER-IMAGE RESULTS:")
        lines.append("-" * 70)
        lines.append(f"{'ID':<4} {'Lang':<6} {'Expected':<15} {'GOT-OCR Result':<20} {'PP-OCRv5 Result':<20} {'GOT':<5} {'PP':<5}")
        lines.append("-" * 70)
        
        for got_r, paddle_r in zip(got_run.results, paddle_run.results):
            exp = got_r.expected[:14] if len(got_r.expected) > 14 else got_r.expected
            got_res = got_r.recognized[:18] if len(got_r.recognized) > 18 else got_r.recognized
            paddle_res = paddle_r.recognized[:18] if len(paddle_r.recognized) > 18 else paddle_r.recognized
            
            got_match = "✓" if got_r.exact_match else "✗"
            paddle_match = "✓" if paddle_r.exact_match else "✗"
            
            lines.append(f"{got_r.test_id:<4} {got_r.language:<6} {exp:<15} {got_res:<20} {paddle_res:<20} {got_match:<5} {paddle_match:<5}")
        
        lines.append("-" * 70)
        lines.append("")
        
        lines.append("SUMMARY:")
        lines.append(f"  PP-OCRv5 shows {exact_improvement:+.0f}% accuracy improvement")
        lines.append(f"  PP-OCRv5 is {speedup:.1f}x faster than GOT-OCR")
        lines.append(f"  PP-OCRv5 uses {memory_reduction:.0f}% less GPU memory")
        lines.append("")
        lines.append("=" * 70)
        
        report = "\n".join(lines)
        
        # Save to file
        with open(self.output_dir / "comparison-report.txt", 'w', encoding='utf-8') as f:
            f.write(report)
        
        # Print to console
        print(report)
    
    def run_full_comparison(self):
        print("=" * 70)
        print("FULL BENCHMARK: GOT-OCR vs PP-OCRv5")
        print("=" * 70)
        print()
        
        # Check backends
        print("Checking backends...")
        if not self.got_backend.is_available():
            print("ERROR: GOT-OCR not available on port 5055")
            return False
        print("  [OK] GOT-OCR ready")
        
        if not self.paddle_backend.is_available():
            print("ERROR: PaddleOCR not available on port 5057")
            return False
        print("  [OK] PaddleOCR ready")
        
        # Load test data
        print("\nLoading ground truth...")
        test_cases = self.load_ground_truth()
        print(f"  [OK] {len(test_cases)} test cases")
        
        total_tests = len(test_cases) * 2 * self.runs_per_test
        print(f"\nTotal tests: {total_tests} ({len(test_cases)} images x 2 backends x {self.runs_per_test} runs)")
        print()
        
        # Create progress bar
        progress = ProgressBar(total=total_tests, prefix="Benchmark")
        
        # Run GOT-OCR benchmark
        print("\n" + "=" * 70)
        print("Testing GOT-OCR 2.0")
        print("=" * 70)
        got_runs = self.run_backend_benchmark(self.got_backend, test_cases, progress)
        
        # Run PaddleOCR benchmark
        print("\n" + "=" * 70)
        print("Testing PP-OCRv5")
        print("=" * 70)
        paddle_runs = self.run_backend_benchmark(self.paddle_backend, test_cases, progress)
        
        progress.finish()
        
        # Average results
        print("\nAveraging results...")
        got_avg = self.average_results(got_runs)
        paddle_avg = self.average_results(paddle_runs)
        
        got_avg.save(self.output_dir / "results-got-ocr-averaged.json")
        paddle_avg.save(self.output_dir / "results-paddleocr-averaged.json")
        
        # Generate report
        print("\nGenerating comparison report...")
        self.generate_comparison_report(got_avg, paddle_avg)
        
        return True


def main():
    print("\n" + "=" * 70)
    print("GOT-OCR vs PP-OCRv5 Full Benchmark Suite")
    print("=" * 70)
    print()
    
    runner = FullBenchmarkRunner(runs_per_test=3)
    success = runner.run_full_comparison()
    
    if success:
        print(f"\n[OK] Benchmark complete!")
        print(f"Results saved to: {runner.output_dir}")
        return 0
    else:
        print("\n[ERROR] Benchmark failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
