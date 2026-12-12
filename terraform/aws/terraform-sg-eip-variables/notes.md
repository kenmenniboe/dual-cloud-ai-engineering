# Terraform Day 3 Notes: Security Group, EC2, Elastic IP, Outputs and Variables

Terraform Associate (004), Block 3 (lectures 38–54). AWS provider `~> 6.0`, region `us-east-1`, default VPC.

## Table of contents

- [Lab overview](#lab-overview)
- [Concepts](#concepts)
  - [Module 1 Security groups](#module-1-security-groups)
  - [Module 2 Reading the Registry docs](#module-2-reading-the-registry-docs)
  - [Module 3 Elastic IP](#module-3-elastic-ip)
  - [Module 4 Attributes](#module-4-attributes)
  - [Module 5 Cross-resource references](#module-5-cross-resource-references)
  - [Module 6 Outputs](#module-6-outputs)
  - [Modules 7 to 10 Variables tfvars env vars and precedence](#modules-7-to-10-variables-tfvars-env-vars-and-precedence)
- [Registry lookup reference card](#registry-lookup-reference-card)
- [Lab steps](#lab-steps)
  - [Step 1 Create the lab folder](#step-1-create-the-lab-folder)
  - [Step 2 Write providertf](#step-2-write-providertf)
  - [Step 3 terraform init](#step-3-terraform-init)
  - [Step 4 Security group with no rules](#step-4-security-group-with-no-rules)
  - [Step 5 Apply and inspect the empty group](#step-5-apply-and-inspect-the-empty-group)
  - [Step 6 HTTP inbound rule](#step-6-http-inbound-rule)
  - [Step 7 SSH inbound rule](#step-7-ssh-inbound-rule)
  - [Step 8 Outbound rule](#step-8-outbound-rule)
  - [Step 9 Find the AMI ID](#step-9-find-the-ami-id)
  - [Step 10 EC2 instance](#step-10-ec2-instance)
  - [Step 11 Test the web page](#step-11-test-the-web-page)
  - [Step 12 Elastic IP](#step-12-elastic-ip)
  - [Step 13 Read attributes from state](#step-13-read-attributes-from-state)
  - [Step 14 Outputs](#step-14-outputs)
  - [Step 15 First variable](#step-15-first-variable)
  - [Step 16 Precedence tests](#step-16-precedence-tests)
  - [Step 17 Teardown and verification](#step-17-teardown-and-verification)
- [Final code](#final-code)
- [Console equivalents](#console-equivalents)
- [Removing one resource](#removing-one-resource)
- [Team identity in shared code](#team-identity-in-shared-code)
- [Troubleshooting log](#troubleshooting-log)
- [Cheat sheet](#cheat-sheet)
- [Acronyms](#acronyms)

---

## Lab overview

![Lab overview](images/diagrams/lab-overview.svg)

**What we built:** a web server behind its own firewall, with a permanent public IP, written as one Terraform configuration that grew one piece at a time.

**What we proved:**
- Terraform works out build and destroy order from references, whatever order the blocks appear in the file.
- An Elastic IP replaces the auto-assigned public IP and survives server changes.
- Outputs print values without changing infrastructure.
- Variable precedence is predictable: `-var` > `*.auto.tfvars` > `terraform.tfvars` > `TF_VAR_` > `default`.

---

## Concepts

### Module 1 Security groups

A **security group** is a virtual firewall on an instance's network interface. It works like a guard with a guest list:

| Rule question | Argument | Example |
|---|---|---|
| Which group? | `security_group_id` | `aws_security_group.web.id` |
| Who? | `cidr_ipv4` | `0.0.0.0/0` (anyone), `x.x.x.x/32` (one address) |
| Which port(s)? | `from_port` / `to_port` | `80` / `80` (a range of one port) |
| How? | `ip_protocol` | `"tcp"`, or `"-1"` for all protocols and ports (no ports set) |

- **Ingress** = inbound, started by someone outside. **Egress** = outbound, started by the server.
- **Allow rules only.** Anything not allowed is denied.
- **Stateful:** replies to allowed traffic return automatically.
- **Terraform deletes AWS's default allow-all outbound rule** when it creates a group. Without an egress rule, the server can't download packages.
- **Use standalone rule resources** (`aws_vpc_security_group_ingress_rule` / `_egress_rule`), one rule per resource, each with its own `sgr-` ID and its own entry in state. **Don't mix** them with inline `ingress {}` / `egress {}` blocks on the same group.
- Changing a group's `name` or `description` replaces the group. Changing rules doesn't.

> [!TIP]
> The port makes a rule "SSH" or "HTTP". The protocol underneath is TCP for both.

### Module 2 Reading the Registry docs

Course code ages faster than the AWS provider, which releases often. When `plan` warns or errors, the Terraform Registry page **for your provider version** is the fix.

- **Arguments** = what you set (Required / Optional). **Attributes** = what AWS returns (`id`, `arn`, `public_ip`). Every argument is also readable as an attribute.
- **Deprecation warning** = it still works now but will be removed in the next major version. Fix it while it's cheap (for example `vpc = true` → `domain = "vpc"`).
- Major version jumps come with an **Upgrade Guide** listing removed and renamed arguments.
- Language features (like `output`) are documented on **developer.hashicorp.com → Terraform → Configuration Language**, not on the AWS provider page.

### Module 3 Elastic IP

An **Elastic IP (EIP)** is a static public IPv4 address allocated to your account until you release it.

- The auto-assigned public IP is borrowed and changes on stop/start. The EIP doesn't.
- `aws_eip` is a **separate resource**, so the address survives server rebuilds.
- Attach it with the `instance` argument, or with a separate `aws_eip_association` (better for swapping instances). Don't use both.
- Attaching it **replaces** the instance's auto-assigned public IP. The private IP doesn't change. AWS attaches it to the instance's ENI.
- `terraform destroy` **releases** the address, and you won't get it back. Block 6's `prevent_destroy` protects it.
- Cost: about **$0.005/hour for every public IPv4 address**, attached or not. The default quota is 5 EIPs per Region.

### Module 4 Attributes

Arguments go **in**, attributes come **out**. Terraform saves every attribute in state after apply.

- Read one with `type.local_name.attribute`, e.g. `aws_eip.web_instance.public_ip`.
- `(known after apply)` in a plan = AWS generates the value.
- See them all: `terraform state show <address>`. Test expressions: `terraform console`.
- Nested values: maps `tags["Name"]`, lists `root_block_device[0].volume_size`.
- Use `"${ }"` only to put a value **inside text**, e.g. `"http://${aws_eip.web_instance.public_ip}"`.

### Module 5 Cross-resource references

![Build and destroy order](images/diagrams/build-destroy-order.svg)

A reference does two jobs: it **passes the value** and it **declares a dependency**.

- Terraform builds a dependency graph from references. The order of blocks in the file doesn't matter.
- Unrelated resources are built **in parallel** (10 at a time by default, `-parallelism=N`).
- **Implicit dependency** = a reference. **Explicit dependency** = `depends_on`, used only when no reference exists.
- The address must match the target's first line exactly. Otherwise you get `Reference to undeclared resource`.
- References can't loop (`Cycle` error).

> [!IMPORTANT]
> **Quotes rule:** quotes = fixed text you choose (`"vpc"`, `"t3.micro"`). No quotes = a lookup of something Terraform built (`aws_instance.web_instance.id`).

> [!WARNING]
> Terraform matches code to state **by address**. Renaming a local name after apply plans a **destroy and recreate**. Rename before the first apply, or use a `moved` block (Block 7).

### Module 6 Outputs

An output is a sticky note Terraform leaves after apply.

```hcl
output "site_url" {              # the note's NAME (letters, numbers, _ and - only)
  description = "Public URL of the web server"
  value       = "http://${aws_eip.web_instance.public_ip}"   # what's written on the note
}
```

- Only `value` is required.
- Outputs change **no infrastructure**. The plan shows a **Changes to Outputs** section instead of `Plan: X to add`.
- Read them anytime with `terraform output` / `terraform output site_url`.
- Root module outputs print to the CLI. Other configurations can read them through `terraform_remote_state` (Block 10).

### Modules 7 to 10 Variables tfvars env vars and precedence

A **variable** is a blank on a form, and `default` is the answer in pencil. The same code can serve test and production without editing `main.tf`.

```hcl
variable "instance_type" {
  default = "t3.micro"
}
# used as: instance_type = var.instance_type   (no quotes)
```

| Rank | Source | Analogy | Proven in lab |
|---|---|---|---|
| 1 (strongest) | `-var` / `-var-file` | Said out loud | `t3.nano` won |
| 2 | `*.auto.tfvars` | | not tested |
| 3 | `terraform.tfvars` | Note clipped to the card | `t3.small` beat `TF_VAR_` |
| 4 | `TF_VAR_name` env variable | Note in your pocket | `t3.medium` lost to tfvars |
| 5 (weakest) | `default` | Pencil | wins only when nothing else answers |

- `terraform.tfvars` and `*.auto.tfvars` load automatically. Other `.tfvars` files need `-var-file=`.
- `TF_VAR_` is commonly used in pipelines for values you don't want in files.

---

## Registry lookup reference card

| Step | Do this | What it gives you |
|---|---|---|
| 1. Say it in plain words | "A static public IP attached to my server" | What to search for |
| 2. Open the docs | registry.terraform.io → Providers → **hashicorp/aws** → **Documentation** | The AWS provider manual |
| 3. Match the version | Version dropdown = version in `.terraform.lock.hcl` | Docs that match your plugin |
| 4. Search, then pick **Resources** | Left search box. Ignore Data Sources, List Resources and Ephemeral. | The page whose example starts with `resource "..."` |
| 5. Copy the Example Usage | Take the example closest to your goal | Working code for that version |
| 6. Check the Argument Reference | Required vs Optional, watch for Deprecated | What you can set |
| 7. Swap example names | `allow_tls`, `main`, `example` are placeholders. Delete lines pointing at things you don't have (`aws_vpc.main.id`). | Code that fits your file |
| 8. Write references | Target's first line `resource "TYPE" "NAME"` → `TYPE.NAME.attribute`, no quotes | A working link |
| 9. Check the Attribute Reference | What you can read later (`id`, `public_ip`, `allocation_id`) | Values for outputs and references |
| 10. Plan, then read the summary | `X to add, Y to change, Z to destroy` before `yes`. Errors name the file, line and argument. | A safe apply |

**Three kinds of "name" in a resource:**

| Where | Example | Who sees it |
|---|---|---|
| Second label | `resource "aws_security_group" "web"` | Terraform only (used in references) |
| `name =` argument | `"menniboe-web-sg"` | AWS (the real resource name) |
| `tags = { Name = ... }` | `"farm-web-sg"` | The console's Name column |

---

## Lab steps

### Step 1 Create the lab folder

**Why this step:** each folder is its own Terraform project with its own state file, so this lab can't affect earlier labs.

```bash
mkdir -p terraform/aws/terraform-sg-eip-variables && cd terraform/aws/terraform-sg-eip-variables && code .
```

### Step 2 Write providertf

**Why this step:** Terraform needs the AWS provider plugin at a pinned version, plus the Region and identity to connect with.

```hcl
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
```

> [!NOTE]
> `profile` is fine for a solo lab. In shared team code, leave it out. See [Team identity in shared code](#team-identity-in-shared-code).

### Step 3 terraform init

**Why this step:** downloads the provider into `.terraform/` and records the exact version in `.terraform.lock.hcl`.

```bash
terraform init
```

### Step 4 Security group with no rules

**Why this step:** the firewall is created first as an empty container. Each rule becomes its own resource afterwards.

```hcl
resource "aws_security_group" "web" {
  name        = "menniboe-web-sg"
  description = "Allow SSH access and HTTP inbound and outbound traffic"

  tags = {
    Name = "farm-web-sg"
  }
}
```

No `vpc_id` means AWS uses the default VPC.

> [!WARNING]
> **Error hit:** `resource "aws" "web"` → `Invalid resource type`. The first label must be the full resource type, `aws_security_group`. It's on the Registry under **VPC → Resources → aws_security_group**, not the List Resource page for `aws_default_security_group`.

**Plan reading:** arguments show real values (`name`, `description`, `tags`). Generated values (`arn`, `id`, `vpc_id`, `owner_id`) show `(known after apply)`.

### Step 5 Apply and inspect the empty group

**Why this step:** the group must exist before rules can attach to it. Inspecting it shows Terraform removing the default egress rule.

```bash
terraform apply     # type: yes (lowercase only)
```

Result in the console: **Inbound rules count 0, Outbound rules count 0**.

![Empty security group in console](images/screenshots/01-empty-security-group.png)

### Step 6 HTTP inbound rule

**Why this step:** opens port 80 to anyone so the web page can be reached. The reference attaches the rule to the group and makes Terraform create the group first.

```hcl
resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.web.id   # reference, no quotes
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
}
```

> [!WARNING]
> **Errors hit:**
> - `security_group_id = "menniboe-web-sg"`: a **name**, not an ID. AWS rejects it at apply.
> - `security_group_id = "aws_security_group.web.id"`: quoted, so it's sent as literal text. Remove the quotes.
> - Port 443 is HTTPS, but this server serves HTTP on 80.

**Proof:** the plan showed `security_group_id = "sg-..."`, the real ID resolved from state.

### Step 7 SSH inbound rule

**Why this step:** allows SSH (port 22) from **one IP only**, because bots scan for open port 22 constantly.

```bash
curl -s https://checkip.amazonaws.com   # append /32
```

```hcl
resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "x.x.x.x/32"      # your public IP
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"

  tags = {
    Name = "ssh-from-my-ip"
  }
}
```

> [!WARNING]
> **Mistakes corrected:** `name =` isn't an argument on rule resources (use `tags`). `ip_protocol = "ssh"` is wrong because the protocol is `tcp`. The IP belongs in `cidr_ipv4`, not `ip_protocol`, and it must be quoted.

### Step 8 Outbound rule

**Why this step:** restores outbound access that Terraform removed, so `user_data` can download Apache.

```hcl
resource "aws_vpc_security_group_egress_rule" "allow_all_ipv4_traffic_out" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"              # all protocols, so no ports

  tags = {
    Name = "all-outbound"
  }
}
```

### Step 9 Find the AMI ID

**Why this step:** every instance needs an AMI ID, which differs by Region and changes as AWS publishes patched images. (Data sources automate this in Block 5.)

```bash
aws ec2 describe-images \
  --owners amazon \
  --filters "Name=name,Values=al2023-ami-2023.*-kernel-6.1-x86_64" "Name=state,Values=available" \
  --query 'sort_by(Images,&CreationDate)[-1].ImageId' \
  --output text --region us-east-1 --profile terraform-lab
```

> [!WARNING]
> **Error hit:** the SSM public-parameter lookup failed with `AccessDeniedException ... not authorized to perform: ssm:GetParameter`. The `terraform-lab` user follows least privilege and has no SSM permissions. Instead of widening permissions, use `ec2:DescribeImages`, which the user already has.
> Console alternative: EC2 → Launch instance → the Amazon Linux 2023 tile shows the AMI ID.

### Step 10 EC2 instance

**Why this step:** the server the firewall protects. `vpc_security_group_ids` attaches the group and creates the dependency.

```hcl
resource "aws_instance" "web_instance" {
  ami           = "ami-0f293769d5acd59b0"   # AL2023, us-east-1, Dec 2026
  instance_type = var.instance_type          # was "t3.micro" before Step 15

  vpc_security_group_ids = [aws_security_group.web.id]   # a LIST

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
```

> [!WARNING]
> **Errors hit:** missing `[ ]` → `Incorrect attribute value type ... set of string required`. `<<- EOF` with a space breaks the heredoc. It must be `<<-EOF`.

### Step 11 Test the web page

**Why this step:** end-to-end proof that the HTTP rule, egress rule and reference all work together.

Open `http://<public IP>`. Type `http://` yourself, because port 443 isn't open.

![Web page on auto-assigned IP](images/screenshots/02-web-page-auto-ip.png)

The console showed **Auto-assigned IP address: [Public IP]** and **Elastic IP addresses: –**.

![Instance details before Elastic IP](images/screenshots/03-instance-details-auto-ip.png)

### Step 12 Elastic IP

**Why this step:** gives the server a permanent address that doesn't change when it's stopped or replaced.

```hcl
resource "aws_eip" "web_instance" {
  domain   = "vpc"
  instance = aws_instance.web_instance.id

  tags = {
    Name = "farm-web-eip"
  }
}
```

> [!CAUTION]
> **Near miss:** renaming the instance label from `web_instance` to `web` produced `Plan: 2 to add, 0 to change, 1 to destroy`. Terraform would have **destroyed the running server** and built a new one. Fix: rename it back. Also `instance = "aws_instance.web.id"` (quoted) appeared as literal text in the plan. The correct plan was `1 to add, 0 to change, 0 to destroy`, with `instance = "i-..."`.

### Step 13 Read attributes from state

**Why this step:** reads the new IP from Terraform's records instead of the console.

```bash
terraform state show aws_eip.web_instance
```

| Attribute | Meaning |
|---|---|
| `public_ip` | The permanent address |
| `allocation_id` / `id` | `eipalloc-...` (what `aws_eip_association` needs) |
| `association_id` | The EIP-to-instance link AWS created |
| `network_interface` | The ENI the EIP is attached to |
| `private_ip` | Unchanged |

The page loaded on the EIP. The old auto-assigned IP was released.

![Web page on Elastic IP](images/screenshots/04-web-page-elastic-ip.png)

> [!NOTE]
> `state show` prints the full ARN, including the account ID. Redact it as `XXXXXXXXXXXX` before saving output anywhere.

### Step 14 Outputs

**Why this step:** prints the URL after every apply, with no console lookups.

```hcl
output "site_url" {
  value = "http://${aws_eip.web_instance.public_ip}"
}

output "instance_id" {
  value = aws_instance.web_instance.id
}
```

> [!WARNING]
> **Error avoided:** `output "http://44.x.x.x"` puts the content in the label. Labels are names (letters, numbers, `_` and `-`), and the content goes in `value`.

Result: `Changes to Outputs`, `Apply complete! Resources: 0 added, 0 changed, 0 destroyed`, then the `Outputs:` block.

### Step 15 First variable

**Why this step:** moves `t3.micro` out of `main.tf` so the size can change without editing the code.

`variables.tf`:
```hcl
variable "instance_type" {
  default = "t3.micro"
}
```
In `main.tf`: `instance_type = var.instance_type`

Result: `No changes`. That's a refactor: the same infrastructure with different code organization.

### Step 16 Precedence tests

**Why this step:** proves which source wins when several give the same variable a value. All of these were plan only.

| Test | Command / file | Plan showed |
|---|---|---|
| tfvars vs default | `terraform.tfvars`: `instance_type = "t3.small"` | `"t3.micro" -> "t3.small"` |
| -var vs all | `terraform plan -var="instance_type=t3.nano"` | `"t3.micro" -> "t3.nano"` |
| env var vs tfvars | `export TF_VAR_instance_type=t3.medium` then `plan` | `"t3.micro" -> "t3.small"` (tfvars wins) |
| Reset | `unset TF_VAR_instance_type`, tfvars back to `t3.micro` | `No changes` |

`~` = update in place. The instance type changes with a stop/start, and the `id` stays the same. The plan showed `public_ip -> (known after apply)`, but the attached EIP keeps the address.

### Step 17 Teardown and verification

```bash
terraform destroy      # Plan: 0 to add, 0 to change, 6 to destroy
terraform state list   # no output
```

Observed order: **rules + EIP (parallel) → instance (40s) → security group**. That's the reference graph in reverse. Console check: EC2 → Elastic IPs is empty.

---

## Final code

<details>
<summary>main.tf</summary>

```hcl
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
  to_port           = 80
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "x.x.x.x/32"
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
```
</details>

<details>
<summary>variables.tf, terraform.tfvars, outputs.tf</summary>

```hcl
# variables.tf
variable "instance_type" {
  default = "t3.micro"
}
```

```hcl
# terraform.tfvars
instance_type = "t3.micro"
```

```hcl
# outputs.tf
output "site_url" {
  value = "http://${aws_eip.web_instance.public_ip}"
}

output "instance_id" {
  value = aws_instance.web_instance.id
}
```
</details>

---

## Console equivalents

Use these to rebuild the same thing by hand, or to verify each Terraform step.

| Terraform resource | Console path | Key selections |
|---|---|---|
| `aws_security_group.web` | EC2 → Security Groups → **Create security group** | Name `menniboe-web-sg`, description as above, VPC = default, tag `Name = farm-web-sg` |
| `ingress_rule.http` | Same wizard → **Inbound rules → Add rule** | Type HTTP, TCP, 80, Source `0.0.0.0/0` |
| `ingress_rule.ssh` | Inbound rules → Add rule | Type SSH, TCP, 22, Source **My IP** |
| `egress_rule.all_out` | Outbound rules | All traffic, `0.0.0.0/0` (the console adds this by default, but Terraform doesn't) |
| `aws_instance.web_instance` | EC2 → **Launch instance** | Name `farm-web-server`, AMI Amazon Linux 2023, type `t3.micro`, key pair: proceed without (not needed), Network: default VPC, auto-assign public IP **Enable**, Firewall: **Select existing** → `menniboe-web-sg`, Storage: 8 GiB gp3 default, Advanced → **User data**: the script above |
| `aws_eip.web_instance` | EC2 → **Elastic IPs → Allocate Elastic IP address** (Amazon's pool, `us-east-1`), then **Actions → Associate** → Instance `farm-web-server` | Tag `Name = farm-web-eip` |
| Teardown | Disassociate + **Release** EIP → **Terminate** instance → delete security group | Release the EIP first, otherwise it keeps billing |

---

## Removing one resource

| Method | How | When |
|---|---|---|
| Remove from code (preferred) | Delete or comment out the block → `plan` → `apply` | Permanent removal. Code and reality stay in sync. |
| Target | `terraform destroy -target=aws_instance.web_instance` | One-off. It also destroys dependents, and the next normal `apply` recreates the resource if the block is still in code. |

> [!CAUTION]
> Never delete the state file to remove resources. Terraform forgets them, but they keep running and billing in AWS.

---

## Team identity in shared code

- Don't commit `profile =` in a shared provider block. Teammates' profile names differ.
- Each engineer sets identity outside the code: `export AWS_PROFILE=...` or `aws sso login` (IAM Identity Center). The provider's **credential chain** picks it up.
- Production pattern: SSO → assume a shared deployer role. Applies run from a CI/CD pipeline using OIDC. Remote state with locking (Block 10) prevents simultaneous applies. CloudTrail records each person's actions.

---

## Troubleshooting log

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | `Invalid resource type` | Wrote `resource "aws"` | Use full type `aws_security_group` |
| 2 | Docs example used `list` keyword | Opened a **List Resource** page | Choose the entry under **Resources** |
| 3 | Rule would fail at apply | `security_group_id = "menniboe-web-sg"` (a name, as text) | `aws_security_group.web.id` without quotes |
| 4 | Plan showed the reference as literal text | Quotes around the reference | Remove the quotes |
| 5 | Wrong arguments in SSH rule | `name`, `ip_protocol = "ssh"`, duplicate `ip_protocol` | Use `tags`, `"tcp"` and `cidr_ipv4` |
| 6 | `AccessDeniedException ssm:GetParameter` | Least-privilege lab user has no SSM access | `aws ec2 describe-images` |
| 7 | `set of string required` | `vpc_security_group_ids` without `[ ]` | Wrap in a list |
| 8 | Heredoc parse error | `<<- EOF` with a space | `<<-EOF` |
| 9 | `2 to add, 1 to destroy` | Renamed an applied resource label | Rename it back (or use `moved`, Block 7) |
| 10 | `Invalid output name` | URL used as the output label | Label `site_url`, URL in `value` |
| 11 | `Apply cancelled` | Typed `Yes` | Only lowercase `yes` approves |

---

## Cheat sheet

| I want to… | Use |
|---|---|
| A firewall for an instance | `aws_security_group` + standalone `aws_vpc_security_group_ingress_rule` / `_egress_rule` |
| One port | `from_port` = `to_port` |
| All traffic | `ip_protocol = "-1"`, no ports |
| Only my IP | `cidr_ipv4 = "x.x.x.x/32"` |
| A public IP that never changes | `aws_eip` with `domain = "vpc"` |
| Swap instances behind one EIP | `aws_eip_association` |
| Read a generated value | `type.name.attribute` (no quotes) |
| Put a value inside text | `"prefix-${type.name.attribute}"` |
| See every attribute | `terraform state show <address>` |
| Print values after apply | `output "name" { value = ... }` |
| Make a value configurable | `variable` + `var.name` |
| Per-environment values | `terraform.tfvars`, `prod.tfvars` + `-var-file=` |
| One-time override | `-var="name=value"` |
| Value from the environment | `export TF_VAR_name=value` |

---

## Acronyms

| Acronym | Meaning |
|---|---|
| AMI | Amazon Machine Image |
| API | Application Programming Interface |
| ARN | Amazon Resource Name |
| AZ | Availability Zone |
| CI/CD | Continuous Integration / Continuous Delivery |
| CIDR | Classless Inter-Domain Routing |
| CLI | Command Line Interface |
| DNS | Domain Name System |
| EBS | Elastic Block Store |
| EC2 | Elastic Compute Cloud |
| EIP | Elastic IP |
| ENI | Elastic Network Interface |
| HCL | HashiCorp Configuration Language |
| HTTP / HTTPS | Hypertext Transfer Protocol (Secure) |
| IAM | Identity and Access Management |
| IP | Internet Protocol |
| OIDC | OpenID Connect |
| SG | Security Group |
| SSH | Secure Shell |
| SSM | AWS Systems Manager |
| SSO | Single Sign-On |
| TCP | Transmission Control Protocol |
| TLS | Transport Layer Security |
| VPC | Virtual Private Cloud |
