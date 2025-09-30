output "vpc_id" {
	description = "VPC ID"
	value       = module.vpc.vpc_id
}

output "private_subnet_ids" {
	description = "Private subnet IDs"
	value       = module.vpc.private_subnets
}

output "public_subnet_ids" {
	description = "Public subnet IDs"
	value       = module.vpc.public_subnets
}

output "kafka_bootstrap_servers" {
	description = "Kafka bootstrap servers"
	value       = aws_msk_cluster.main.bootstrap_brokers
}

output "kafka_zookeeper_connect" {
	description = "Kafka Zookeeper connect string"
	value       = aws_msk_cluster.main.zookeeper_connect_string
}

output "s3_bucket_name" {
	description = "S3 bucket name"
	value       = aws_s3_bucket.ai_models.bucket
}

output "s3_bucket_arn" {
	description = "S3 bucket ARN"
	value       = aws_s3_bucket.ai_models.arn
}

output "gpu_workers_asg_name" {
	description = "GPU workers ASG name"
	value       = module.gpu_workers.autoscaling_group_name
}

output "cpu_workers_asg_name" {
	description = "CPU workers ASG name"
	value       = module.cpu_workers.autoscaling_group_name
}

output "memory_workers_asg_name" {
	description = "Memory workers ASG name"
	value       = module.memory_workers.autoscaling_group_name
}

output "sns_topic_arn" {
	description = "SNS topic ARN"
	value       = aws_sns_topic.notifications.arn
}
