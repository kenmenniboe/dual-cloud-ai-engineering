# Commands: Terraform Day 3

All commands run from `terraform/aws/terraform-sg-eip-variables/` with the `terraform-lab` CLI profile in `us-east-1`.

## 1. Setup

```bash
mkdir -p terraform/aws/terraform-sg-eip-variables && cd terraform/aws/terraform-sg-eip-variables && code .
terraform init
cat .terraform.lock.hcl          # confirm the installed provider version
terraform version                # Terraform + provider versions
```

## 2. Look up values

```bash
# Your public IP (append /32 for the SSH rule)
curl -s https://checkip.amazonaws.com

# Latest Amazon Linux 2023 AMI, using EC2 permissions only
aws ec2 describe-images \
  --owners amazon \
  --filters "Name=name,Values=al2023-ami-2023.*-kernel-6.1-x86_64" "Name=state,Values=available" \
  --query 'sort_by(Images,&CreationDate)[-1].ImageId' \
  --output text --region us-east-1 --profile terraform-lab

# Alternative: needs ssm:GetParameter, which the lab user does NOT have (AccessDenied)
aws ssm get-parameter \
  --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-6.1-x86_64 \
  --query Parameter.Value --output text \
  --region us-east-1 --profile terraform-lab
```

## 3. Core workflow (repeated after each new block)

```bash
terraform plan                   # read the summary line before applying
terraform apply                  # approve with lowercase: yes
```

## 4. Inspect state and outputs

```bash
terraform state list                              # every resource Terraform tracks
terraform state show aws_eip.web_instance         # all attributes of one resource
terraform state show aws_instance.web_instance
terraform output                                  # all outputs
terraform output site_url                         # one output
```

## 5. Variables and precedence tests (plan only, no apply)

```bash
# terraform.tfvars contains: instance_type = "t3.small"
terraform plan                                    # tfvars beats default

terraform plan -var="instance_type=t3.nano"       # -var beats everything

export TF_VAR_instance_type=t3.medium
terraform plan                                    # tfvars still wins over TF_VAR_

# Reset
unset TF_VAR_instance_type
# set terraform.tfvars back to: instance_type = "t3.micro"
terraform plan                                    # expect: No changes
```

## 6. Removing a single resource

```bash
# Preferred: delete or comment out the block, then
terraform plan
terraform apply

# Exception: target one resource (it plus anything depending on it)
terraform destroy -target=aws_instance.web_instance
```

## 7. Teardown and verification

```bash
terraform destroy                # expect: 6 to destroy
terraform state list             # expect: no output
aws ec2 describe-addresses --region us-east-1 --profile terraform-lab --query 'Addresses'   # expect: []
aws ec2 describe-instances --region us-east-1 --profile terraform-lab \
  --filters "Name=tag:Name,Values=farm-web-server" "Name=instance-state-name,Values=pending,running,stopped" \
  --query 'Reservations[].Instances[].InstanceId'                                               # expect: []
aws ec2 describe-security-groups --region us-east-1 --profile terraform-lab \
  --filters "Name=group-name,Values=menniboe-web-sg" --query 'SecurityGroups[].GroupId'         # expect: []
```

## 8. Team identity pattern (no profile in shared code)

```bash
export AWS_PROFILE=your-profile-name      # each engineer sets their own
aws sso login --profile your-profile-name # IAM Identity Center sign-in
```
