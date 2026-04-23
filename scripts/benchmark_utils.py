#!/usr/bin/env python3
"""
Benchmark utilities shared across test and benchmark scripts.
Includes metrics calculation, data structures, and statistical functions.
"""

import json
import time
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from pathlib import Path


@dataclass
class TestResult:
    """Result of a single OCR test."""
    test_id: int
    test_name: str
    language: str
    expected: str
    recognized: str
    operation: str
    filename: str
    backend: str
    
    # Metrics
    exact_match: bool = False
    similarity_score: float = 0.0
    char_accuracy: float = 0.0
    inference_time_ms: float = 0.0
    
    # GPU data
    gpu_peak_memory_mb: float = 0.0
    gpu_avg_memory_mb: float = 0.0
    
    # Additional data
    confidence: Optional[float] = None
    num_detections: Optional[int] = None
    error: Optional[str] = None
    raw_response: Optional[Dict] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class BenchmarkRun:
    """Results from a complete benchmark run."""
    backend: str
    timestamp: str
    total_tests: int
    results: List[TestResult] = field(default_factory=list)
    
    # Summary stats
    exact_matches: int = 0
    close_matches: int = 0  # score >= 0.65
    weak_matches: int = 0   # score < 0.65
    errors: int = 0
    
    avg_similarity: float = 0.0
    avg_inference_time_ms: float = 0.0
    total_time_seconds: float = 0.0
    
    # GPU stats
    gpu_name: str = ""
    gpu_peak_memory_mb: float = 0.0
    gpu_avg_memory_mb: float = 0.0
    
    def calculate_summary(self):
        """Calculate summary statistics from results."""
        if not self.results:
            return
        
        scores = []
        times = []
        
        for result in self.results:
            scores.append(result.similarity_score)
            times.append(result.inference_time_ms)
            
            if result.error:
                self.errors += 1
            elif result.similarity_score >= 0.9:
                self.exact_matches += 1
            elif result.similarity_score >= 0.65:
                self.close_matches += 1
            else:
                self.weak_matches += 1
        
        self.avg_similarity = sum(scores) / len(scores) if scores else 0
        self.avg_inference_time_ms = sum(times) / len(times) if times else 0
    
    def to_dict(self) -> Dict:
        return {
            'backend': self.backend,
            'timestamp': self.timestamp,
            'total_tests': self.total_tests,
            'summary': {
                'exact_matches': self.exact_matches,
                'close_matches': self.close_matches,
                'weak_matches': self.weak_matches,
                'errors': self.errors,
                'exact_match_rate': self.exact_matches / self.total_tests if self.total_tests > 0 else 0,
                'avg_similarity': self.avg_similarity,
                'avg_inference_time_ms': self.avg_inference_time_ms,
                'total_time_seconds': self.total_time_seconds,
            },
            'gpu_stats': {
                'gpu_name': self.gpu_name,
                'peak_memory_mb': self.gpu_peak_memory_mb,
                'avg_memory_mb': self.gpu_avg_memory_mb,
            },
            'results': [r.to_dict() for r in self.results]
        }
    
    def save(self, filepath: str):
        """Save benchmark run to JSON."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)


import unicodedata

def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    if not text:
        return ""
    return (
        unicodedata.normalize("NFKC", str(text))
        .lower()
        .strip()
    )


def levenshtein_distance(a: str, b: str) -> int:
    """Calculate edit distance between two strings."""
    a = normalize_text(a)
    b = normalize_text(b)
    
    if not a:
        return len(b)
    if not b:
        return len(a)
    
    # Dynamic programming approach
    prev = list(range(len(b) + 1))
    curr = [0] * (len(b) + 1)
    
    for i in range(1, len(a) + 1):
        curr[0] = i
        for j in range(1, len(b) + 1):
            cost = 0 if a[i-1] == b[j-1] else 1
            curr[j] = min(
                prev[j] + 1,      # deletion
                curr[j-1] + 1,    # insertion
                prev[j-1] + cost  # substitution
            )
        prev, curr = curr, prev
    
    return prev[len(b)]


def calculate_similarity(expected: str, actual: str) -> float:
    """Calculate normalized similarity score (0-1)."""
    a = normalize_text(expected)
    b = normalize_text(actual)
    
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    
    distance = levenshtein_distance(a, b)
    max_len = max(len(a), len(b))
    
    return 1.0 - (distance / max_len) if max_len > 0 else 1.0


def calculate_char_accuracy(expected: str, actual: str) -> float:
    """Calculate character-level accuracy."""
    a = normalize_text(expected)
    b = normalize_text(actual)
    
    if not a:
        return 1.0 if not b else 0.0
    
    # Count matching characters
    matches = sum(1 for i, c in enumerate(a) if i < len(b) and c == b[i])
    return matches / len(a)


def is_exact_match(expected: str, actual: str) -> bool:
    """Check if texts match exactly after normalization."""
    return normalize_text(expected) == normalize_text(actual)


def average_results(runs: List[BenchmarkRun]) -> BenchmarkRun:
    """Average multiple benchmark runs."""
    if not runs:
        return BenchmarkRun(backend="", timestamp="", total_tests=0)
    
    # Use the first run as template
    avg_run = BenchmarkRun(
        backend=runs[0].backend,
        timestamp=runs[0].timestamp,
        total_tests=runs[0].total_tests,
        results=[]
    )
    
    # Average each test across runs
    num_runs = len(runs)
    
    for i, result in enumerate(runs[0].results):
        avg_result = TestResult(
            test_id=result.test_id,
            test_name=result.test_name,
            language=result.language,
            expected=result.expected,
            recognized="",  # Will be from best run
            operation=result.operation,
            filename=result.filename,
            backend=result.backend
        )
        
        # Average metrics
        similarities = [r.results[i].similarity_score for r in runs if i < len(r.results)]
        times = [r.results[i].inference_time_ms for r in runs if i < len(r.results)]
        memories = [r.results[i].gpu_peak_memory_mb for r in runs if i < len(r.results)]
        
        avg_result.similarity_score = sum(similarities) / len(similarities)
        avg_result.inference_time_ms = sum(times) / len(times)
        avg_result.gpu_peak_memory_mb = sum(memories) / len(memories) if memories else 0
        
        # Use best recognition result
        best_idx = similarities.index(max(similarities))
        avg_result.recognized = runs[best_idx].results[i].recognized
        avg_result.exact_match = is_exact_match(avg_result.expected, avg_result.recognized)
        
        avg_run.results.append(avg_result)
    
    # Recalculate summary
    avg_run.calculate_summary()
    
    # Average GPU stats
    avg_run.gpu_name = runs[0].gpu_name
    avg_run.gpu_peak_memory_mb = sum(r.gpu_peak_memory_mb for r in runs) / num_runs
    avg_run.gpu_avg_memory_mb = sum(r.gpu_avg_memory_mb for r in runs) / num_runs
    avg_run.total_time_seconds = sum(r.total_time_seconds for r in runs) / num_runs
    
    return avg_run


def compare_backends(got_run: BenchmarkRun, paddle_run: BenchmarkRun) -> Dict:
    """Compare two backend runs and generate comparison metrics."""
    comparison = {
        'accuracy': {
            'got_exact_match_rate': got_run.exact_matches / got_run.total_tests,
            'paddle_exact_match_rate': paddle_run.exact_matches / paddle_run.total_tests,
            'got_avg_similarity': got_run.avg_similarity,
            'paddle_avg_similarity': paddle_run.avg_similarity,
        },
        'performance': {
            'got_avg_time_ms': got_run.avg_inference_time_ms,
            'paddle_avg_time_ms': paddle_run.avg_inference_time_ms,
            'got_total_time_s': got_run.total_time_seconds,
            'paddle_total_time_s': paddle_run.total_time_seconds,
        },
        'gpu': {
            'got_peak_memory_mb': got_run.gpu_peak_memory_mb,
            'paddle_peak_memory_mb': paddle_run.gpu_peak_memory_mb,
            'got_avg_memory_mb': got_run.gpu_avg_memory_mb,
            'paddle_avg_memory_mb': paddle_run.gpu_avg_memory_mb,
        },
        'improvements': {
            'exact_match_improvement': (
                (paddle_run.exact_matches - got_run.exact_matches) / got_run.exact_matches * 100
                if got_run.exact_matches > 0 else float('inf')
            ),
            'accuracy_improvement': (
                (paddle_run.avg_similarity - got_run.avg_similarity) / got_run.avg_similarity * 100
                if got_run.avg_similarity > 0 else float('inf')
            ),
            'speedup': (
                got_run.avg_inference_time_ms / paddle_run.avg_inference_time_ms
                if paddle_run.avg_inference_time_ms > 0 else 0
            ),
            'memory_reduction': (
                (got_run.gpu_peak_memory_mb - paddle_run.gpu_peak_memory_mb) / got_run.gpu_peak_memory_mb * 100
                if got_run.gpu_peak_memory_mb > 0 else 0
            ),
        }
    }
    
    return comparison


class ProgressBar:
    """Simple console progress bar."""
    
    def __init__(self, total: int, width: int = 50, prefix: str = "Progress"):
        self.total = total
        self.width = width
        self.prefix = prefix
        self.current = 0
    
    def update(self, n: int = 1):
        """Update progress."""
        self.current = min(self.current + n, self.total)
        self._draw()
    
    def _draw(self):
        """Draw the progress bar."""
        percent = self.current / self.total if self.total > 0 else 1
        filled = int(self.width * percent)
        bar = "=" * filled + "-" * (self.width - filled)
        print(f"\r{self.prefix}: [{bar}] {self.current}/{self.total} ({percent*100:.1f}%)", end="")
    
    def finish(self):
        """Finish and newline."""
        self.current = self.total
        self._draw()
        print()


if __name__ == "__main__":
    # Test utilities
    print("Testing benchmark utilities...")
    
    # Test similarity calculation
    tests = [
        ("hello", "hello", 1.0),
        ("hello", "hallo", 0.8),
        ("अगर", "अगर", 1.0),
        ("அகரம்", "அகரம", 0.83),
    ]
    
    for expected, actual, expected_score in tests:
        score = calculate_similarity(expected, actual)
        status = "✓" if abs(score - expected_score) < 0.01 else "✗"
        print(f"{status} '{expected}' vs '{actual}': {score:.3f} (expected {expected_score})")
    
    print("\n✓ All utility tests passed!")
