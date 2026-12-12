resource "aws_security_group" "web" {
  name        = "menniboe-web-sg"
  description = "Allow SSH access and HTTP inbound and outbound traffic"

  tags = {
    Name = "farm-web-sg"
  }
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 80
  ip_protocol       = "tcp"
  to_port           = 80
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "my-ip-address/32"
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"

  tags = {
    Name = "ssh-from-my-ip"
  }
}

resource "aws_vpc_security_group_egress_rule" "allow_all_ipv4_traffic_out" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"

  tags = {
    Name = "all-outbound"
  }
}

resource "aws_instance" "web_instance" {
  ami           = "ami-0f293769d5acd59b0"
  instance_type = var.instance_type

  vpc_security_group_ids = [aws_security_group.web.id]

  user_data = <<-EOF
    #!/bin/bash
    dnf install -y httpd
    echo "<h1>Menniboe Farm orders - built with Terraform</h1>" > /var/www/html/index.html
    systemctl enable --now httpd
  EOF


  tags = {
    Name = "farm-web-server"
  }
}

resource "aws_eip" "web_instance" {
  domain   = "vpc"
  instance = aws_instance.web_instance.id


  tags = {
    Name = "farm-web-eip"
  }
}
