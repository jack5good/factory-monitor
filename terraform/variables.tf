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
