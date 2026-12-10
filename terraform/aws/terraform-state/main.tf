terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region  = "us-east-1"
  profile = "terraform-lab"
}

resource "aws_instance" "lab_ec2" {
  ami           = "ami-096ef200a877f36af"
  instance_type = "t3.micro"

  tags = {
    Name = "tf-state-lab"
  }
}