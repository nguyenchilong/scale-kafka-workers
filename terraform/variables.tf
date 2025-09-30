variable "aws_region" {
	description = "AWS region"
	type        = string
	default     = "us-east-1"
}

variable "project_name" {
	description = "Project name"
	type        = string
	default     = "ai-model-processing"
}

variable "vpc_cidr" {
	description = "VPC CIDR block"
	type        = string
	default     = "10.0.0.0/16"
}

variable "private_subnet_cidrs" {
	description = "Private subnet CIDRs"
	type = list(string)
	default = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
}

variable "public_subnet_cidrs" {
	description = "Public subnet CIDRs"
	type = list(string)
	default = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
}

variable "ec2_public_key" {
	description = "EC2 public key for SSH"
	type        = string
}

variable "common_tags" {
	description = "Common tags"
	type = map(string)
	default = {
		Project     = "AI Model Processing"
		Environment = "dev"
		ManagedBy   = "Terraform"
	}
}
