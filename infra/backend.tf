terraform {
  backend "s3" {
    bucket = "terraform-state-franky"
    key    = "logidata/terraform.tfstate"
    region = "us-east-1"
  }
}
