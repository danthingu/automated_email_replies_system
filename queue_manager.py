"""
Queue Management System for Email Processing
"""
import asyncio
import json
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import uuid

try:
    import redis.asyncio as redis
except ImportError:
    import redis

from config import get_settings

settings = get_settings()


class EmailQueueManager:
    """
    Queue manager for handling email processing with Redis
    """
    
    def __init__(self):
        """Initialize queue manager with Redis connection"""
        self.settings = get_settings()
        self.redis_client = None
        self.queue_name = "email_processing_queue"
        self.processing_queue = "email_processing_in_progress"
        self.failed_queue = "email_processing_failed"
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = redis.from_url(
                self.settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            print("Connected to Redis successfully")
        except Exception as e:
            print(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.close()
    
    async def enqueue(
        self, 
        email_id: int, 
        priority: int = 5,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add email to processing queue
        
        Args:
            email_id: Email ID to process
            priority: Priority level (1-10, higher = more urgent)
            metadata: Optional metadata
            
        Returns:
            Queue item ID
        """
        if not self.redis_client:
            await self.connect()
        
        queue_id = str(uuid.uuid4())
        queue_item = {
            "queue_id": queue_id,
            "email_id": email_id,
            "priority": priority,
            "metadata": metadata or {},
            "added_at": datetime.utcnow().isoformat(),
            "retry_count": 0,
            "max_retries": 3
        }
        
        try:
            # Add to sorted set with priority as score (higher = processed first)
            await self.redis_client.zadd(
                self.queue_name,
                {json.dumps(queue_item): -priority}  # Negative for descending order
            )
            
            # Store detailed info in hash
            await self.redis_client.hset(
                f"queue_item:{queue_id}",
                mapping={
                    "email_id": email_id,
                    "priority": priority,
                    "status": "queued",
                    "data": json.dumps(queue_item)
                }
            )
            
            print(f"Enqueued email {email_id} with priority {priority}")
            return queue_id
            
        except Exception as e:
            print(f"Error enqueueing email: {e}")
            return ""
    
    async def dequeue(self) -> Optional[Dict]:
        """
        Get next email from queue for processing
        
        Returns:
            Queue item dict or None if queue is empty
        """
        if not self.redis_client:
            await self.connect()
        
        try:
            # Get highest priority item (lowest score due to negative priority)
            items = await self.redis_client.zrange(
                self.queue_name, 
                0, 
                0,
                withscores=True
            )
            
            if not items:
                return None
            
            item_json = items[0][0]
            queue_item = json.loads(item_json)
            
            # Move to processing queue
            await self.redis_client.zrem(self.queue_name, item_json)
            await self.redis_client.zadd(
                self.processing_queue,
                {item_json: datetime.utcnow().timestamp()}
            )
            
            # Update status
            queue_id = queue_item["queue_id"]
            await self.redis_client.hset(
                f"queue_item:{queue_id}",
                "status",
                "processing"
            )
            
            return queue_item
            
        except Exception as e:
            print(f"Error dequeuing email: {e}")
            return None
    
    async def mark_completed(self, queue_id: str):
        """
        Mark queue item as completed
        
        Args:
            queue_id: Queue item ID
        """
        if not self.redis_client:
            await self.connect()
        
        try:
            # Update status
            await self.redis_client.hset(
                f"queue_item:{queue_id}",
                "status",
                "completed"
            )
            
            # Remove from processing queue
            items = await self.redis_client.zrange(self.processing_queue, 0, -1)
            for item_json in items:
                item = json.loads(item_json)
                if item.get("queue_id") == queue_id:
                    await self.redis_client.zrem(self.processing_queue, item_json)
                    break
            
            print(f"Marked queue item {queue_id} as completed")
            
        except Exception as e:
            print(f"Error marking completed: {e}")
    
    async def mark_failed(self, queue_id: str, error_message: str):
        """
        Mark queue item as failed and retry if possible
        
        Args:
            queue_id: Queue item ID
            error_message: Error message
        """
        if not self.redis_client:
            await self.connect()
        
        try:
            # Get item details
            item_data = await self.redis_client.hget(
                f"queue_item:{queue_id}",
                "data"
            )
            
            if not item_data:
                return
            
            queue_item = json.loads(item_data)
            retry_count = queue_item.get("retry_count", 0)
            max_retries = queue_item.get("max_retries", 3)
            
            if retry_count < max_retries:
                # Retry: increment counter and re-queue with lower priority
                queue_item["retry_count"] = retry_count + 1
                queue_item["last_error"] = error_message
                queue_item["last_retry_at"] = datetime.utcnow().isoformat()
                
                new_priority = queue_item["priority"] - 1  # Lower priority for retries
                
                await self.redis_client.zadd(
                    self.queue_name,
                    {json.dumps(queue_item): -new_priority}
                )
                
                await self.redis_client.hset(
                    f"queue_item:{queue_id}",
                    mapping={
                        "status": "retry",
                        "data": json.dumps(queue_item)
                    }
                )
                
                print(f"Retrying queue item {queue_id} (attempt {retry_count + 1}/{max_retries})")
            else:
                # Max retries exceeded: move to failed queue
                queue_item["error_message"] = error_message
                queue_item["failed_at"] = datetime.utcnow().isoformat()
                
                await self.redis_client.zadd(
                    self.failed_queue,
                    {json.dumps(queue_item): datetime.utcnow().timestamp()}
                )
                
                await self.redis_client.hset(
                    f"queue_item:{queue_id}",
                    mapping={
                        "status": "failed",
                        "data": json.dumps(queue_item)
                    }
                )
                
                print(f"Queue item {queue_id} failed after {max_retries} retries")
            
            # Remove from processing queue
            items = await self.redis_client.zrange(self.processing_queue, 0, -1)
            for item_json in items:
                item = json.loads(item_json)
                if item.get("queue_id") == queue_id:
                    await self.redis_client.zrem(self.processing_queue, item_json)
                    break
            
        except Exception as e:
            print(f"Error marking failed: {e}")
    
    async def get_queue_stats(self) -> Dict:
        """
        Get queue statistics
        
        Returns:
            Dictionary with queue stats
        """
        if not self.redis_client:
            await self.connect()
        
        try:
            queued_count = await self.redis_client.zcard(self.queue_name)
            processing_count = await self.redis_client.zcard(self.processing_queue)
            failed_count = await self.redis_client.zcard(self.failed_queue)
            
            return {
                "queued": queued_count,
                "processing": processing_count,
                "failed": failed_count,
                "total": queued_count + processing_count + failed_count
            }
        except Exception as e:
            print(f"Error getting queue stats: {e}")
            return {"queued": 0, "processing": 0, "failed": 0, "total": 0}
    
    async def cleanup_stale_items(self, timeout_seconds: int = 300):
        """
        Clean up stale items stuck in processing
        
        Args:
            timeout_seconds: Timeout for processing items
        """
        if not self.redis_client:
            await self.connect()
        
        try:
            cutoff_time = (datetime.utcnow() - timedelta(seconds=timeout_seconds)).timestamp()
            
            # Get items older than cutoff
            stale_items = await self.redis_client.zrangebyscore(
                self.processing_queue,
                0,
                cutoff_time
            )
            
            for item_json in stale_items:
                queue_item = json.loads(item_json)
                queue_id = queue_item["queue_id"]
                
                # Mark as failed with timeout error
                await self.mark_failed(
                    queue_id,
                    f"Processing timeout after {timeout_seconds} seconds"
                )
            
            if stale_items:
                print(f"Cleaned up {len(stale_items)} stale queue items")
            
        except Exception as e:
            print(f"Error cleaning up stale items: {e}")


class InMemoryQueue:
    """
    In-memory queue implementation as fallback when Redis is unavailable
    """
    
    def __init__(self):
        """Initialize in-memory queue"""
        self.queue: List[Dict] = []
        self.processing: Dict[str, Dict] = {}
        self.failed: List[Dict] = []
        self._lock = asyncio.Lock()
    
    async def enqueue(
        self, 
        email_id: int, 
        priority: int = 5,
        metadata: Optional[Dict] = None
    ) -> str:
        """Add item to queue"""
        async with self._lock:
            queue_id = str(uuid.uuid4())
            item = {
                "queue_id": queue_id,
                "email_id": email_id,
                "priority": priority,
                "metadata": metadata or {},
                "added_at": datetime.utcnow().isoformat(),
                "retry_count": 0,
                "max_retries": 3
            }
            self.queue.append(item)
            # Sort by priority (descending)
            self.queue.sort(key=lambda x: x["priority"], reverse=True)
            return queue_id
    
    async def dequeue(self) -> Optional[Dict]:
        """Get next item from queue"""
        async with self._lock:
            if not self.queue:
                return None
            item = self.queue.pop(0)
            self.processing[item["queue_id"]] = item
            return item
    
    async def mark_completed(self, queue_id: str):
        """Mark item as completed"""
        async with self._lock:
            if queue_id in self.processing:
                del self.processing[queue_id]
    
    async def mark_failed(self, queue_id: str, error_message: str):
        """Mark item as failed"""
        async with self._lock:
            if queue_id in self.processing:
                item = self.processing[queue_id]
                item["retry_count"] += 1
                
                if item["retry_count"] < item["max_retries"]:
                    # Retry
                    item["priority"] -= 1
                    self.queue.append(item)
                    self.queue.sort(key=lambda x: x["priority"], reverse=True)
                else:
                    # Failed permanently
                    item["error_message"] = error_message
                    self.failed.append(item)
                
                del self.processing[queue_id]
    
    async def get_queue_stats(self) -> Dict:
        """Get queue statistics"""
        return {
            "queued": len(self.queue),
            "processing": len(self.processing),
            "failed": len(self.failed),
            "total": len(self.queue) + len(self.processing) + len(self.failed)
        }


# Global queue manager instance
_queue_manager = None


def get_queue_manager() -> EmailQueueManager:
    """Get or create queue manager singleton"""
    global _queue_manager
    if _queue_manager is None:
        _queue_manager = EmailQueueManager()
    return _queue_manager
