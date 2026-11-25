terraform{
    required_providers{
        aiven ={
            source = "aiven/aiven"
            version = ">=4.0.0,<5.0.0"
        }
    }

}
 #token
provider "aiven"{
    api_token = var.aiven_api_token
}

resource "aiven_pg" "postgres"{
    project = var.project_name
    cloud_name = var.cloud_name
    plan = "free-1-1gb"
    service_name = "projetocloud-db"
    termination_protection = true
}

output "pg_service_uri"{
    value = aiven_pg.postgres.service_uri
    sensitive = true
    
}