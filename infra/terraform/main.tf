resource "local_file" "mlops_config" {
  filename = "${path.module}/generated_${var.environment}.txt"
  content  = <<EOT
environment=${var.environment}
model_version=${var.model_version}
EOT
}

resource "null_resource" "provision" {
  triggers = {
    environment   = var.environment
    model_version = var.model_version
    config_file   = local_file.mlops_config.filename
  }

  provisioner "local-exec" {
    command = "echo '[IaC] Provisioned for ${var.environment}, model=${var.model_version}, config=${local_file.mlops_config.filename}'"
  }
}
