#!/usr/bin/env python3
"""
Measure Dashboard Update Latency
Measures end-to-end delay from report submission to when it appears in queries.

Targets:
- < 3s total latency
- < 1s refresh interval

This validates near-real-time analytics capabilities.
"""
import requests
import time
import json
import argparse
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import sys
from pathlib import Path

# Add backend to path for config import
backend_path = Path(__file__).parent.parent / 'backend'
sys.path.insert(0, str(backend_path))

from elasticsearch import Elasticsearch
from config import es_config


class DashboardLatencyMeasurer:
    def __init__(self, api_url: str = "http://localhost:8000"):
        """
        Initialize dashboard latency measurer
        
        Args:
            api_url: API endpoint URL
        """
        self.api_url = api_url
        self.es_client = None
        self.results = {
            'test_start': datetime.utcnow().isoformat(),
            'measurements': [],
            'summary': {}
        }
        
        # Initialize ES client
        try:
            client_args = es_config.get_client_args()
            self.es_client = Elasticsearch(**client_args)
            if not self.es_client.ping():
                raise Exception("Cannot connect to Elasticsearch")
            print(f"✓ Connected to Elasticsearch")
        except Exception as e:
            print(f"⚠ Warning: Could not connect to Elasticsearch directly: {e}")
            print("  Will use API endpoint for queries")
    
    def check_refresh_interval(self) -> Optional[str]:
        """Check Elasticsearch refresh interval setting"""
        try:
            if not self.es_client:
                return None
            
            # Get refresh interval for phish-* indices
            settings = self.es_client.indices.get_settings(
                index='phish-*',
                name='index.refresh_interval'
            )
            
            # Extract refresh interval (check first index)
            for index_name, index_settings in settings.items():
                refresh_interval = index_settings.get('settings', {}).get('index', {}).get('refresh_interval', '1s')
                return refresh_interval
            
            return None
        except Exception as e:
            print(f"Warning: Could not check refresh interval: {e}")
            return None
    
    def submit_test_report(self, test_id: str) -> Tuple[bool, float, Dict]:
        """
        Submit a test report with unique identifier
        
        Returns:
            (success, latency_ms, response_data)
        """
        report = {
            'url': f'http://dashboard-latency-test-{test_id}.example.com',
            'region': 'US',
            'risk_score': 0.85,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'metadata': {
                'test_id': test_id,
                'dashboard_latency_test': True
            }
        }
        
        start_time = time.time()
        try:
            response = requests.post(
                f"{self.api_url}/report",
                json=report,
                timeout=10
            )
            latency = (time.time() - start_time) * 1000
            
            if response.status_code in [200, 201]:
                return (True, latency, response.json())
            else:
                return (False, latency, {'error': f'HTTP {response.status_code}'})
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return (False, latency, {'error': str(e)})
    
    def wait_for_document_es(self, test_id: str, max_wait: float = 5.0, 
                             check_interval: float = 0.1) -> Tuple[bool, float]:
        """
        Wait for document to appear in Elasticsearch
        
        Returns:
            (found, latency_seconds)
        """
        test_url = f'http://dashboard-latency-test-{test_id}.example.com'
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                if self.es_client:
                    # Search for the document
                    result = self.es_client.search(
                        index='phish-*',
                        query={
                            'term': {'url.keyword': test_url}
                        },
                        size=1
                    )
                    
                    if result['hits']['total']['value'] > 0:
                        latency = time.time() - start_time
                        return (True, latency)
                else:
                    # Use API endpoint
                    response = requests.get(
                        f"{self.api_url}/search?q={test_url}",
                        timeout=5
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('total', 0) > 0:
                            latency = time.time() - start_time
                            return (True, latency)
                
                time.sleep(check_interval)
            except Exception:
                time.sleep(check_interval)
        
        return (False, max_wait)
    
    def wait_for_document_api(self, test_id: str, max_wait: float = 5.0,
                              check_interval: float = 0.1) -> Tuple[bool, float]:
        """
        Wait for document to appear via API search
        
        Returns:
            (found, latency_seconds)
        """
        test_url = f'http://dashboard-latency-test-{test_id}.example.com'
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                response = requests.get(
                    f"{self.api_url}/search?q={test_url}",
                    timeout=5
                )
                if response.status_code == 200:
                    data = response.json()
                    if data.get('total', 0) > 0:
                        latency = time.time() - start_time
                        return (True, latency)
                
                time.sleep(check_interval)
            except Exception:
                time.sleep(check_interval)
        
        return (False, max_wait)
    
    def measure_single_latency(self, test_id: str) -> Dict:
        """
        Measure latency for a single report submission
        
        Returns:
            Dictionary with latency measurements
        """
        measurement = {
            'test_id': test_id,
            'submission_time': datetime.utcnow().isoformat()
        }
        
        # Step 1: Submit report
        print(f"  [Test {test_id}] Submitting report...")
        submit_success, submit_latency, submit_response = self.submit_test_report(test_id)
        
        if not submit_success:
            measurement['error'] = submit_response.get('error', 'Unknown error')
            measurement['success'] = False
            return measurement
        
        measurement['submit_latency_ms'] = submit_latency
        measurement['submit_success'] = True
        
        # Step 2: Wait for document to appear in ES (if ES client available)
        if self.es_client:
            print(f"  [Test {test_id}] Waiting for document in Elasticsearch...")
            es_found, es_latency = self.wait_for_document_es(test_id, max_wait=5.0)
            measurement['es_searchable_latency_s'] = es_latency
            measurement['es_searchable'] = es_found
        else:
            measurement['es_searchable'] = None
            measurement['es_searchable_latency_s'] = None
        
        # Step 3: Wait for document to appear via API
        print(f"  [Test {test_id}] Waiting for document via API...")
        api_found, api_latency = self.wait_for_document_api(test_id, max_wait=5.0)
        measurement['api_searchable_latency_s'] = api_latency
        measurement['api_searchable'] = api_found
        
        # Calculate total latency
        if api_found:
            total_latency = submit_latency / 1000 + api_latency  # Convert ms to seconds
            measurement['total_latency_s'] = total_latency
            measurement['total_latency_ms'] = total_latency * 1000
            measurement['success'] = True
            print(f"  [Test {test_id}] ✓ Total latency: {total_latency*1000:.0f}ms")
        else:
            measurement['total_latency_s'] = None
            measurement['total_latency_ms'] = None
            measurement['success'] = False
            print(f"  [Test {test_id}] ✗ Document not found within timeout")
        
        return measurement
    
    def measure_dashboard_latency(self, num_tests: int = 10, 
                                  delay_between_tests: float = 2.0) -> Dict:
        """
        Measure dashboard update latency multiple times
        
        Args:
            num_tests: Number of test reports to submit
            delay_between_tests: Delay between tests (seconds)
        
        Returns:
            Dictionary with all measurements and statistics
        """
        print(f"\n{'='*80}")
        print(f"MEASURING DASHBOARD UPDATE LATENCY")
        print(f"{'='*80}")
        print(f"Number of tests: {num_tests}")
        print(f"Delay between tests: {delay_between_tests}s")
        print()
        
        # Check refresh interval
        print("[1] CHECKING REFRESH INTERVAL")
        print("-" * 80)
        refresh_interval = self.check_refresh_interval()
        if refresh_interval:
            print(f"Refresh Interval: {refresh_interval}")
            # Parse refresh interval (e.g., "1s" -> 1.0)
            if refresh_interval.endswith('s'):
                refresh_seconds = float(refresh_interval[:-1])
            elif refresh_interval.endswith('ms'):
                refresh_seconds = float(refresh_interval[:-2]) / 1000
            else:
                refresh_seconds = float(refresh_interval)
            
            refresh_target_met = refresh_seconds <= 1.0
            print(f"Target: <= 1s")
            print(f"Target Met: {'✓ YES' if refresh_target_met else '✗ NO'}")
        else:
            print("⚠ Could not determine refresh interval")
            refresh_seconds = None
            refresh_target_met = None
        
        self.results['refresh_interval'] = refresh_interval
        self.results['refresh_interval_seconds'] = refresh_seconds
        self.results['refresh_target_met'] = refresh_target_met
        
        # Run multiple tests
        print(f"\n[2] RUNNING {num_tests} LATENCY TESTS")
        print("-" * 80)
        
        measurements = []
        for i in range(num_tests):
            test_id = f"{int(time.time())}-{i}"
            measurement = self.measure_single_latency(test_id)
            measurements.append(measurement)
            
            if i < num_tests - 1:
                time.sleep(delay_between_tests)
        
        self.results['measurements'] = measurements
        
        # Calculate statistics
        print(f"\n[3] CALCULATING STATISTICS")
        print("-" * 80)
        
        successful_tests = [m for m in measurements if m.get('success', False)]
        failed_tests = [m for m in measurements if not m.get('success', False)]
        
        if successful_tests:
            total_latencies = [m['total_latency_ms'] for m in successful_tests]
            submit_latencies = [m['submit_latency_ms'] for m in successful_tests]
            api_latencies = [m.get('api_searchable_latency_s', 0) * 1000 for m in successful_tests if m.get('api_searchable_latency_s')]
            
            stats = {
                'total_tests': num_tests,
                'successful_tests': len(successful_tests),
                'failed_tests': len(failed_tests),
                'success_rate': len(successful_tests) / num_tests,
                'total_latency': {
                    'min_ms': min(total_latencies),
                    'max_ms': max(total_latencies),
                    'avg_ms': sum(total_latencies) / len(total_latencies),
                    'p50_ms': sorted(total_latencies)[len(total_latencies) // 2],
                    'p95_ms': sorted(total_latencies)[int(len(total_latencies) * 0.95)] if len(total_latencies) > 1 else total_latencies[0],
                    'p99_ms': sorted(total_latencies)[int(len(total_latencies) * 0.99)] if len(total_latencies) > 1 else total_latencies[0]
                },
                'submit_latency': {
                    'min_ms': min(submit_latencies),
                    'max_ms': max(submit_latencies),
                    'avg_ms': sum(submit_latencies) / len(submit_latencies)
                },
                'api_searchable_latency': {
                    'min_ms': min(api_latencies) if api_latencies else 0,
                    'max_ms': max(api_latencies) if api_latencies else 0,
                    'avg_ms': sum(api_latencies) / len(api_latencies) if api_latencies else 0
                }
            }
            
            # Check if targets are met
            avg_total_latency_s = stats['total_latency']['avg_ms'] / 1000
            target_met = avg_total_latency_s < 3.0
            
            stats['target_total_latency_s'] = 3.0
            stats['target_met'] = target_met
            
            self.results['summary'] = stats
            self.results['test_end'] = datetime.utcnow().isoformat()
            
            # Print results
            print(f"Total Tests: {num_tests}")
            print(f"Successful: {len(successful_tests)}")
            print(f"Failed: {len(failed_tests)}")
            print(f"Success Rate: {stats['success_rate']*100:.1f}%")
            print()
            print(f"Total Latency (Report → Queryable):")
            print(f"  Average: {stats['total_latency']['avg_ms']:.0f}ms ({avg_total_latency_s:.2f}s)")
            print(f"  Min: {stats['total_latency']['min_ms']:.0f}ms")
            print(f"  Max: {stats['total_latency']['max_ms']:.0f}ms")
            print(f"  P50: {stats['total_latency']['p50_ms']:.0f}ms")
            print(f"  P95: {stats['total_latency']['p95_ms']:.0f}ms")
            print(f"  P99: {stats['total_latency']['p99_ms']:.0f}ms")
            print()
            print(f"Submit Latency (API processing):")
            print(f"  Average: {stats['submit_latency']['avg_ms']:.0f}ms")
            print()
            print(f"API Searchable Latency (ES refresh + query):")
            print(f"  Average: {stats['api_searchable_latency']['avg_ms']:.0f}ms")
            print()
            print(f"Target: < 3s total latency")
            print(f"Target Met: {'✓ YES' if target_met else '✗ NO'}")
            
        else:
            print("✗ All tests failed - cannot calculate statistics")
            self.results['summary'] = {
                'total_tests': num_tests,
                'successful_tests': 0,
                'failed_tests': num_tests,
                'error': 'All tests failed'
            }
        
        print(f"\n{'='*80}\n")
        
        return self.results


def main():
    parser = argparse.ArgumentParser(
        description='Measure dashboard update latency'
    )
    parser.add_argument(
        '--api-url',
        type=str,
        default='http://localhost:8000',
        help='API endpoint URL'
    )
    parser.add_argument(
        '--num-tests',
        type=int,
        default=10,
        help='Number of test reports to submit (default: 10)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=2.0,
        help='Delay between tests in seconds (default: 2.0)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='dashboard_latency_results.json',
        help='Output file for results'
    )
    
    args = parser.parse_args()
    
    measurer = DashboardLatencyMeasurer(api_url=args.api_url)
    results = measurer.measure_dashboard_latency(
        num_tests=args.num_tests,
        delay_between_tests=args.delay
    )
    
    # Save results
    with open(args.output, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"Results saved to: {args.output}")
    
    # Print final summary
    if results.get('summary') and results['summary'].get('successful_tests', 0) > 0:
        summary = results['summary']
        print("\n" + "="*80)
        print("FINAL SUMMARY")
        print("="*80)
        print(f"Refresh Interval: {results.get('refresh_interval', 'N/A')}")
        print(f"  Target Met: {'✓ YES' if results.get('refresh_target_met') else '✗ NO'}")
        print()
        print(f"Total Latency: {summary['total_latency']['avg_ms']:.0f}ms ({summary['total_latency']['avg_ms']/1000:.2f}s)")
        print(f"  Target: < 3s")
        print(f"  Target Met: {'✓ YES' if summary.get('target_met') else '✗ NO'}")
        print("="*80)


if __name__ == '__main__':
    main()

