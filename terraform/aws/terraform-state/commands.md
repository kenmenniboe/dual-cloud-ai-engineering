# Commands — Terraform State, Drift and Refresh

## Project setup

```bash
cd ~/Desktop/My_Cloud_AI_Engineer_Journey/dual-cloud-ai-engineering/terraform/aws
mkdir terraform-state && cd terraform-state && pwd
code main.tf
```

## Core workflow

```bash
terraform init            # download provider, create .terraform.lock.hcl
ls -la                    # see .terraform/ and the lock file
terraform fmt             # standard formatting (works before init)
terraform validate        # check code against the provider schema
terraform plan            # preview changes
terraform apply           # build (type: yes)
terraform destroy         # remove everything (type: yes)
```

## State inspection

```bash
code terraform.tfstate    # read only; never edit by hand
```

## Drift and refresh

```bash
terraform plan -refresh-only     # show drift; writes nothing
terraform apply -refresh-only    # record drift into state; AWS untouched (type: yes)
terraform plan                   # propose reverting reality to code
terraform apply                  # fix the drift (type: yes)
```

## Provider versioning

```bash
terraform init -upgrade          # move to newest version allowed by the constraint; updates lock file
```

## AWS credentials troubleshooting

```bash
aws sts get-caller-identity --profile terraform-lab    # test the profile outside Terraform
aws configure --profile terraform-lab                  # save a new access key to the profile
aws sts get-caller-identity --profile terraform-lab    # verify (ARN ends in user/terraform-lab)
```

## Git check before committing

```bash
git status    # terraform.tfstate*, .terraform/ must NOT appear
```

`.gitignore` entries if they do:

```gitignore
.terraform/
*.tfstate
*.tfstate.*
```
