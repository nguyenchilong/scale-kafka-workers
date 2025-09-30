data "aws_ami" "amazon_linux" {
	most_recent = true
	owners      = ["amazon"]
	
	filter {
		name   = "name"
		values = ["amzn2-ami-hvm-*-x86_64-gp2"]
	}
}

resource "aws_security_group" "kafka_worker" {
	name_prefix = "${var.worker_name}-worker-"
	vpc_id      = var.vpc_id
	
	ingress {
		from_port   = 9092
		to_port     = 9092
		protocol    = "tcp"
		cidr_blocks = ["10.0.0.0/8"]
	}
	
	ingress {
		from_port   = 22
		to_port     = 22
		protocol    = "tcp"
		cidr_blocks = ["10.0.0.0/8"]
	}
	
	ingress {
		from_port   = 8080
		to_port     = 8090
		protocol    = "tcp"
		cidr_blocks = ["10.0.0.0/8"]
	}
	
	egress {
		from_port   = 0
		to_port     = 0
		protocol    = "-1"
		cidr_blocks = ["0.0.0.0/0"]
	}
	
	tags = merge(var.tags, {
		Name = "${var.worker_name}-worker-sg"
	})
}

resource "aws_iam_role" "kafka_worker" {
	name_prefix = "${var.worker_name}-worker-"
	
	assume_role_policy = jsonencode({
		Version = "2012-10-17"
		Statement = [{
			Action = "sts:AssumeRole"
			Effect = "Allow"
			Principal = {
				Service = "ec2.amazonaws.com"
			}
		}]
	})
	
	tags = var.tags
}

resource "aws_iam_policy" "kafka_worker_policy" {
	name_prefix = "${var.worker_name}-worker-policy-"
	
	policy = jsonencode({
		Version = "2012-10-17"
		Statement = [
			{
				Effect = "Allow"
				Action = [
					"s3:GetObject",
					"s3:PutObject",
					"s3:DeleteObject",
					"s3:ListBucket"
				]
				Resource = [
					"arn:aws:s3:::${var.s3_bucket_name}",
					"arn:aws:s3:::${var.s3_bucket_name}/*"
				]
			},
			{
				Effect = "Allow"
				Action = [
					"sns:Publish",
					"cloudwatch:PutMetricData",
					"logs:CreateLogGroup",
					"logs:CreateLogStream",
					"logs:PutLogEvents",
					"autoscaling:DescribeAutoScalingGroups",
					"ec2:DescribeInstances"
				]
				Resource = "*"
			}
		]
	})
}

resource "aws_iam_role_policy_attachment" "kafka_worker_policy" {
	role       = aws_iam_role.kafka_worker.name
	policy_arn = aws_iam_policy.kafka_worker_policy.arn
}

resource "aws_iam_instance_profile" "kafka_worker" {
	name_prefix = "${var.worker_name}-worker-"
	role        = aws_iam_role.kafka_worker.name
}

locals {
	user_data = base64encode(templatefile("${path.module}/user_data.sh", {
		worker_name             = var.worker_name
		kafka_bootstrap_servers = var.kafka_bootstrap_servers
		kafka_topics            = join(",", var.kafka_topics)
		consumer_group          = var.consumer_group
		s3_bucket_name          = var.s3_bucket_name
		cpu_cores               = var.cpu_cores
		memory_gb               = var.memory_gb
		gpu_count               = var.gpu_count
		instance_type           = var.instance_type
	}))
}

resource "aws_launch_template" "kafka_worker" {
	name_prefix   = "${var.worker_name}-worker-"
	image_id      = data.aws_ami.amazon_linux.id
	instance_type = var.instance_type
	key_name      = var.key_pair_name
	
	vpc_security_group_ids = concat([aws_security_group.kafka_worker.id], var.additional_security_groups)
	
	iam_instance_profile {
		name = aws_iam_instance_profile.kafka_worker.name
	}
	
	user_data = local.user_data
	
	tag_specifications {
		resource_type = "instance"
		tags = merge(var.tags, {
			Name       = "${var.worker_name}-worker"
			WorkerType = var.worker_name
			CPUCores   = var.cpu_cores
			MemoryGB   = var.memory_gb
			GPUCount   = var.gpu_count
		})
	}
	
	tags = var.tags
}

resource "aws_autoscaling_group" "kafka_worker" {
	name                = "${var.worker_name}-worker-asg"
	vpc_zone_identifier = var.subnet_ids
	health_check_type   = "EC2"
	health_check_grace_period = 300
	
	min_size         = var.min_capacity
	max_size         = var.max_capacity
	desired_capacity = var.desired_capacity
	
	launch_template {
		id      = aws_launch_template.kafka_worker.id
		version = "$Latest"
	}
	
	enabled_metrics = [
		"GroupMinSize",
		"GroupMaxSize",
		"GroupDesiredCapacity",
		"GroupInServiceInstances",
		"GroupTotalInstances"
	]
	
	tag {
		key                 = "Name"
		value               = "${var.worker_name}-worker-asg"
		propagate_at_launch = false
	}
	
	dynamic "tag" {
		for_each = var.tags
		content {
			key                 = tag.key
			value               = tag.value
			propagate_at_launch = true
		}
	}
	
	lifecycle {
		create_before_destroy = true
	}
}

resource "aws_cloudwatch_metric_alarm" "cpu_high" {
	alarm_name          = "${var.worker_name}-cpu-high"
	comparison_operator = "GreaterThanThreshold"
	evaluation_periods  = "2"
	metric_name         = "CPUUtilization"
	namespace           = "AWS/EC2"
	period              = "120"
	statistic           = "Average"
	threshold           = "80"
	
	dimensions = {
		AutoScalingGroupName = aws_autoscaling_group.kafka_worker.name
	}
	
	alarm_actions = [aws_autoscaling_policy.scale_up.arn]
	tags = var.tags
}

resource "aws_cloudwatch_metric_alarm" "cpu_low" {
	alarm_name          = "${var.worker_name}-cpu-low"
	comparison_operator = "LessThanThreshold"
	evaluation_periods  = "2"
	metric_name         = "CPUUtilization"
	namespace           = "AWS/EC2"
	period              = "120"
	statistic           = "Average"
	threshold           = "20"
	
	dimensions = {
		AutoScalingGroupName = aws_autoscaling_group.kafka_worker.name
	}
	
	alarm_actions = [aws_autoscaling_policy.scale_down.arn]
	tags = var.tags
}

resource "aws_autoscaling_policy" "scale_up" {
	name                   = "${var.worker_name}-scale-up"
	scaling_adjustment     = 1
	adjustment_type        = "ChangeInCapacity"
	cooldown               = 300
	autoscaling_group_name = aws_autoscaling_group.kafka_worker.name
	policy_type            = "SimpleScaling"
}

resource "aws_autoscaling_policy" "scale_down" {
	name                   = "${var.worker_name}-scale-down"
	scaling_adjustment     = -1
	adjustment_type        = "ChangeInCapacity"
	cooldown               = 300
	autoscaling_group_name = aws_autoscaling_group.kafka_worker.name
	policy_type            = "SimpleScaling"
}
