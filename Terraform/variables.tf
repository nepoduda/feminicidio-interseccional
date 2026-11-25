variable "aiven_api_token"{
    description ="Token de API da aiven(gerado no console)"
    type = string
    sensitive = true
}

variable "project_name"{
    description = "Nome do projeto aiven"
    type = string
}
variable "cloud_name"{
    description = "Nuvem e regiao do servico"
    type = string
}
variable "pg_plan"{
    description = "Nome do plano Gratuito PostgreSQL"
    type = string
}
variable "service_name"{
    description = "Nome do servico PostegreSQL"
    type = string
}