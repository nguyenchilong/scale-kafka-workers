terraform {
	required_version = ">= 1.0"
	
	required_providers {
		aws = {
			source  = "hashicorp/aws"
			version = "~> 5.0"
		}
		random = {
			source  = "hashicorp/random"
			version = "~> 3.5"
		}
	}
	
	backend "s3" {
		bucket = "your-terraform-state-bucket"
		key    = "ai-model-processing/terraform.tfstate"
		region = "us-east-1"
	}
}

provider "aws" {
	region = var.aws_region
}

data "aws_availability_zones" "available" {
	state = "available"
}

data "aws_caller_identity" "current" {}

# VPC Module
module "vpc" {
	source  = "terraform-aws-modules/vpc/aws"
	version = "~> 5.0"
	
	name = "${var.project_name}-vpc"
	cidr = var.vpc_cidr
	
	azs             = slice(data.aws_availability_zones.available.names, 0, 3)
	private_subnets = var.private_subnet_cidrs
	public_subnets  = var.public_subnet_cidrs
	
	enable_nat_gateway   = true
	enable_dns_hostnames = true
	enable_dns_support   = true
	
	tags = var.common_tags
}

# S3 Bucket
resource "random_id" "bucket_suffix" {
	byte_length = 4
}

resource "aws_s3_bucket" "ai_models" {
	bucket = "${var.project_name}-models-${random_id.bucket_suffix.hex}"
	tags   = var.common_tags
}

resource "aws_s3_bucket_versioning" "ai_models" {
	bucket = aws_s3_bucket.ai_models.id
	versioning_configuration {
		status = "Enabled"
	}
}

resource "aws_s3_bucket_server_side_encryption_configuration" "ai_models" {
	bucket = aws_s3_bucket.ai_models.id
	rule {
		apply_server_side_encryption_by_default {
			sse_algorithm = "AES256"
		}
	}
}

resource "aws_s3_bucket_lifecycle_configuration" "ai_models" {
	bucket = aws_s3_bucket.ai_models.id
	
	rule {
		id     = "transition-old-files"
		status = "Enabled"
		
		transition {
			days          = 30
			storage_class = "STANDARD_IA"
		}
		
		transition {
			days          = 90
			storage_class = "GLACIER"
		}
	}
}

# MSK Kafka Cluster
resource "aws_security_group" "msk" {
	name_prefix = "${var.project_name}-msk-"
	vpc_id      = module.vpc.vpc_id
	
	ingress {
		from_port   = 9092
		to_port     = 9092
		protocol    = "tcp"
		cidr_blocks = [var.vpc_cidr]
	}
	
	ingress {
		from_port   = 2181
		to_port     = 2181
		protocol    = "tcp"
		cidr_blocks = [var.vpc_cidr]
	}
	
	egress {
		from_port   = 0
		to_port     = 0
		protocol    = "-1"
		cidr_blocks = ["0.0.0.0/0"]
	}
	
	tags = merge(var.common_tags, {
		Name = "${var.project_name}-msk-sg"
	})
}

resource "aws_msk_cluster" "main" {
	cluster_name           = "${var.project_name}-kafka"
	kafka_version          = "2.8.0"
	number_of_broker_nodes = 3
	
	broker_node_group_info {
		instance_type   = "kafka.m5.large"
		client_subnets  = module.vpc.private_subnets
		security_groups = [aws_security_group.msk.id]
		
		storage_info {
			ebs_storage_info {
				volume_size = 100
			}
		}
	}
	
	encryption_info {
		encryption_in_transit {
			client_broker = "PLAINTEXT"
			in_cluster    = true
		}
	}
	
	configuration_info {
		arn      = aws_msk_configuration.main.arn
		revision = aws_msk_configuration.main.latest_revision
	}
	
	tags = var.common_tags
}

resource "aws_msk_configuration" "main" {
	name              = "${var.project_name}-kafka-config"
	kafka_versions    = ["2.8.0"]
	server_properties = <<PROPERTIES
auto.create.topics.enable=true
default.replication.factor=3
min.insync.replicas=2
num.partitions=10
PROPERTIES
}

# EC2 Key Pair
resource "aws_key_pair" "main" {
	key_name   = "${var.project_name}-keypair"
	public_key = var.ec2_public_key
	tags       = var.common_tags
}

# Worker Modules
module "gpu_workers" {
	source = "./modules/kafka-worker"
	
	worker_name             = "gpu"
	instance_type           = "g4dn.xlarge"
	min_capacity            = 1
	max_capacity            = 50
	desired_capacity        = 2
	cpu_cores               = 4
	memory_gb               = 16
	gpu_count               = 1
	kafka_topics            = ["model-training", "inference-gpu"]
	consumer_group          = "gpu-workers"
	kafka_bootstrap_servers = aws_msk_cluster.main.bootstrap_brokers
	vpc_id                  = module.vpc.vpc_id
	subnet_ids              = module.vpc.private_subnets
	key_pair_name           = aws_key_pair.main.key_name
	s3_bucket_name          = aws_s3_bucket.ai_models.bucket
	
	tags = var.common_tags
}

module "cpu_workers" {
	source = "./modules/kafka-worker"
	
	worker_name             = "cpu"
	instance_type           = "c5.2xlarge"
	min_capacity            = 2
	max_capacity            = 100
	desired_capacity        = 5
	cpu_cores               = 8
	memory_gb               = 16
	gpu_count               = 0
	kafka_topics            = ["data-preprocessing", "inference-cpu"]
	consumer_group          = "cpu-workers"
	kafka_bootstrap_servers = aws_msk_cluster.main.bootstrap_brokers
	vpc_id                  = module.vpc.vpc_id
	subnet_ids              = module.vpc.private_subnets
	key_pair_name           = aws_key_pair.main.key_name
	s3_bucket_name          = aws_s3_bucket.ai_models.bucket
	
	tags = var.common_tags
}

module "memory_workers" {
	source = "./modules/kafka-worker"
	
	worker_name             = "memory"
	instance_type           = "r5.4xlarge"
	min_capacity            = 1
	max_capacity            = 20
	desired_capacity        = 2
	cpu_cores               = 16
	memory_gb               = 128
	gpu_count               = 0
	kafka_topics            = ["large-model-loading", "memory-intensive"]
	consumer_group          = "memory-workers"
	kafka_bootstrap_servers = aws_msk_cluster.main.bootstrap_brokers
	vpc_id                  = module.vpc.vpc_id
	subnet_ids              = module.vpc.private_subnets
	key_pair_name           = aws_key_pair.main.key_name
	s3_bucket_name          = aws_s3_bucket.ai_models.bucket
	
	tags = var.common_tags
}

# SNS Topic
resource "aws_sns_topic" "notifications" {
	name = "${var.project_name}-notifications"
	tags = var.common_tags
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "workers" {
	name              = "/aws/ec2/${var.project_name}"
	retention_in_days = 7
	tags              = var.common_tags
}
