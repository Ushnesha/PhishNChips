#!/usr/bin/env python3
"""
Performance Monitoring Script
Tracks and reports on cluster performance metrics during testing
"""
import sys
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import argparse

# Add parent directory to path to import config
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


class PerformanceMonitor:
    def __init__(self, es_host: str = None):
        """
        Initialize PerformanceMonitor
        If es_host is None, uses cloud/local config from config_cloud
        """
        if es_host:
            # Legacy support: if es_host is provided, use it
            self.es_client = Elasticsearch([f"http://{es_host}"])
            self.is_cloud = False
        else:
            # Use cloud/local configuration
            self.es_client = Elasticsearch(**es_config.get_client_args())
            self.is_cloud = es_config.is_cloud()
            if self.is_cloud:
                print("Connected to Elasticsearch (Cloud)")
            else:
                print("Connected to Elasticsearch (Local)")
        
        self.metrics_history = []
    
    def get_cluster_stats(self) -> Dict:
        """Get comprehensive cluster statistics"""
        stats = {}
        
        # Cluster health
        health = self.es_client.cluster.health()
        stats['cluster_health'] = {
            'status': health['status'],
            'nodes': health['number_of_nodes'],
            'active_shards': health['active_shards'],
            'relocating_shards': health['relocating_shards'],
            'initializing_shards': health['initializing_shards'],
            'unassigned_shards': health['unassigned_shards'],
            'active_shards_percent': health['active_shards_percent_as_number']
        }
        
        # Node stats
        node_stats = self.es_client.nodes.stats(metric=['indices', 'jvm', 'process'])
        
        # Aggregate node metrics
        total_docs = 0
        total_store_size = 0
        total_indexing_rate = 0
        total_query_rate = 0
        
        for node_id, node in node_stats['nodes'].items():
            total_docs += node['indices']['docs']['count']
            total_store_size += node['indices']['store']['size_in_bytes']
            
            # Indexing stats
            indexing = node['indices']['indexing']
            total_indexing_rate += indexing.get('index_current', 0)
            
            # Search stats
            search = node['indices']['search']
            total_query_rate += search.get('query_current', 0)
        
        stats['indices'] = {
            'total_documents': total_docs,
            'total_store_size_mb': total_store_size / (1024 * 1024),
            'indexing_rate': total_indexing_rate,
            'query_rate': total_query_rate
        }
        
        # Index-specific stats
        indices_stats = self.es_client.indices.stats(index='phish-*')
        stats['phish_indices'] = {}
        
        for index_name, index_data in indices_stats['indices'].items():
            stats['phish_indices'][index_name] = {
                'docs': index_data['total']['docs']['count'],
                'store_size_mb': index_data['total']['store']['size_in_bytes'] / (1024 * 1024),
                'indexing_total': index_data['total']['indexing']['index_total'],
                'indexing_time_ms': index_data['total']['indexing']['index_time_in_millis'],
                'search_total': index_data['total']['search']['query_total'],
                'search_time_ms': index_data['total']['search']['query_time_in_millis']
            }
        
        stats['timestamp'] = datetime.utcnow().isoformat()
        return stats
    
    def get_indexing_throughput(self) -> Dict:
        """Calculate indexing throughput"""
        stats = self.es_client.nodes.stats(metric=['indices'])
        
        total_indexed = 0
        total_time_ms = 0
        
        for node_id, node in stats['nodes'].items():
            indexing = node['indices']['indexing']
            total_indexed += indexing.get('index_total', 0)
            total_time_ms += indexing.get('index_time_in_millis', 0)
        
        throughput = (total_indexed / (total_time_ms / 1000)) if total_time_ms > 0 else 0
        
        return {
            'total_indexed': total_indexed,
            'total_time_seconds': total_time_ms / 1000,
            'throughput_per_second': throughput
        }
    
    def get_query_latency(self, sample_queries: int = 10) -> Dict:
        """Measure query latency with sample queries"""
        latencies = []
        
        test_queries = [
            # Simple term query
            {'query': {'term': {'region': 'US'}}, 'size': 100},
            # Range query
            {'query': {'range': {'risk_score': {'gte': 0.8}}}, 'size': 100},
            # Aggregation query
            {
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
            # Multi-match query
            {'query': {'match': {'url': 'login'}}, 'size': 100},
            # Complex aggregation
            {
                'size': 0,
                'aggs': {
                    'by_region': {
                        'terms': {'field': 'region'},
                        'aggs': {
                            'avg_risk': {'avg': {'field': 'risk_score'}}
                        }
                    }
                }
            }
        ]
        
        for query_body in test_queries:
            start = time.time()
            try:
                # ES 8.x API: use body parameter for full query body
                self.es_client.search(index='phish-*', body=query_body)
                latency = (time.time() - start) * 1000  # Convert to ms
                latencies.append(latency)
            except Exception as e:
                print(f"Query failed: {e}")
        
        if latencies:
            latencies.sort()
            return {
                'samples': len(latencies),
                'min_ms': min(latencies),
                'max_ms': max(latencies),
                'avg_ms': sum(latencies) / len(latencies),
                'p50_ms': latencies[len(latencies) // 2],
                'p95_ms': latencies[int(len(latencies) * 0.95)] if len(latencies) > 1 else latencies[0],
                'p99_ms': latencies[int(len(latencies) * 0.99)] if len(latencies) > 1 else latencies[0]
            }
        return {}
    
    def get_shard_stats(self) -> Dict:
        """Get shard allocation and health stats"""
        shards = self.es_client.cat.shards(index='phish-*', format='json')
        
        shard_stats = {
            'total_shards': 0,
            'primary_shards': 0,
            'replica_shards': 0,
            'started': 0,
            'relocating': 0,
            'initializing': 0,
            'unassigned': 0,
            'by_node': {}
        }
        
        for shard in shards:
            shard_stats['total_shards'] += 1
            
            if shard['prirep'] == 'p':
                shard_stats['primary_shards'] += 1
            else:
                shard_stats['replica_shards'] += 1
            
            state = shard['state'].lower()
            if state == 'started':
                shard_stats['started'] += 1
            elif state == 'relocating':
                shard_stats['relocating'] += 1
            elif state == 'initializing':
                shard_stats['initializing'] += 1
            elif state == 'unassigned':
                shard_stats['unassigned'] += 1
            
            node = shard.get('node', 'unassigned')
            if node not in shard_stats['by_node']:
                shard_stats['by_node'][node] = 0
            shard_stats['by_node'][node] += 1
        
        return shard_stats
    
    def monitor_continuous(self, duration_seconds: int = 60, interval: int = 10):
        """Continuously monitor and collect metrics"""
        print(f"\n{'='*80}")
        print(f"Starting continuous monitoring for {duration_seconds} seconds")
        print(f"Collecting metrics every {interval} seconds")
        print(f"{'='*80}\n")
        
        start_time = time.time()
        iteration = 0
        
        while (time.time() - start_time) < duration_seconds:
            iteration += 1
            timestamp = datetime.utcnow().isoformat()
            
            print(f"\n[{timestamp}] Collecting metrics (iteration {iteration})...")
            
            metrics = {
                'timestamp': timestamp,
                'iteration': iteration,
                'elapsed_seconds': time.time() - start_time
            }
            
            try:
                metrics['cluster_stats'] = self.get_cluster_stats()
                metrics['indexing_throughput'] = self.get_indexing_throughput()
                metrics['shard_stats'] = self.get_shard_stats()
                
                # Print summary
                cluster = metrics['cluster_stats']['cluster_health']
                indices = metrics['cluster_stats']['indices']
                throughput = metrics['indexing_throughput']
                
                print(f"  Cluster: {cluster['status']} | Nodes: {cluster['nodes']} | "
                      f"Active Shards: {cluster['active_shards']}")
                print(f"  Documents: {indices['total_documents']:,} | "
                      f"Store Size: {indices['total_store_size_mb']:.2f} MB")
                print(f"  Indexing Rate: {throughput['throughput_per_second']:.2f} docs/sec")
                
                self.metrics_history.append(metrics)
                
            except Exception as e:
                print(f"  Error collecting metrics: {e}")
            
            # Wait for next interval
            elapsed = time.time() - start_time
            if elapsed < duration_seconds:
                sleep_time = min(interval, duration_seconds - elapsed)
                time.sleep(sleep_time)
        
        print(f"\n{'='*80}")
        print(f"Monitoring completed. Collected {len(self.metrics_history)} metric samples")
        print(f"{'='*80}\n")
    
    def save_metrics(self, filename: str):
        """Save collected metrics to file"""
        with open(filename, 'w') as f:
            json.dump(self.metrics_history, f, indent=2)
        print(f"Metrics saved to {filename}")
    
    def print_summary(self):
        """Print summary of collected metrics"""
        if not self.metrics_history:
            print("No metrics collected")
            return
        
        print(f"\n{'='*80}")
        print(f"Performance Summary")
        print(f"{'='*80}\n")
        
        # Latest metrics
        latest = self.metrics_history[-1]
        
        print("Cluster Health:")
        health = latest['cluster_stats']['cluster_health']
        for key, value in health.items():
            print(f"  {key:25s} : {value}")
        
        print("\nIndex Statistics:")
        indices = latest['cluster_stats']['indices']
        for key, value in indices.items():
            if isinstance(value, float):
                print(f"  {key:25s} : {value:.2f}")
            else:
                print(f"  {key:25s} : {value:,}")
        
        print("\nIndexing Throughput:")
        throughput = latest['indexing_throughput']
        for key, value in throughput.items():
            if isinstance(value, float):
                print(f"  {key:25s} : {value:.2f}")
            else:
                print(f"  {key:25s} : {value:,}")
        
        print("\nShard Distribution:")
        shards = latest['shard_stats']
        for key, value in shards.items():
            if key != 'by_node':
                print(f"  {key:25s} : {value}")
        
        print("\n  Shards by Node:")
        for node, count in shards['by_node'].items():
            print(f"    {node:30s} : {count}")
        
        print("\n" + "="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(description='Monitor Elasticsearch cluster performance')
    parser.add_argument('--es-host', type=str, default=None, 
                       help='Elasticsearch host (optional, defaults to cloud/local from .env)')
    parser.add_argument('--duration', type=int, default=60, help='Monitoring duration in seconds')
    parser.add_argument('--interval', type=int, default=10, help='Sampling interval in seconds')
    parser.add_argument('--output', type=str, help='Output file for metrics (JSON)')
    parser.add_argument('--snapshot', action='store_true', help='Take single snapshot instead of continuous monitoring')
    parser.add_argument('--query-latency', action='store_true', help='Test query latency')
    
    args = parser.parse_args()
    
    if not ES_AVAILABLE:
        print("Error: Elasticsearch client not available")
        sys.exit(1)
    
    # Test connection
    try:
        monitor = PerformanceMonitor(args.es_host)
        if not monitor.es_client.ping():
            print("Error: Cannot connect to Elasticsearch")
            sys.exit(1)
    except Exception as e:
        print(f"Error connecting to Elasticsearch: {e}")
        sys.exit(1)
    
    if args.snapshot:
        print("Taking performance snapshot...")
        stats = monitor.get_cluster_stats()
        print(json.dumps(stats, indent=2))
        
        if args.query_latency:
            print("\nMeasuring query latency...")
            latency = monitor.get_query_latency()
            print(json.dumps(latency, indent=2))
        
    else:
        monitor.monitor_continuous(args.duration, args.interval)
        monitor.print_summary()
        
        if args.output:
            monitor.save_metrics(args.output)


if __name__ == '__main__':
    main()

