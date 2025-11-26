#!/usr/bin/env python3
"""
Measure query latency in Elasticsearch
Target: p50 < 100ms, p95 < 200ms, p99 < 500ms
"""
import sys
import time
import json
import argparse
from pathlib import Path
from typing import List, Dict
from datetime import datetime
import statistics

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

try:
    from elasticsearch import Elasticsearch
    from config_cloud import es_config
    ES_AVAILABLE = True
except ImportError as e:
    print(f"Error importing Elasticsearch: {e}")
    print("Install: pip install elasticsearch")
    ES_AVAILABLE = False
    sys.exit(1)


class QueryLatencyMeasurer:
    def __init__(self, es_client: Elasticsearch):
        self.es = es_client
        self.query_results: Dict[str, List[float]] = {}
    
    def get_test_queries(self) -> List[Dict]:
        """Get list of test queries to measure"""
        return [
            {
                'name': 'Simple term query (region)',
                'description': 'Filter by region - most common query',
                'query': {
                    'term': {'region': 'US'}
                },
                'size': 10
            },
            {
                'name': 'Range query (risk_score)',
                'description': 'Filter by risk score range',
                'query': {
                    'range': {
                        'risk_score': {
                            'gte': 0.7,
                            'lte': 1.0
                        }
                    }
                },
                'size': 100
            },
            {
                'name': 'Bool query (multi-condition)',
                'description': 'Multiple conditions with AND/OR',
                'query': {
                    'bool': {
                        'must': [
                            {'term': {'region': 'US'}},
                            {'range': {'risk_score': {'gte': 0.8}}}
                        ]
                    }
                },
                'size': 50
            },
            {
                'name': 'Match query (text search)',
                'description': 'Full-text search on URL field',
                'query': {
                    'match': {
                        'url': 'phishing'
                    }
                },
                'size': 20
            },
            {
                'name': 'Term query (exact match)',
                'description': 'Exact match on keyword field',
                'query': {
                    'term': {
                        'region.keyword': 'US'
                    }
                },
                'size': 10
            },
            {
                'name': 'Aggregation (terms)',
                'description': 'Group by region with count',
                'query': {
                    'match_all': {}
                },
                'size': 0,
                'aggs': {
                    'by_region': {
                        'terms': {
                            'field': 'region',
                            'size': 10
                        }
                    }
                }
            },
            {
                'name': 'Aggregation (avg risk_score)',
                'description': 'Average risk score per region',
                'query': {
                    'match_all': {}
                },
                'size': 0,
                'aggs': {
                    'by_region': {
                        'terms': {'field': 'region'},
                        'aggs': {
                            'avg_risk': {
                                'avg': {'field': 'risk_score'}
                            }
                        }
                    }
                }
            },
            {
                'name': 'Date range query',
                'description': 'Filter by timestamp range',
                'query': {
                    'range': {
                        'timestamp': {
                            'gte': 'now-1d',
                            'lte': 'now'
                        }
                    }
                },
                'size': 100
            },
            {
                'name': 'Complex bool with aggregation',
                'description': 'Multi-condition query with aggregation',
                'query': {
                    'bool': {
                        'must': [
                            {'range': {'risk_score': {'gte': 0.7}}}
                        ],
                        'should': [
                            {'term': {'region': 'US'}},
                            {'term': {'region': 'EU'}}
                        ],
                        'minimum_should_match': 1
                    }
                },
                'size': 0,
                'aggs': {
                    'risk_distribution': {
                        'histogram': {
                            'field': 'risk_score',
                            'interval': 0.1
                        }
                    }
                }
            },
            {
                'name': 'Sort query (by risk_score)',
                'description': 'Query with sorting',
                'query': {
                    'match_all': {}
                },
                'size': 100,
                'sort': [
                    {'risk_score': {'order': 'desc'}},
                    {'timestamp': {'order': 'desc'}}
                ]
            }
        ]
    
    def measure_query_latency(self, query_def: Dict, num_samples: int = 50) -> Dict:
        """
        Measure latency for a specific query
        Returns statistics including p50, p95, p99
        """
        query_name = query_def['name']
        latencies = []
        
        # Build search body
        search_body = {
            'query': query_def['query'],
            'size': query_def.get('size', 10)
        }
        
        if 'aggs' in query_def:
            search_body['aggs'] = query_def['aggs']
        
        if 'sort' in query_def:
            search_body['sort'] = query_def['sort']
        
        # Run multiple samples
        for i in range(num_samples):
            try:
                start_time = time.time()
                result = self.es.search(
                    index='phish-*',
                    body=search_body,
                    request_timeout=30
                )
                end_time = time.time()
                
                latency_ms = (end_time - start_time) * 1000
                latencies.append(latency_ms)
                
            except Exception as e:
                print(f"  Error in sample {i+1}: {e}")
                continue
        
        if not latencies:
            return {
                'success': False,
                'error': 'No successful measurements'
            }
        
        # Calculate statistics
        latencies.sort()
        n = len(latencies)
        
        p50 = latencies[int(n * 0.50)]
        p95 = latencies[int(n * 0.95)]
        p99 = latencies[int(n * 0.99)] if n > 1 else latencies[0]
        
        avg = statistics.mean(latencies)
        median = statistics.median(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        
        # Check targets
        p50_target_met = p50 < 100
        p95_target_met = p95 < 200
        p99_target_met = p99 < 500
        
        return {
            'success': True,
            'query_name': query_name,
            'description': query_def.get('description', ''),
            'samples': n,
            'statistics': {
                'average': avg,
                'median': median,
                'min': min_latency,
                'max': max_latency,
                'p50': p50,
                'p95': p95,
                'p99': p99
            },
            'targets_met': {
                'p50': p50_target_met,
                'p95': p95_target_met,
                'p99': p99_target_met
            },
            'latencies': latencies
        }
    
    def run_measurements(self, num_samples: int = 50, query_filter: List[str] = None) -> Dict:
        """
        Run latency measurements for all test queries
        """
        print(f"\n{'='*70}")
        print(f"QUERY LATENCY MEASUREMENT")
        print(f"{'='*70}")
        print(f"Samples per query: {num_samples}")
        print(f"Target: p50 < 100ms, p95 < 200ms, p99 < 500ms")
        print(f"{'='*70}\n")
        
        # Get test queries
        test_queries = self.get_test_queries()
        
        # Filter queries if specified
        if query_filter:
            test_queries = [q for q in test_queries if any(f.lower() in q['name'].lower() for f in query_filter)]
        
        print(f"Testing {len(test_queries)} query types...\n")
        
        all_results = []
        overall_stats = {
            'total_queries': len(test_queries),
            'passed_queries': 0,
            'failed_queries': 0
        }
        
        for i, query_def in enumerate(test_queries, 1):
            print(f"[{i}/{len(test_queries)}] Testing: {query_def['name']}")
            print(f"  Description: {query_def.get('description', 'N/A')}")
            
            result = self.measure_query_latency(query_def, num_samples)
            
            if result.get('success'):
                stats = result['statistics']
                targets = result['targets_met']
                
                print(f"  Results: {result['samples']} samples")
                print(f"    Average: {stats['average']:.2f} ms")
                print(f"    P50: {stats['p50']:.2f} ms {'[PASS]' if targets['p50'] else '[FAIL]'} (< 100ms)")
                print(f"    P95: {stats['p95']:.2f} ms {'[PASS]' if targets['p95'] else '[FAIL]'} (< 200ms)")
                print(f"    P99: {stats['p99']:.2f} ms {'[PASS]' if targets['p99'] else '[FAIL]'} (< 500ms)")
                
                all_passed = targets['p50'] and targets['p95'] and targets['p99']
                if all_passed:
                    overall_stats['passed_queries'] += 1
                    print(f"  Overall: PASS")
                else:
                    overall_stats['failed_queries'] += 1
                    print(f"  Overall: FAIL")
                
                all_results.append(result)
            else:
                print(f"  Error: {result.get('error', 'Unknown error')}")
                overall_stats['failed_queries'] += 1
                all_results.append(result)
            
            print()
        
        # Calculate overall statistics across all queries
        all_latencies = []
        for result in all_results:
            if result.get('success'):
                all_latencies.extend(result.get('latencies', []))
        
        if all_latencies:
            all_latencies.sort()
            n = len(all_latencies)
            
            overall_p50 = all_latencies[int(n * 0.50)]
            overall_p95 = all_latencies[int(n * 0.95)]
            overall_p99 = all_latencies[int(n * 0.99)] if n > 1 else all_latencies[0]
            
            overall_avg = statistics.mean(all_latencies)
            
            # Print summary
            print(f"{'='*70}")
            print(f"OVERALL SUMMARY")
            print(f"{'='*70}")
            print(f"Total queries tested: {overall_stats['total_queries']}")
            print(f"Passed: {overall_stats['passed_queries']}")
            print(f"Failed: {overall_stats['failed_queries']}")
            print(f"\nOverall Latency (across all queries):")
            print(f"  Average: {overall_avg:.2f} ms")
            print(f"  P50: {overall_p50:.2f} ms {'[PASS]' if overall_p50 < 100 else '[FAIL]'} (< 100ms)")
            print(f"  P95: {overall_p95:.2f} ms {'[PASS]' if overall_p95 < 200 else '[FAIL]'} (< 200ms)")
            print(f"  P99: {overall_p99:.2f} ms {'[PASS]' if overall_p99 < 500 else '[FAIL]'} (< 500ms)")
            
            overall_pass = overall_p50 < 100 and overall_p95 < 200 and overall_p99 < 500
            print(f"\nOverall Result: {'PASS' if overall_pass else 'FAIL'}")
            print(f"{'='*70}\n")
            
            return {
                'success': True,
                'overall_stats': overall_stats,
                'overall_latency': {
                    'average': overall_avg,
                    'p50': overall_p50,
                    'p95': overall_p95,
                    'p99': overall_p99
                },
                'overall_targets_met': {
                    'p50': overall_p50 < 100,
                    'p95': overall_p95 < 200,
                    'p99': overall_p99 < 500
                },
                'query_results': all_results
            }
        else:
            print("ERROR: No successful measurements!")
            return {
                'success': False,
                'error': 'No successful measurements',
                'overall_stats': overall_stats,
                'query_results': all_results
            }


def main():
    parser = argparse.ArgumentParser(
        description='Measure query latency in Elasticsearch'
    )
    parser.add_argument('--samples', type=int, default=50,
                       help='Number of samples per query (default: 50)')
    parser.add_argument('--query', type=str, action='append',
                       help='Filter queries by name (can be used multiple times)')
    parser.add_argument('--output', type=str, default='query_latency_results.json',
                       help='Output file for results (default: query_latency_results.json)')
    
    args = parser.parse_args()
    
    if not ES_AVAILABLE:
        print("Elasticsearch not available")
        sys.exit(1)
    
    # Connect to Elasticsearch
    print("Connecting to Elasticsearch...")
    es_client = Elasticsearch(**es_config.get_client_args())
    
    if not es_client.ping():
        print("Error: Cannot connect to Elasticsearch")
        sys.exit(1)
    
    print(f"Connected to Elasticsearch ({'Cloud' if es_config.is_cloud() else 'Local'})")
    
    # Check cluster health
    try:
        health = es_client.cluster.health()
        print(f"Cluster status: {health['status']}")
        print(f"Number of nodes: {health['number_of_nodes']}")
        
        # Check document count
        count = es_client.count(index='phish-*')['count']
        print(f"Total documents: {count:,}")
        print()
    except Exception as e:
        print(f"Warning: Could not get cluster info: {e}")
    
    # Run measurements
    measurer = QueryLatencyMeasurer(es_client)
    results = measurer.run_measurements(args.samples, args.query)
    
    # Save results
    if results.get('success'):
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to {args.output}")
    
    # Exit with appropriate code
    if results.get('success') and results.get('overall_targets_met', {}).get('p50') and \
       results.get('overall_targets_met', {}).get('p95') and results.get('overall_targets_met', {}).get('p99'):
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()

