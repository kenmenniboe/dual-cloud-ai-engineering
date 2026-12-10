# Terraform State, Drift and Refresh (AWS)

Terraform Associate (004) — Block 2 (provider tiers, state file, desired vs current state, refresh, provider versioning).

![Lab architecture](images/terraform-state-lab.svg)

## What I learned

- **The state file (`terraform.tfstate`) is Terraform's memory.** It links each resource address in code (`aws_instance.lab_ec2`) to the real object in AWS (`i-0...`) and stores every attribute AWS returned, not just the ones I wrote.
- **Desired state vs current state.** Code is the desired state; AWS is the current state. `plan` compares them and proposes changes so reality matches the code. Terraform only enforces attributes that are written in code.
- **Drift** is any change made outside Terraform (for example, in the console).
- **Refresh** updates state to match reality; it never changes AWS. `terraform refresh` is deprecated, and `terraform plan -refresh-only` (look) / `terraform apply -refresh-only` (record) replace it.
- **Provider versioning.** `~> 6.0` allows any 6.x but never 7.0. `init` records the exact version and checksums in `.terraform.lock.hcl`, which belongs in Git; the state file never does.
- **Provider tiers.** Official (`hashicorp/`), Partner, and Community.
- HCL basics: blocks have no `=`; arguments always do. A resource block has two labels: resource type and local name.

## What I built

One `t3.micro` EC2 instance in us-east-1, written entirely by hand in `main.tf`, then:

1. Read the state file and matched it to the console.
2. Caused drift by renaming the `Name` tag in the console.
3. Detected it with `plan -refresh-only`, recorded it with `apply -refresh-only`.
4. Reverted it with a normal `plan` / `apply` (`~ update in-place`).
5. Destroyed everything and confirmed the state was emptied.

## Key results

| Check | Result |
|---|---|
| Provider installed | `hashicorp/aws v6.75.0` (signed by HashiCorp) |
| First apply | `1 added` — `id=i-048759250ab067ad9` |
| Drift detected | `"Name" = "tf-state-lab" -> "change-in-console"` |
| Drift fixed | `0 to add, 1 to change, 0 to destroy` |
| After destroy | `"resources": []`, serial 6, same lineage |

## Error fixed

`InvalidClientTokenId` (403) on `terraform plan`: the IAM access key saved under the `terraform-lab` CLI profile had been deleted in IAM. Created a new key and re-ran `aws configure --profile terraform-lab`. Details in [notes.md](notes.md#error-invalidclienttokenid-on-terraform-plan).

## Files

- [notes.md](notes.md) — full tutorial and redo guide
- [commands.md](commands.md) — every command, copy-paste ready
- `main.tf` — the lab code
