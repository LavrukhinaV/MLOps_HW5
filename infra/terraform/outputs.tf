output "config_path" {
  description = "Path to generated config file"
  value       = local_file.mlops_config.filename
}

output "environment" {
  value = var.environment
}

output "model_version" {
  value = var.model_version
}
