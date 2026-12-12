output "site_url" {
  value = "http://${aws_eip.web_instance.public_ip}"
}

output "instance_id" {
  value = aws_instance.web_instance.id
}