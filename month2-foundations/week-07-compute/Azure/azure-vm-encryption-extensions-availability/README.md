# AZ-104 Day 6: VM Encryption, Extensions and Availability

![Lab overview](images/diagrams/lab-overview.svg)

## What I learned

- **Disk encryption layers:** server-side encryption is always on; a customer-managed key in Key Vault (through a disk encryption set) changes who controls it; encryption at host covers the temp disk and host cache; Azure Disk Encryption works inside the guest OS and retires on 15 September 2028.
- **Key Vault for disks:** soft delete and purge protection are required, RBAC separates vault management from key use, and the disk encryption set's managed identity needs Key Vault Crypto Service Encryption User.
- **Boot-time configuration:** custom data plus cloud-init runs once on first boot (EC2 user data); Custom Script Extension runs any time through the VM Agent (SSM Run Command); boot diagnostics enables Serial Console.
- **Availability:** availability sets spread VMs across fault and update domains (99.95%); availability zones spread them across datacenters (99.99%); moving VMs between groups, subscriptions and regions.

## Key results

| Proof | Result |
|---|---|
| Cloud-init built the web page with no login | Page served on first boot; cloud-init finished 35 seconds after power-on |
| OS disk encrypted with the farm's key | Disk encryption: **SSE with CMK** |
| Encryption at host | `securityProfile.encryptionAtHost = true` (enabled after deallocation) |
| Disabled key blocks the VM | Start **failed**: key must be enabled |
| Re-enabled key recovers the VM | Running again, same page and data |
| Custom Script Extension on a running VM | New line added from a private blob |
| Cost | Standard_D2alds_v6 at about $0.095/hr, lab total under $1 |

## Issues solved

| Issue | Fix |
|---|---|
| B-series v2 vCPU quota was 0 | Used Standard_D2alds_v6 |
| Encryption at host unavailable | Feature had been registered on the wrong subscription in Cloud Shell; switched with `az account set`, re-registered, refreshed the provider |
| Disk encryption set could not use the key | Granted its managed identity Key Vault Crypto Service Encryption User |
| CSE command still had the placeholder `sh script.sh` | Changed to `bash update-page.sh` before creating |

## Files

| File | Contents |
|---|---|
| [notes.md](notes.md) | Concepts, AWS comparisons, full console lab with screenshots, errors and fixes, cheat sheet, acronyms |
| [commands.md](commands.md) | All commands by stage, plus a CLI-only redo |
| `images/diagrams/` | Architecture diagrams (SVG) |
| `images/screenshots/` | Lab screenshots (redacted) |
