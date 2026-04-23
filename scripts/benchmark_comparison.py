#!/usr/bin/env python3
"""
Main benchmark comparison script for GOT-OCR vs PP-OCRv5.
Runs 240 tests total (20 images × 2 backends × 2 scenarios × 3 runs).
"""

import sys
import json
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from benchmark_utils import (
    TestResult, BenchmarkRun, calculate_similarity,
    is_exact_match, average_results, compare_backends,
    ProgressBar
)
from gpu_monitor import create_monitor


class OCRBackendTester:
    """Test a single OCR backend."""
    
    def __init__(self, backend_name: str, url: str, port: int):
        self.backend_name = backend_name
        self.url = url
        self.port = port
        self.base_url = f"http://127.0.0.1:{port}"
    
    def is_available(self) -> bool:
        """Check if backend is running."""
        try:
            response = urllib.request.urlopen(
                f"{self.base_url}/health",
                timeout=5
            )
            data = json.loads(response.read().decode('utf-8'))
            return data.get('ok', False)
        except:
            return False
    
    def recognize(self, image_data_url: str, source_lang: str, operation: str = "normal") -> Dict:
        """Send recognition request to backend."""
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


class BenchmarkRunner:
    """Main benchmark runner."""
    
    def __init__(self, runs_per_test: int = 3):
        self.runs_per_test = runs_per_test
        self.got_backend = OCRBackendTester("GOT-OCR", "got-ocr", 5055)
        self.paddle_backend = OCRBackendTester("PaddleOCR", "paddleocr-v5", 5057)
        
        # Results storage
        self.got_results: List[BenchmarkRun] = []
        self.paddle_results: List[BenchmarkRun] = []
        
        # Output directory
        self.output_dir = Path("benchmark-results") / datetime.now().strftime("%Y-%m-%d-%H%M%S")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def load_ground_truth(self) -> List[Dict]:
        """Load ground truth data."""
        gt_path = Path(__file__).parent.parent / "test_data" / "ground_truth.json"
        
        if not gt_path.exists():
            print(f"Ground truth not found at {gt_path}")
            print("Running extract_ground_truth.py...")
            import subprocess
            subprocess.run([sys.executable, "scripts/extract_ground_truth.py"], check=True)
        
        with open(gt_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return data.get('test_cases', [])
    
    def load_image_as_data_url(self, image_path: str) -> str:
        """Load image file and convert to data URL."""
        from PIL import Image
        import io
        import base64
        
        # Resolve path relative to repo root
        repo_root = Path(__file__).parent.parent
        full_path = repo_root / image_path
        
        if not full_path.exists():
            raise FileNotFoundError(f"Image not found: {full_path}")
        
        # Load and convert
        img = Image.open(full_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=95)
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return f"data:image/jpeg;base64,{b64}"
    
    def run_single_test(
        self,
        backend: OCRBackendTester,
        test_case: Dict,
        gpu_monitor
    ) -> TestResult:
        """Run a single test case."""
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
            # Load image
            image_data_url = self.load_image_as_data_url(test_case['image_path'])
            
            # Start GPU monitoring
            gpu_monitor.start()
            
            # Run inference
            start_time = time.time()
            response = backend.recognize(
                image_data_url,
                test_case['language'],
                test_case['operation']
            )
            inference_time = (time.time() - start_time) * 1000  # Convert to ms
            
            # Stop GPU monitoring
            gpu_data = gpu_monitor.stop()
            
            # Extract results
            if response.get('ok'):
                result.recognized = response.get('recognizedText', '')
                result.confidence = response.get('confidence')
                result.num_detections = len(response.get('detections', []))
                result.inference_time_ms = inference_time
                
                # Calculate metrics
                result.similarity_score = calculate_similarity(
                    result.expected,
                    result.recognized
                )
                result.exact_match = is_exact_match(
                    result.expected,
                    result.recognized
                )
                
                # GPU stats
                if gpu_data:
                    memory_values = [d.get('memory_used_mb', 0) for d in gpu_data]
                    if memory_values:
                        result.gpu_peak_memory_mb = max(memory_values)
                        result.gpu_avg_memory_mb = sum(memory_values) / len(memory_values)
                
                result.raw_response = response
            else:
                result.error = response.get('error', 'Unknown error')
                
        except Exception as e:
            result.error = str(e)
            gpu_monitor.stop()
        
        return result
    
    def run_benchmark_for_backend(
        self,
        backend: OCRBackendTester,
        test_cases: List[Dict],
        progress: ProgressBar
    ) -> List[BenchmarkRun]:
        """Run all tests for a backend (multiple runs)."""
        runs = []
        
        for run_num in range(1, self.runs_per_test + 1):
            print(f"\n  Run {run_num}/{self.runs_per_test} for {backend.backend_name}...")
            
            run = BenchmarkRun(
                backend=backend.backend_name,
                timestamp=datetime.now().isoformat(),
                total_tests=len(test_cases)
            )
            
            # Create GPU monitor
            gpu_monitor = create_monitor(gpu_id=0, interval=0.5)
            
            # Run all test cases
            run_start = time.time()
            
            for test_case in test_cases:
                result = self.run_single_test(backend, test_case, gpu_monitor)
                run.results.append(result)
                progress.update(1)
            
            run.total_time_seconds = time.time() - run_start()
            
            # Calculate summary
            run.calculate_summary()
            
            # Get GPU name from monitor
            summary = gpu_monitor.get_summary()
            run.gpu_name = summary.get('gpu_name', 'Unknown')
            run.gpu_peak_memory_mb = summary.get('peak_memory_mb', 0)
            run.gpu_avg_memory_mb = summary.get('avg_memory_mb', 0)
            
            runs.append(run)
            
            # Save individual run
            run.save(self.output_dir / f"results-{backend.backend_name.lower()}-run-{run_num}.json")
        
        return runs
    
    def run_comparison(self):
        """Run complete benchmark comparison."""
        print("=" * 70)
        print("  Indic OCR Backend Benchmark Comparison")
        print("=" * 70)
        print()
        print(f"  GOT-OCR 2.0 vs PP-OCRv5")
        print(f"  {self.runs_per_test} runs per backend")
        print()
        
        # Check backends
        print("Checking backends...")
        if not self.got_backend.is_available():
            print("  ✗ GOT-OCR backend not available on port 5055")
            print("    Start with: python scripts/got_ocr_backend.py")
            return False
        print("  ✓ GOT-OCR backend ready")
        
        if not self.paddle_backend.is_available():
            print("  ✗ PaddleOCR backend not available on port 5057")
            print("    Start with: python scripts/paddleocr_backend.py")
            return False
        print("  ✓ PaddleOCR backend ready")
        
        # Load ground truth
        print("\nLoading ground truth...")
        test_cases = self.load_ground_truth()
        print(f"  ✓ Loaded {len(test_cases)} test cases")
        
        # Calculate total tests
        total_tests = len(test_cases) * 2 * self.runs_per_test
        print(f"\nTotal tests to run: {total_tests}")
        print(f"  ({len(test_cases)} images × 2 backends × {self.runs_per_test} runs)")
        print()
        
        # Create progress bar
        progress = ProgressBar(total=total_tests, prefix="Benchmark Progress")
        
        # Run GOT-OCR benchmark
        print("\n" + "=" * 70)
        print("  Testing GOT-OCR 2.0")
        print("=" * 70)
        self.got_results = self.run_benchmark_for_backend(
            self.got_backend, test_cases, progress
        )
        
        # Run PaddleOCR benchmark
        print("\n" + "=" * 70)
        print("  Testing PP-OCRv5")
        print("=" * 70)
        self.paddle_results = self.run_benchmark_for_backend(
            self.paddle_backend, test_cases, progress
        )
        
        progress.finish()
        
        # Average results across runs
        print("\nAveraging results across runs...")
        got_avg = average_results(self.got_results)
        paddle_avg = average_results(self.paddle_results)
        
        # Save averaged results
        got_avg.save(self.output_dir / "results-got-ocr-averaged.json")
        paddle_avg.save(self.output_dir / "results-paddleocr-averaged.json")
        
        # Generate comparison
        print("Generating comparison report...")
        comparison = compare_backends(got_avg, paddle_avg)
        
        with open(self.output_dir / "comparison.json", 'w') as f:
            json.dump(comparison, f, indent=2)
        
        # Generate reports
        self.generate_reports(got_avg, paddle_avg, comparison)
        
        return True
    
    def generate_reports(self, got_run: BenchmarkRun, paddle_run: BenchmarkRun, comparison: Dict):
        """Generate all report formats."""
        from generate_report import ReportGenerator
        
        generator = ReportGenerator(got_run, paddle_run, comparison, self.output_dir)
        generator.generate_all()


def main():
    """Main entry point."""
    print("\n" + "=" * 70)
    print("  PaddleOCR Backend Benchmark Suite")
    print("=" * 70)
    print()
    print("  This will run a comprehensive comparison between:")
    print("    - GOT-OCR 2.0")
    print("    - PP-OCRv5")
    print()
    print("  Note: Make sure both backends are running before starting.")
    print()
    
    # Parse arguments
    runs = 3
    if len(sys.argv) > 1:
        try:
            runs = int(sys.argv[1])
        except ValueError:
            pass
    
    print(f"Configuration: {runs} runs per backend")
    print()
    
    # Run benchmark
    runner = BenchmarkRunner(runs_per_test=runs)
    success = runner.run_comparison()
    
    if success:
        print("\n" + "=" * 70)
        print("  Benchmark Complete!")
        print("=" * 70)
        print(f"\n  Results saved to: {runner.output_dir}")
        print("\n  Files generated:")
        print("    - results-got-ocr-run-*.json")
        print("    - results-paddleocr-run-*.json")
        print("    - comparison.json")
        print("    - detailed-report.md")
        print("    - summary-console.txt")
        print()
        return 0
    else:
        print("\n" + "=" * 70)
        print("  Benchmark Failed")
        print("=" * 70)
        print("\n  Please ensure both backends are running:")
        print("    - GOT-OCR: python scripts/got_ocr_backend.py")
        print("    - PaddleOCR: python scripts/paddleocr_backend.py")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
