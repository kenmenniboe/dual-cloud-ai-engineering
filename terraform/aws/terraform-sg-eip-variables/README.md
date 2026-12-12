# Terraform Day 3: Security Group, EC2, Elastic IP, Outputs and Variables

Terraform Associate (004) track, Block 3. One AWS configuration built up in five stages: a firewall, a web server, a static public IP, outputs that print the URL, and variables that remove hard-coded values.

![Lab overview](images/diagrams/lab-overview.svg)

## What I learned

- **Security groups as code.** The current pattern is one `aws_security_group` plus a separate `aws_vpc_security_group_ingress_rule` or `aws_vpc_security_group_egress_rule` resource for each rule. Terraform deletes the AWS default allow-all outbound rule, so outbound access has to be written on purpose.
- **Registry docs as the source of truth.** Match the docs version to `.terraform.lock.hcl`, choose the page under **Resources** (not List Resources or Data Sources), start from Example Usage, and replace example names with your own.
- **Elastic IP.** A separate resource (`aws_eip`, `domain = "vpc"`) whose public address survives server rebuilds. Attaching it replaces the instance's auto-assigned public IP.
- **Attributes and references.** `type.local_name.attribute` without quotes reads values AWS generated (`id`, `public_ip`). References pass values between resources and set the build order.
- **Outputs.** `output` blocks print values after every apply and change no infrastructure.
- **Variables and precedence.** `-var` > `*.auto.tfvars` > `terraform.tfvars` > `TF_VAR_` environment variable > `default`.

## Key results

| Result | Value |
|---|---|
| Resources managed | 6 (1 security group, 2 ingress rules, 1 egress rule, 1 EC2 instance, 1 Elastic IP) |
| Web page | Loaded over HTTP, first on the auto-assigned IP, then on the Elastic IP |
| Elastic IP effect | Public IP changed from the auto-assigned address to the Elastic IP; private IP unchanged |
| Variable precedence proven | default `t3.micro` < `TF_VAR_` `t3.medium` < `terraform.tfvars` `t3.small` < `-var` `t3.nano` |
| Destroy order observed | Rules + EIP in parallel → instance (40s) → security group |
| Final state | `terraform state list` empty, no Elastic IPs left |

## Issues solved

| Issue | Fix |
|---|---|
| `Invalid resource type "aws"` | The first label must be the full resource type (`aws_security_group`) |
| Landed on a List Resource docs page | Choose the entry under **Resources** in the left navigation |
| Reference sent as literal text | Remove the quotes around `aws_security_group.web.id` |
| `ssm:GetParameter` AccessDenied when looking up the AMI | Used `aws ec2 describe-images`, which the lab user is already allowed to call |
| Plan showed `2 to add, 1 to destroy` after a label rename | Renamed the label back. Changing a local name after apply means destroy and recreate. |
| `Invalid output name` | Output labels can't contain `:` `/` `.` (use `site_url`) |
| `Apply cancelled` | Only lowercase `yes` approves |

## Files

| File | Purpose |
|---|---|
| `provider.tf` | AWS provider `~> 6.0`, region, CLI profile |
| `main.tf` | Security group, 3 rules, EC2 instance, Elastic IP |
| `variables.tf` | `instance_type` variable |
| `terraform.tfvars` | Variable values |
| `outputs.tf` | `site_url`, `instance_id` |
| [notes.md](notes.md) | Full reference guide and lab walkthrough |
| [commands.md](commands.md) | Every command from the session |
