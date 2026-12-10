# Terraform Day 2 — State, Drift, Refresh and Provider Versioning

Course: HashiCorp Certified: Terraform Associate (004), Block 2 (lectures 28–37).
Cloud: AWS, us-east-1. Builds on Day 1 (`terraform/aws/terraform-first-ec2/`).

## Table of contents

- [1. The big idea: three views of one resource](#1-the-big-idea-three-views-of-one-resource)
- [2. What is inside the state file](#2-what-is-inside-the-state-file)
- [3. Desired state vs current state (drift)](#3-desired-state-vs-current-state-drift)
- [4. Terraform refresh](#4-terraform-refresh)
- [5. Provider versioning and the lock file](#5-provider-versioning-and-the-lock-file)
- [6. Provider tiers](#6-provider-tiers)
- [7. HCL reading guide: blocks vs arguments](#7-hcl-reading-guide-blocks-vs-arguments)
- [8. Questions I asked](#8-questions-i-asked)
- [9. Hands-on lab](#9-hands-on-lab)
  - [Step 1 — Create the project folder](#step-1--create-the-project-folder)
  - [Step 2 — Write the terraform block](#step-2--write-the-terraform-block)
  - [Step 3 — Write the provider block](#step-3--write-the-provider-block)
  - [Step 4 — Write the resource block](#step-4--write-the-resource-block)
  - [Step 5 — terraform init](#step-5--terraform-init)
  - [Step 6 — Inspect what init created](#step-6--inspect-what-init-created)
  - [Step 7 — terraform fmt](#step-7--terraform-fmt)
  - [Step 8 — terraform validate](#step-8--terraform-validate)
  - [Step 9 — terraform plan](#step-9--terraform-plan)
  - [Error: InvalidClientTokenId on terraform plan](#error-invalidclienttokenid-on-terraform-plan)
  - [Step 10 — terraform apply](#step-10--terraform-apply)
  - [Step 11 — Read the state file](#step-11--read-the-state-file)
  - [Step 12 — Verify in the console](#step-12--verify-in-the-console)
  - [Step 13 — Cause drift in the console](#step-13--cause-drift-in-the-console)
  - [Step 14 — terraform plan -refresh-only](#step-14--terraform-plan--refresh-only)
  - [Step 15 — terraform apply -refresh-only](#step-15--terraform-apply--refresh-only)
  - [Step 16 — terraform plan (revert proposal)](#step-16--terraform-plan-revert-proposal)
  - [Step 17 — terraform apply (fix drift)](#step-17--terraform-apply-fix-drift)
  - [Step 18 — terraform destroy](#step-18--terraform-destroy)
- [10. Lab sequence summary](#10-lab-sequence-summary)
- [11. Final main.tf](#11-final-maintf)
- [12. Acronyms](#12-acronyms)

---

## 1. The big idea: three views of one resource

![Terraform state lab](images/terraform-state-lab.svg)

Every Terraform-managed resource exists in three places:

| View | Where it lives | What it says |
|---|---|---|
| **Desired state** | `main.tf` (code) | What should exist |
| **Recorded state** | `terraform.tfstate` | What Terraform built and remembers |
| **Current state** | AWS | What really exists right now |

`plan` refreshes the recorded state from AWS, compares it with the code, and proposes the changes needed to make reality match the code.

> [!TIP]
> Analogy: a farm administrator keeps a **ledger** (state) of every barn built from the **blueprint** (code). Walking the fields to update the ledger is the **refresh**. Rebuilding a barn to match the blueprint is the **apply**. A shed someone built without the blueprint was never in the ledger, so the administrator leaves it alone.

---

## 2. What is inside the state file

`terraform.tfstate` is a JSON (JavaScript Object Notation) file created by the first `apply`. Trimmed example from this lab:

```json
{
  "version": 4,
  "terraform_version": "1.17.2",
  "serial": 1,
  "lineage": "299139f1-...",
  "resources": [
    {
      "mode": "managed",
      "type": "aws_instance",
      "name": "lab_ec2",
      "provider": "provider[\"registry.terraform.io/hashicorp/aws\"]",
      "instances": [
        {
          "attributes": {
            "id": "i-048759250ab067ad9",
            "instance_type": "t3.micro",
            "public_ip": "x.x.x.x",
            "tags": { "Name": "tf-state-lab" }
          }
        }
      ]
    }
  ]
}
```

What matters:

- **The link.** `type` + `name` (`aws_instance.lab_ec2`) is paired with the real `id`. This pairing is how Terraform knows which instance is "yours." Lose the state file and the next `apply` creates a duplicate; the original keeps running, unmanaged.
- **Everything AWS returned.** Code set three things (AMI, instance type, tags); state stores dozens (IDs, IPs, subnet, ARN). These stored attributes are what cross-resource references use later (Block 3).
- **`serial`** increases on every write to state (it can rise by more than one during a single apply). **`lineage`** is a unique ID created with the state and never changes. Together they stop an older copy from overwriting a newer one.
- **Never edit it by hand.** Use `terraform state` commands when needed (Block 10).
- **It can contain secrets** in plain text (for example, database passwords). It never goes in Git; production teams use a remote backend such as S3 (Block 10).
- `terraform.tfstate.backup` is the previous version, kept automatically before each write.

> [!WARNING]
> The state file is not a cache or a log. Deleting it makes Terraform forget everything it built.

---

## 3. Desired state vs current state (drift)

Terraform's goal: **make the current state match the desired state.**

**Drift** is any change made outside Terraform, for example a console edit. On the next `plan`, Terraform detects the difference and proposes to change reality back to the code. The code wins.

> [!IMPORTANT]
> **Terraform only enforces what is written in code.** If an attribute is not in `main.tf` (for example, `vpc_security_group_ids`), a console change to it will not show up as something to fix, because there is no desired value to compare against. If an attribute matters, write it in code.

Other points:

- Terraform only checks resources that are in state. A resource created by hand in the console is ignored entirely (bringing it under management is `terraform import`, Block 11).
- Team rule: change infrastructure in code, not in the console.

---

## 4. Terraform refresh

Refresh asks AWS for the current details of every resource in state and writes them into the state file. **It changes state only — never AWS, never code.**

| Command | What it does | Writes state? | Changes AWS? |
|---|---|---|---|
| `terraform plan` / `apply` | Refresh automatically, then compare with code | apply: yes | apply: yes |
| `terraform plan -refresh-only` | Show how reality differs from state | No | No |
| `terraform apply -refresh-only` | Record reality into state (asks `yes`) | Yes | No |
| `terraform refresh` | Same as above, no preview, no prompt | Yes | No |
| `-refresh=false` (flag) | Skip refresh to speed up large plans | — | — |

> [!WARNING]
> `terraform refresh` is **deprecated**. With a wrong region configured it can't find your resources, concludes they are gone, and silently removes them from state while they keep running. Use `terraform apply -refresh-only` instead.

> [!TIP]
> Memory hooks: **plan = look, apply = write** (with or without `-refresh-only`). **Refresh-only: state follows reality. Normal apply: reality follows code.**

---

## 5. Provider versioning and the lock file

```hcl
terraform {
  required_version = ">= 1.10"   # optional: constrains the Terraform CLI itself
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"         # constrains the AWS provider plugin
    }
  }
}
```

| Constraint | Allows | Notes |
|---|---|---|
| `= 6.2.0` / `"6.2.0"` | Exactly 6.2.0 | Strictest |
| `>= 6.0` | 6.0 and anything newer, **including 7.x, 8.x** | Risky alone (Day 1 mistake) |
| `>= 6.0, < 7.0` | 6.0 up to, not including, 7.0 | Combined constraints |
| `~> 6.0` | 6.1, 6.75, ... never 7.0 | Only the rightmost number written may increase |
| `~> 6.2.0` | 6.2.1 ... 6.2.9, never 6.3 | One extra `.0` = much stricter |
| `!=`, `<`, `<=`, `>` | As expected | |

**`.terraform.lock.hcl`** (dependency lock file):

- Created by `init`; records the exact version chosen and checksums (hashes) of the download.
- Every later `init` installs that exact version, even if a newer one fits the constraint.
- `terraform init -upgrade` moves to the newest version the constraint allows and updates the lock file.
- **Commit it to Git** so everyone and every CI/CD pipeline uses the same version.

| File | Written by | In Git? |
|---|---|---|
| `main.tf` | You | Yes |
| `.terraform.lock.hcl` | `init` | **Yes** |
| `.terraform/` | `init` (plugin binaries) | No |
| `terraform.tfstate`, `.backup` | `apply` / `destroy` | **Never** |

---

## 6. Provider tiers

| Tier | Maintained by | Example |
|---|---|---|
| **Official** | HashiCorp | `hashicorp/aws`, `hashicorp/azurerm` |
| **Partner** | Technology companies in HashiCorp's partner program | `datadog/datadog`, `mongodb/mongodbatlas` |
| **Community** | Individuals or groups, no official review | Check activity and quality before relying on one |

- Any provider outside the `hashicorp/` namespace must have an explicit `source` in `required_providers`.
- Providers are not limited to clouds: anything with an API can have one (for example, the GitHub provider can create repositories).

---

## 7. HCL reading guide: blocks vs arguments

HCL (HashiCorp Configuration Language) has two shapes:

- **Block** = a section/container: a keyword (plus labels) followed by `{`. **No `=`.**
- **Argument** = a setting: `name = value`. **Always `=`.**

```hcl
terraform {                      # block (no labels)
  required_providers {           # nested block
    aws = {                      # argument whose value is an object
      source  = "hashicorp/aws"  # argument
      version = "~> 6.0"         # argument
    }
  }
}

provider "aws" {                 # block, 1 label (must match the local name in required_providers)
  region  = "us-east-1"
  profile = "terraform-lab"
}

resource "aws_instance" "lab_ec2" {   # block, 2 labels: resource type + local name
  ami           = "ami-..."
  instance_type = "t3.micro"
  tags = {                             # argument with a map value
    Name = "tf-state-lab"              # what the console shows in the Name column
  }
}
```

- Rule of thumb: **look for the `=`.** If it's there, it's an argument.
- `lab_ec2` is Terraform's local name (AWS never sees it). `tf-state-lab` is the AWS `Name` tag. The full address is `aws_instance.lab_ec2`.
- Labels per block type: `terraform` = 0, `provider` = 1, `resource` = 2.

---

## 8. Questions I asked

**Is `main.tf` the only file name Terraform accepts?**
No. Terraform reads **every `.tf` file in the folder** and treats them as one configuration. `main.tf` is a convention; larger projects split code into `providers.tf`, `variables.tf`, `outputs.tf`. The **folder** is the project, which is why each lab gets its own folder (and its own state).

**What does HCL stand for?**
HashiCorp Configuration Language.

**Is `.tf` the extension that marks a Terraform file?**
Yes. Related files: `.tfvars` (variable values), `.tfstate` (state, written by Terraform), `.terraform.lock.hcl` (lock file, written by `init`).

**Would `terraform fmt` have worked before `terraform init`?**
Yes. `fmt` only reads the text of `.tf` files. Commands that need to understand AWS resources need the provider plugin that `init` downloads:

| Command | Needs | Works before init? |
|---|---|---|
| `fmt` | File text only | Yes |
| `validate` | Provider plugin (schema) | No |
| `plan`, `apply`, `destroy` | Plugin + credentials | No |

**Why a new folder instead of reusing Day 1's?**
Each folder has its own state. A fresh folder means no `terraform.tfstate` until the first apply, so state can be watched from creation to empty.

---

## 9. Hands-on lab

**Goal:** build one EC2 instance from hand-written code, then use it to see state, drift and refresh in action.

**Prerequisites (from Day 1):** Terraform CLI installed, VS Code Terraform extension, IAM user `terraform-lab` with EC2-only permissions, AWS CLI profile `terraform-lab`.

### Step 1 — Create the project folder

**Why:** each folder is a separate Terraform project with its own state.

```bash
cd ~/Desktop/My_Cloud_AI_Engineer_Journey/dual-cloud-ai-engineering/terraform/aws
mkdir terraform-state && cd terraform-state && pwd
```

```
terraform/aws/
├── terraform-first-ec2/    ← Day 1
└── terraform-state/        ← Day 2
```

### Step 2 — Write the terraform block

**Why:** tells Terraform which provider plugin to download and which versions are allowed. Creates nothing in AWS.

```bash
code main.tf
```

```hcl
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
```

### Step 3 — Write the provider block

**Why:** tells the AWS plugin where to build (region) and which credentials to use (profile).

```hcl
provider "aws" {
  region  = "us-east-1"
  profile = "terraform-lab"
}
```

### Step 4 — Write the resource block

**Why:** the desired state — the only block that describes something that should exist in AWS. The `Name` tag is included so it can be used to demonstrate drift.

```hcl
resource "aws_instance" "lab_ec2" {
  ami           = "ami-096ef200a877f36af"   # us-east-1 AMI reused from Day 1
  instance_type = "t3.micro"

  tags = {
    Name = "tf-state-lab"
  }
}
```

> [!NOTE]
> AMI IDs are region-specific and get replaced over time. Copy a current one from the EC2 launch wizard if this one no longer exists. Looking up the latest AMI automatically is a data source (Block 5).

### Step 5 — terraform init

**Why:** downloads the provider plugin that matches the constraint and creates the lock file. Required once per new folder.

```bash
terraform init
```

```
- Finding hashicorp/aws versions matching "~> 6.0"...
- Installing hashicorp/aws v6.75.0...
- Installed hashicorp/aws v6.75.0 (signed by HashiCorp)

Terraform has created a lock file .terraform.lock.hcl ...
Terraform has been successfully initialized!
```

- `~> 6.0` allowed the newest 6.x → **6.75.0**.
- `Initializing the backend...` = default **local** backend (state will be a file in this folder).

### Step 6 — Inspect what init created

**Why:** see what Terraform adds before any state exists.

```bash
ls -la
```

```
.terraform/            ← downloaded plugin (not committed)
.terraform.lock.hcl    ← exact version + hashes (committed)
main.tf                ← my code
```

No `terraform.tfstate` yet: nothing has been built.

### Step 7 — terraform fmt

**Why:** rewrites files into the standard style (2-space indents, aligned `=`). Layout only, never meaning.

```bash
terraform fmt
```

Prints `main.tf` if it changed the file.

### Step 8 — terraform validate

**Why:** checks meaning against the provider schema (valid arguments, closed blocks) without contacting AWS.

```bash
terraform validate
```

```
Success! The configuration is valid.
```

`validate` does not check whether the AMI exists or the credentials work.

### Step 9 — terraform plan

**Why:** first command that contacts AWS. Compares code, state (none yet) and AWS, and previews the changes.

```bash
terraform plan
```

### Error: InvalidClientTokenId on terraform plan

```
Error: Retrieving AWS account details: validating provider credentials:
retrieving caller identity from STS: operation error STS: GetCallerIdentity,
https response error StatusCode: 403 ... api error InvalidClientTokenId:
The security token included in the request is invalid.
  on main.tf line 10, in provider "aws":
```

**Reading it:** before anything else, the provider calls STS (Security Token Service) `GetCallerIdentity` to confirm the credentials. `InvalidClientTokenId` means AWS does not recognise the **access key ID** at all (not a permissions problem).

**Isolate it (take Terraform out of the picture):**

```bash
aws sts get-caller-identity --profile terraform-lab
```

Same error → credentials problem, not Terraform.

**Root cause:** IAM → Users → `terraform-lab` → Security credentials showed **0 access keys**. The key saved locally had been deleted in IAM.

**Fix (console):**

1. IAM → Users → `terraform-lab` → **Security credentials** → **Create access key**.
2. Use case: **Command Line Interface (CLI)** → tick the confirmation → **Next**.
3. Description tag: `terraform-lab-cli-macbook` → **Create access key**.
4. Keep the **Retrieve access keys** page open (the secret is shown only once).

> [!TIP]
> Always add a description tag to access keys, so it's clear later what a key is used for before anyone removes it.

**Fix (local):**

```bash
aws configure --profile terraform-lab
# AWS Access Key ID:     <new key ID>
# AWS Secret Access Key: <new secret>
# Default region name:   us-east-1
# Default output format: json
```

**Verify:**

```bash
aws sts get-caller-identity --profile terraform-lab
```

ARN ends in `user/terraform-lab` → fixed. `main.tf` needed no change because it refers only to the profile name.

> [!NOTE]
> Long-lived access keys are acceptable for a single-user lab with a least-privilege user. In production, IAM Identity Center (short-lived credentials) is the recommended approach.

> [!NOTE]
> Screenshot placeholder: IAM Security credentials tab showing the new access key with its description tag (key ID redacted)

**Plan output after the fix (key lines):**

```
  # aws_instance.lab_ec2 will be created
  + resource "aws_instance" "lab_ec2" {
      + ami           = "ami-096ef200a877f36af"
      + id            = (known after apply)
      + instance_type = "t3.micro"
      + public_ip     = (known after apply)
      + tags          = { + "Name" = "tf-state-lab" }
      ...
Plan: 1 to add, 0 to change, 0 to destroy.
```

How to read a plan:

- Symbols: `+` create, `~` update in place, `-` destroy, `-/+` destroy then re-create (new ID).
- `# aws_instance.lab_ec2` = the resource address (type.local_name).
- Values I wrote are shown; `(known after apply)` = values only AWS can decide. After apply, all of them are written into state.
- `vpc_security_group_ids`, `subnet_id` are unknown because I didn't set them: AWS uses the default VPC and default security group.
- The `-out` note: saving a plan to a file is Block 6.

### Step 10 — terraform apply

**Why:** executes the plan and creates the state file.

```bash
terraform apply    # type: yes
```

```
aws_instance.lab_ec2: Creating...
aws_instance.lab_ec2: Creation complete after 13s [id=i-048759250ab067ad9]
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

### Step 11 — Read the state file

**Why:** see the ledger right after it's created. Look only, never edit.

```bash
code terraform.tfstate
```

| Field | Value |
|---|---|
| `serial` | `1` |
| `type` / `name` | `aws_instance` / `lab_ec2` |
| `attributes.id` | `i-048759250ab067ad9` (matches the apply output) |
| `attributes.public_ip` | Assigned by AWS (never written in code) |

### Step 12 — Verify in the console

**Why:** compare the ledger with reality.

Console: **EC2 → Instances** (region N. Virginia) → instance **`tf-state-lab`**.

- Instance ID = `i-048759250ab067ad9` (same as state)
- Instance type = `t3.micro` (same as code)
- Instance state = Running

> [!NOTE]
> Screenshot placeholder: EC2 Instances list showing `tf-state-lab`, its instance ID and t3.micro

All three views agree → no drift.

### Step 13 — Cause drift in the console

**Why:** simulate a manual change to an attribute that **is** in code.

Console: select the instance → **Tags** tab → **Manage tags** → change `Name` value from `tf-state-lab` to `change-in-console` → **Save**.

> [!NOTE]
> Screenshot placeholder: Manage tags page with the Name value changed

| View | Name tag |
|---|---|
| Code | `tf-state-lab` |
| State | `tf-state-lab` (snapshot from step 10) |
| AWS | **`change-in-console`** |

### Step 14 — terraform plan -refresh-only

**Why:** detect drift without writing anything.

```bash
terraform plan -refresh-only
```

```
aws_instance.lab_ec2: Refreshing state... [id=i-048759250ab067ad9]

Note: Objects have changed outside of Terraform

  # aws_instance.lab_ec2 has changed
  ~ resource "aws_instance" "lab_ec2" {
        id   = "i-048759250ab067ad9"
      ~ tags = {
          ~ "Name" = "tf-state-lab" -> "change-in-console"
        }
        # (39 unchanged attributes hidden)
    }

This is a refresh-only plan, so Terraform will not take any actions to undo these.
```

- Refresh used the **ID from state** to query exactly one instance.
- Arrow direction: **ledger value → reality**.

### Step 15 — terraform apply -refresh-only

**Why:** accept the refresh: record reality in state. AWS is untouched and the drift is **recorded, not fixed**.

```bash
terraform apply -refresh-only    # type: yes
```

State after: `serial` **1 → 2**, `Name` = `change-in-console`.

| View | Name tag |
|---|---|
| Code | `tf-state-lab` |
| State | **`change-in-console`** |
| AWS | **`change-in-console`** |

### Step 16 — terraform plan (revert proposal)

**Why:** a normal plan compares refreshed state with **code**, so Terraform proposes to put the code's value back.

```bash
terraform plan
```

```
  ~ update in-place

  # aws_instance.lab_ec2 will be updated in-place
  ~ resource "aws_instance" "lab_ec2" {
        id   = "i-048759250ab067ad9"
      ~ tags = {
          ~ "Name" = "change-in-console" -> "tf-state-lab"
        }
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

| Step | Command | Arrow | Meaning |
|---|---|---|---|
| 14 | `plan -refresh-only` | `tf-state-lab` → `change-in-console` | State follows reality |
| 16 | `plan` | `change-in-console` → `tf-state-lab` | Reality follows code |

> [!TIP]
> `~ update in-place` keeps the same instance ID. Changes AWS can't make in place (for example, a new AMI) show `-/+` and produce a new instance. Always check for `-/+` before typing `yes`.

### Step 17 — terraform apply (fix drift)

**Why:** apply the code's desired value to AWS.

```bash
terraform apply    # type: yes
```

- Console: Name column shows **`tf-state-lab`** again.
- State: `serial` = **4**. The serial counts writes to state, and one apply can write more than once. It only ever increases.

### Step 18 — terraform destroy

**Why:** clean up, and see destroy use the ledger to find exactly what to delete.

```bash
terraform destroy    # confirm: Plan: 0 to add, 0 to change, 1 to destroy → yes
```

- Console: instance state **Terminated**.
- State file afterwards:

```json
{
  "version": 4,
  "terraform_version": "1.17.2",
  "serial": 6,
  "lineage": "299139f1-...",
  "outputs": {},
  "resources": [],
  "check_results": null
}
```

- `resources: []` → nothing left to remember. The file still exists, and the lineage is unchanged (same state, now empty).
- `terraform.tfstate.backup` holds the previous version.

> [!NOTE]
> Screenshot placeholder: EC2 Instances list showing the instance as Terminated

**Before committing**, confirm Git ignores state and plugins:

```bash
git status
```

Only `main.tf`, `.terraform.lock.hcl`, `README.md`, `notes.md`, `commands.md` and `images/` should appear as new files. If `terraform.tfstate*` or `.terraform/` show up, add them to `.gitignore` first:

```gitignore
.terraform/
*.tfstate
*.tfstate.*
```

---

## 10. Lab sequence summary

| # | Action | Result |
|---|---|---|
| 1 | Rename the tag in the console | Drift: AWS differs from code and state |
| 2 | `terraform plan -refresh-only` | Shows the drift. Changes nothing |
| 3 | `terraform apply -refresh-only` | Records the drift in state (serial up). AWS untouched |
| 4 | `terraform plan` | Proposes reverting the tag to the code value: `1 to change` |
| 5 | `terraform apply` | Drift fixed: console shows `tf-state-lab` |
| 6 | `terraform destroy` | Instance deleted, state emptied |

---

## 11. Final main.tf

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

resource "aws_instance" "lab_ec2" {
  ami           = "ami-096ef200a877f36af"
  instance_type = "t3.micro"

  tags = {
    Name = "tf-state-lab"
  }
}
```

---

## 12. Acronyms

| Acronym | Meaning |
|---|---|
| AMI | Amazon Machine Image |
| API | Application Programming Interface |
| ARN | Amazon Resource Name |
| AWS | Amazon Web Services |
| CI/CD | Continuous Integration / Continuous Delivery |
| CLI | Command Line Interface |
| EC2 | Elastic Compute Cloud |
| HCL | HashiCorp Configuration Language |
| HCP | HashiCorp Cloud Platform |
| IaC | Infrastructure as Code |
| IAM | Identity and Access Management |
| IP | Internet Protocol |
| JSON | JavaScript Object Notation |
| S3 | Simple Storage Service |
| STS | Security Token Service |
| VPC | Virtual Private Cloud |
