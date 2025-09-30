output "autoscaling_group_name" {
	value = aws_autoscaling_group.kafka_worker.name
}

output "autoscaling_group_arn" {
	value = aws_autoscaling_group.kafka_worker.arn
}

output "launch_template_id" {
	value = aws_launch_template.kafka_worker.id
}

output "security_group_id" {
	value = aws_security_group.kafka_worker.id
}

output "iam_role_arn" {
	value = aws_iam_role.kafka_worker.arn
}

output "worker_name" {
	value = var.worker_name
}
