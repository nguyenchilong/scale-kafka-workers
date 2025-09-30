variable "worker_name" {
	description = "Worker name"
	type        = string
}

variable "instance_type" {
	description = "Instance type"
	type        = string
}

variable "min_capacity" {
	description = "Min capacity"
	type        = number
}

variable "max_capacity" {
	description = "Max capacity"
	type        = number
}

variable "desired_capacity" {
	description = "Desired capacity"
	type        = number
}

variable "cpu_cores" {
	description = "CPU cores"
	type        = number
}

variable "memory_gb" {
	description = "Memory GB"
	type        = number
}

variable "gpu_count" {
	description = "GPU count"
	type        = number
}

variable "kafka_topics" {
	description = "Kafka topics"
	type        = list(string)
}

variable "consumer_group" {
	description = "Consumer group"
	type        = string
}

variable "kafka_bootstrap_servers" {
	description = "Kafka bootstrap servers"
	type        = string
}

variable "vpc_id" {
	description = "VPC ID"
	type        = string
}

variable "subnet_ids" {
	description = "Subnet IDs"
	type        = list(string)
}

variable "key_pair_name" {
	description = "Key pair name"
	type        = string
}

variable "s3_bucket_name" {
	description = "S3 bucket name"
	type        = string
}

variable "additional_security_groups" {
	description = "Additional SGs"
	type        = list(string)
	default     = []
}

variable "tags" {
	description = "Tags"
	type        = map(string)
	default     = {}
}
