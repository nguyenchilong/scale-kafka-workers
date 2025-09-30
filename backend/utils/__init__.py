"""Utility functions for AI Model Processing System"""

from .aws_helper import (
	get_s3_client,
	get_kafka_bootstrap_servers,
	get_instance_metadata,
	send_sns_notification
)

from .kafka_helper import (
	create_kafka_producer,
	create_kafka_consumer,
	get_kafka_admin_client,
	check_kafka_connection
)

__all__ = [
	'get_s3_client',
	'get_kafka_bootstrap_servers',
	'get_instance_metadata',
	'send_sns_notification',
	'create_kafka_producer',
	'create_kafka_consumer',
	'get_kafka_admin_client',
	'check_kafka_connection'
]
