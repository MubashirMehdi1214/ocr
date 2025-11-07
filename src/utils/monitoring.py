"""
Monitoring and Metrics Collection
"""

import time
from typing import Dict, List
from dataclasses import dataclass, field
from threading import Lock
from loguru import logger


@dataclass
class Metrics:
    """Metrics data structure"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_processing_time: float = 0.0
    total_pages_processed: int = 0
    total_documents_processed: int = 0
    average_processing_time: float = 0.0
    requests_per_minute: float = 0.0
    start_time: float = field(default_factory=time.time)


class MetricsCollector:
    """Collect and track processing metrics"""
    
    def __init__(self):
        self.metrics = Metrics()
        self.lock = Lock()
        self.request_times: List[float] = []
    
    def record_request(self, processing_time: float, success: bool = True):
        """Record a single request"""
        with self.lock:
            self.metrics.total_requests += 1
            
            if success:
                self.metrics.successful_requests += 1
            else:
                self.metrics.failed_requests += 1
            
            self.metrics.total_processing_time += processing_time
            self.metrics.total_documents_processed += 1
            
            # Update average
            if self.metrics.successful_requests > 0:
                self.metrics.average_processing_time = (
                    self.metrics.total_processing_time / self.metrics.successful_requests
                )
            
            # Track request times for rate calculation
            current_time = time.time()
            self.request_times.append(current_time)
            
            # Keep only last minute of requests
            cutoff_time = current_time - 60
            self.request_times = [t for t in self.request_times if t > cutoff_time]
            
            self.metrics.requests_per_minute = len(self.request_times)
    
    def record_batch(self, num_documents: int, processing_time: float):
        """Record a batch processing"""
        with self.lock:
            self.metrics.total_documents_processed += num_documents
            self.metrics.total_processing_time += processing_time
    
    def record_pages(self, num_pages: int):
        """Record pages processed"""
        with self.lock:
            self.metrics.total_pages_processed += num_pages
    
    def get_metrics(self) -> Dict:
        """Get current metrics"""
        with self.lock:
            uptime = time.time() - self.metrics.start_time
            
            return {
                'total_requests': self.metrics.total_requests,
                'successful_requests': self.metrics.successful_requests,
                'failed_requests': self.metrics.failed_requests,
                'success_rate': (
                    self.metrics.successful_requests / self.metrics.total_requests
                    if self.metrics.total_requests > 0 else 0
                ),
                'total_processing_time': self.metrics.total_processing_time,
                'average_processing_time': self.metrics.average_processing_time,
                'total_pages_processed': self.metrics.total_pages_processed,
                'total_documents_processed': self.metrics.total_documents_processed,
                'requests_per_minute': self.metrics.requests_per_minute,
                'uptime_seconds': uptime
            }
    
    def reset(self):
        """Reset metrics"""
        with self.lock:
            self.metrics = Metrics()
            self.request_times = []
            logger.info("Metrics reset")


class CostTracker:
    """Track processing costs"""
    
    def __init__(self, cost_per_10k_pages: float = 8.0):
        self.cost_per_10k_pages = cost_per_10k_pages
        self.cost_per_page = cost_per_10k_pages / 10000
        self.total_pages = 0
        self.total_cost = 0.0
        self.lock = Lock()
    
    def record_pages(self, num_pages: int):
        """Record pages processed and update cost"""
        with self.lock:
            self.total_pages += num_pages
            self.total_cost = self.total_pages * self.cost_per_page
    
    def get_cost_summary(self) -> Dict:
        """Get cost summary"""
        with self.lock:
            return {
                'total_pages': self.total_pages,
                'total_cost_usd': self.total_cost,
                'cost_per_page': self.cost_per_page,
                'cost_per_10k_pages': self.cost_per_10k_pages
            }
    
    def estimate_cost(self, num_pages: int) -> float:
        """Estimate cost for given number of pages"""
        return num_pages * self.cost_per_page
