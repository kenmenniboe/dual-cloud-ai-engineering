# AZ-104 Day 5: Azure VMs (Build, Connect, Disks)

Built, connected to and worked with disks on a Windows and a Linux virtual machine in Azure (course lectures 7–27). The running example is **the farm**: a Windows records server and a Linux web server.

![Lab overview](images/diagrams/00-lab-overview.svg)

## What I learned

- An Azure VM is a **team of resources** (VM, OS disk, temp disk, data disks, NIC, VNet/subnet, NSG, public IP). Deleting the VM only removes the parts marked to delete with it.
- How each **Create VM wizard** tab builds part of that team, and which choices are fixed at creation (region, availability option, security type).
- Reading size names (`Standard_D2alds_v6`), and how **vCPU quota per family per region** blocks deployments.
- The **four connection checkpoints**: public IP → NSG → OS firewall → listening service; TIMED_OUT vs REFUSED.
- **SSH key pairs**: Azure keeps the public key, the private key downloads once.
- **Managed disk types**, LRS vs ZRS, host caching, grow-only sizing.
- Data disks need **two hands**: attach at a LUN in Azure, then initialize, format and letter in the OS.
- **Stop vs deallocate**, and why the temp disk is wiped.
- **Snapshots** must become a disk before attaching; a copy on the same VM starts Offline.

## Key results

| Item | Result |
|---|---|
| Windows VM | `vm-farm-win01`, Windows Server 2025 Datacenter: Azure Edition, `Standard_D2alds_v6` (2 vCPUs, 4 GiB), Trusted launch, Standard SSD; about $250/month estimate |
| Linux VM | Ubuntu 24.04 LTS, `Standard_D2alds_v6`, Ed25519 SSH key |
| RDP | Rule locked to my IP; connected from a Mac with Windows App |
| SSH | `chmod 400` + `ssh -i` connected; key in `authorized_keys` |
| Web pages | IIS (Windows) and nginx (Linux) welcome pages loaded on port 80 |
| Data disk | 32 GiB Standard SSD at LUN 0 → GPT → NTFS → **G: FarmRecords** |
| Temp disk test | After deallocate + start: **F: (temp disk) and its file gone**, **G: (data disk) and its file kept** |
| Snapshot restore | Incremental snapshot (Standard HDD ZRS) → new disk → LUN 1 → Offline → Online as **D: FarmRecords** with the same file |

## Issues solved

| Issue | Fix |
|---|---|
| DSv5, DLSv5 and Bsv2 family quotas were 0 ("No deployable options") | Used `Standard_D2alds_v6` |
| RDP open to the internet | Locked the NSG source to my IP |
| Web page timed out | NSG rule was on 8080; changed to HTTP 80 |
| 110 GB disk formatted as F: by mistake | v6 NVMe temp disk is presented raw; attached and formatted the real data disk as G: |
| Restored disk Offline | Disk signature collision; brought it Online |
| Both VMs had 172.16.0.4 | Second VNet overlapped; use one VNet |

## Files

| File | Contents |
|---|---|
| [notes.md](notes.md) | Concepts (9 modules with diagrams and AWS comparisons), full console lab steps with values, errors and fixes, troubleshooting log, cheat sheet, exam clues, acronyms |
| [commands.md](commands.md) | PowerShell and Bash commands from the lab, plus Azure CLI for a CLI-only redo |
| [images/diagrams/](images/diagrams/) | 10 SVG diagrams (lab overview + one per module) |
| [images/screenshots/](images/screenshots/) | 80 lab screenshots, named by step, sensitive values blacked out |
