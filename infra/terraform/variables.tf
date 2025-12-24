variable "environment" {
  description = "Environment name (dev/stage/prod)"
  type        = string
  default     = "dev"
}

variable "model_version" {
  description = "Model version that should be deployed"
  type        = string
  default     = "v1.0.0"
}
