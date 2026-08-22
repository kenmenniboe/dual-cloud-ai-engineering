# AWS IAM & CLI — Commands

All CLI commands from this session, grouped by workflow stage. Copy-paste ready — swap `lab-admin` for your own profile/username where relevant.

## CLI Verification

```bash
aws --version
```

## Configuring a Named Profile

```bash
# See what profiles already exist
aws configure list-profiles
cat ~/.aws/credentials
cat ~/.aws/config

# Add a new profile without touching existing ones
aws configure --profile lab-admin
```

## Testing IAM Permissions

```bash
# Confirm authentication and list users
aws iam list-users --profile lab-admin

# Same command, run again after removing the user from Admin_group
# (expected result: Access Denied)
aws iam list-users --profile lab-admin

# Same command, run again after restoring group membership
# (expected result: succeeds, returns user list)
aws iam list-users --profile lab-admin
```

## Profile Management Reference

```bash
# Use a profile for a single command
aws <command> --profile lab-admin

# Or set it as the active profile for a terminal session
export AWS_PROFILE=lab-admin

# Revert to the default profile
unset AWS_PROFILE
```