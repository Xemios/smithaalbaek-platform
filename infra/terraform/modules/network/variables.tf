variable "name_prefix" {
  type = string
}

variable "location" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "vnet_address_space" {
  type = string
}

variable "app_subnet_cidr" {
  type = string
}

variable "postgres_subnet_cidr" {
  type = string
}

variable "admin_subnet_cidr" {
  type = string
}

variable "allowed_ssh_cidrs" {
  type = list(string)
}

variable "tags" {
  type = map(string)
}
