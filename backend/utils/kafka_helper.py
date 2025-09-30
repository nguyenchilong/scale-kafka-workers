import logging
from typing import List, Optional
from kafka import KafkaProducer, KafkaConsumer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import KafkaError
import json

logger = logging.getLogger(__name__)


def create_kafka_producer(bootstrap_servers: List[str]) -> Optional[KafkaProducer]:
	"""Create Kafka producer"""
	
	try:
		producer = KafkaProducer(
			bootstrap_servers=bootstrap_servers,
			value_serializer=lambda v: json.dumps(v).encode('utf-8'),
			key_serializer=lambda k: k.encode('utf-8') if k else None,
			acks='all',
			retries=3,
			max_in_flight_requests_per_connection=1
		)
		
		logger.info("Kafka producer created successfully")
		return producer
	
	except Exception as e:
		logger.error(f"Error creating Kafka producer: {e}")
		return None


def create_kafka_consumer(
		bootstrap_servers: List[str],
		topics: List[str],
		group_id: str,
		**kwargs
) -> Optional[KafkaConsumer]:
	"""Create Kafka consumer"""
	
	try:
		consumer = KafkaConsumer(
			*topics,
			bootstrap_servers=bootstrap_servers,
			group_id=group_id,
			value_deserializer=lambda m: json.loads(m.decode('utf-8')),
			auto_offset_reset='latest',
			enable_auto_commit=True,
			**kwargs
		)
		
		logger.info(f"Kafka consumer created for topics: {topics}")
		return consumer
	
	except Exception as e:
		logger.error(f"Error creating Kafka consumer: {e}")
		return None


def get_kafka_admin_client(bootstrap_servers: List[str]) -> Optional[KafkaAdminClient]:
	"""Get Kafka admin client"""
	
	try:
		admin_client = KafkaAdminClient(
			bootstrap_servers=bootstrap_servers,
			client_id='admin-client'
		)
		
		logger.info("Kafka admin client created")
		return admin_client
	
	except Exception as e:
		logger.error(f"Error creating Kafka admin client: {e}")
		return None


def create_topic(
		admin_client: KafkaAdminClient,
		topic_name: str,
		num_partitions: int = 10,
		replication_factor: int = 3
) -> bool:
	"""Create Kafka topic"""
	
	try:
		topic = NewTopic(
			name=topic_name,
			num_partitions=num_partitions,
			replication_factor=replication_factor
		)
		
		admin_client.create_topics([topic])
		logger.info(f"Created topic: {topic_name}")
		return True
	
	except Exception as e:
		logger.error(f"Error creating topic {topic_name}: {e}")
		return False


def check_kafka_connection(bootstrap_servers: List[str]) -> bool:
	"""Check if Kafka is accessible"""
	
	try:
		consumer = KafkaConsumer(
			bootstrap_servers=bootstrap_servers,
			consumer_timeout_ms=5000
		)
		consumer.close()
		
		logger.info("Kafka connection successful")
		return True
	
	except Exception as e:
		logger.error(f"Kafka connection failed: {e}")
		return False


def get_consumer_lag(admin_client: KafkaAdminClient, group_id: str) -> dict:
	"""Get consumer group lag"""
	
	try:
		# Get consumer group information
		groups = admin_client.describe_consumer_groups([group_id])
		
		if group_id in groups:
			group = groups[group_id]
			logger.info(f"Consumer group {group_id} has {len(group.members)} members")
			return {
				'group_id': group_id,
				'members': len(group.members),
				'state': group.state
			}
		
		return {}
	
	except Exception as e:
		logger.error(f"Error getting consumer lag: {e}")
		return {}
