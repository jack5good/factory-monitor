variable "project" {
  type    = string
  default = "factory-monitor"
}

variable "my_ip" {
  type        = string
  description = "Your home IP with /32"
}

variable "app_count" {
  type    = number
  default = 1
}

variable "image_tag" {
  type    = string
  default = "latest"
}


variable "alert_email" {
  type        = string
  description = "Email address for alarm notifications"
}

variable "github_repo" {
  type    = string
  default = "jack5good/factory-monitor"
}

variable "github_owner_id" {
  type    = string
  default = "195901641"
}

variable "github_repo_id" {
  type    = string
  default = "1484466802"
}
