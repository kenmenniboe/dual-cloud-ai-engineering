# AZ-104 Day 5: Azure Virtual Machines (Build, Connect, Disks)

Reference notes for course lectures 7–27: how an Azure VM (virtual machine) is put together, how the Create VM wizard builds one, regions, sizes and quota, connecting over RDP (Remote Desktop Protocol) and SSH (Secure Shell), a web server on each VM, managed disks, data disks, stop vs deallocate, and snapshots. The lab follows a running example: **the farm** runs a Windows records server and a Linux web server in Azure.

![Lab overview](images/diagrams/00-lab-overview.svg)

---

## Table of contents

**Concepts**
- [Block A: Build](#block-a-build)
  - [Module 1 VM anatomy](#module-1-vm-anatomy)
  - [Module 2 The Create VM wizard](#module-2-the-create-vm-wizard)
  - [Module 3 Regions sizes quota and resizing](#module-3-regions-sizes-quota-and-resizing)
- [Block B: Connect](#block-b-connect)
  - [Module 4 Connecting to Windows over RDP](#module-4-connecting-to-windows-over-rdp)
  - [Module 5 Linux VMs and SSH keys](#module-5-linux-vms-and-ssh-keys)
  - [Module 6 A web server on each VM](#module-6-a-web-server-on-each-vm)
- [Block C: Disks](#block-c-disks)
  - [Module 7 Managed disk types](#module-7-managed-disk-types)
  - [Module 8 Data disks and stop vs deallocate](#module-8-data-disks-and-stop-vs-deallocate)
  - [Module 9 Snapshots](#module-9-snapshots)

**Hands-on lab**
- [Lab setup and values](#lab-setup-and-values)
- [Part 1: Windows VM](#part-1-windows-vm)
  - [Step 1 Open the Virtual machines blade](#step-1-open-the-virtual-machines-blade)
  - [Step 2 Recommended defaults page](#step-2-recommended-defaults-page)
  - [Step 3 Basics tab](#step-3-basics-tab)
  - [Step 4 Choose a size with quota](#step-4-choose-a-size-with-quota)
  - [Step 5 Disks tab](#step-5-disks-tab)
  - [Step 6 Networking tab](#step-6-networking-tab)
  - [Step 7 Management tab](#step-7-management-tab)
  - [Step 8 Monitoring tab](#step-8-monitoring-tab)
  - [Step 9 Advanced tab](#step-9-advanced-tab)
  - [Step 10 Tags tab](#step-10-tags-tab)
  - [Step 11 Review and create](#step-11-review-and-create)
  - [Step 12 Deployment and VM overview](#step-12-deployment-and-vm-overview)
  - [Step 13 Lock the RDP rule to your IP](#step-13-lock-the-rdp-rule-to-your-ip)
  - [Step 14 Connect with RDP](#step-14-connect-with-rdp)
  - [Step 15 Install IIS and open port 80](#step-15-install-iis-and-open-port-80)
- [Part 2: Linux VM](#part-2-linux-vm)
  - [Step 16 Create the Linux VM](#step-16-create-the-linux-vm)
  - [Step 17 Connect with SSH](#step-17-connect-with-ssh)
  - [Step 18 Install nginx and open port 80](#step-18-install-nginx-and-open-port-80)
  - [Step 19 Look at the Linux disks](#step-19-look-at-the-linux-disks)
- [Part 3: Data disk](#part-3-data-disk)
  - [Step 20 Attach a data disk at LUN 0](#step-20-attach-a-data-disk-at-lun-0)
  - [Step 21 The temp disk mix-up](#step-21-the-temp-disk-mix-up)
  - [Step 22 Initialize and format the data disk](#step-22-initialize-and-format-the-data-disk)
- [Part 4: Temp disk vs data disk test](#part-4-temp-disk-vs-data-disk-test)
  - [Step 23 Plant a test file on each disk](#step-23-plant-a-test-file-on-each-disk)
  - [Step 24 Stop and deallocate then start](#step-24-stop-and-deallocate-then-start)
  - [Step 25 Check what survived](#step-25-check-what-survived)
- [Part 5: Snapshot and restore](#part-5-snapshot-and-restore)
  - [Step 26 Create an incremental snapshot](#step-26-create-an-incremental-snapshot)
  - [Step 27 Create a disk from the snapshot](#step-27-create-a-disk-from-the-snapshot)
  - [Step 28 Attach the restored disk](#step-28-attach-the-restored-disk)
  - [Step 29 Bring the restored disk online](#step-29-bring-the-restored-disk-online)
- [Teardown](#teardown)

**Reference**
- [Troubleshooting log](#troubleshooting-log)
- [Service selection cheat sheet](#service-selection-cheat-sheet)
- [Exam clues](#exam-clues)
- [Acronyms](#acronyms)

---

## Block A: Build

## Module 1 VM anatomy

![VM anatomy](images/diagrams/01-vm-anatomy.svg)

A VM is a computer you rent by the minute inside a Microsoft datacenter. It runs on a physical server (the **host**), whose CPUs, memory and storage are split up by a hypervisor so each slice behaves like a full computer.

The single most important idea: **an Azure VM is not one resource. It is a team of separate resources** that the wizard builds together.

| Part | What it is | Farm picture | AWS match |
|---|---|---|---|
| Virtual machine | Compute only: size (vCPUs + RAM), image, admin account | The worker's desk | EC2 instance |
| OS disk | Required managed disk holding the OS (C: or /) | Main filing cabinet | Root EBS volume |
| Temporary disk | Fast local storage on the host; wiped when the VM moves hosts | Scratch desk that gets cleared | Instance store |
| Data disk | Optional extra managed disks for app data | Extra filing cabinets | Extra EBS volume |
| NIC (network interface card) | Plugs the VM into a subnet; holds the private IP | The phone line | ENI |
| VNet and subnet | The private network the NIC sits in | Neighborhood and street | VPC and subnet |
| NSG (network security group) | Allow/deny rules on the NIC or subnet | The gate guard | Security group (+ NACL ideas) |
| Public IP | Optional public address, attached to the **NIC**, not the VM | A number outsiders can call | Elastic IP |

> [!IMPORTANT]
> Deleting a VM only deletes the parts ticked **Delete with VM**. The **Delete public IP and NIC when VM is deleted** box on the Networking tab is **unchecked by default**, so those parts are left behind as orphans that keep costing money. Every part must be in the same region as the VM.

Billing in one line: compute (and the Windows license) is billed only while the VM is **allocated**; managed disks and a Standard public IP are billed for as long as they exist.

---

## Module 2 The Create VM wizard

![Create VM wizard](images/diagrams/02-create-vm-wizard.svg)

The Create VM page is an order form with tabs, and each tab builds one part of the team. Clicking **Review + create** early fills every other tab with defaults, which is how people end up with an expensive default size or an RDP port open to the whole internet.

| Tab | Builds or sets | Key choices |
|---|---|---|
| Basics | The VM itself | Resource group, name (Windows max **15 characters**), region, availability option, security type, image, size, admin account, inbound ports, licensing |
| Disks | OS disk and data disks | Disk type, size, Delete with VM, encryption at host, key management |
| Networking | VNet, subnet, NIC, NSG, public IP | NIC NSG None/Basic/Advanced, ports, delete public IP and NIC with VM, accelerated networking, load balancing |
| Management | Care and maintenance | Managed identity, Microsoft Entra ID login, auto-shutdown, Site Recovery, patching (hotpatch), Metadata Security Protocol |
| Monitoring | Health checks | Boot diagnostics (powers Serial Console), alerts, guest diagnostics, app health |
| Advanced | Extras | Extensions, VM Applications, custom data (run by cloud-init on Linux), capacity reservation |
| Tags | Labels | Tag every resource so the whole team shows up in Cost Management |
| Review + create | Final check | Read every line before **Create** |

**Basics details worth knowing**

- **Trusted launch** is the default security type: **Secure Boot** checks that start-up code is signed, and a **vTPM** (virtual Trusted Platform Module) stores keys. It needs Gen2 images. **Confidential VMs** also encrypt memory while running.
- Windows admin passwords: **12–123 characters**, 3 of 4 character types (upper, lower, digit, symbol). Names like `admin`, `administrator`, `root` and `user` are blocked.
- **Spot** uses spare capacity at a deep discount, but Azure can evict the VM with about 30 seconds' notice.
- **Azure Hybrid Benefit** removes the Windows license part of the price if you already own licenses. In this lab the Windows license was about **71%** of the estimate ($167.75 of $237.25/month).
- **Availability options** (none, availability zone, availability set) can only be chosen at creation.
- **Auto-shutdown** is created as its own small resource: `microsoft.devtestlab/schedules`.
- **Hotpatch** (security updates without a reboot) is available on *Azure Edition* Windows Server images.

> [!NOTE]
> The portal now opens a **"Choose recommended defaults that match your workload"** page first (Dev/Test vs Production, General purpose vs Memory vs Compute optimized), and the wizard itself is a **preview Create-VM experience** with a live cost panel on the right. **Skip this step** goes straight to the classic tabs.

> [!TIP]
> The Review tab lists tags for every resource *type* the wizard might create (availability set, SQL VM, Recovery Services vault…). Only the resources that are actually built get them.

---

## Module 3 Regions sizes quota and resizing

![Regions, sizes and quota](images/diagrams/03-regions-sizes-quota.svg)

**Regions.** A region is a group of datacenters in one area. Every resource lives in one region, chosen at creation. Choose a region by:

| Reason | Why it matters |
|---|---|
| Latency | Closer to users = faster |
| Availability | Not every size or service exists in every region |
| Price | The same size costs different amounts in different regions |
| Data residency | Rules about where data may live |

Many regions have **Availability Zones**: separate buildings with their own power, cooling and network. Zone numbers are mapped **per subscription**, so Zone 1 in one subscription is not necessarily the same building as Zone 1 in another. Most regions have a **paired region** in the same geography (East US ↔ West US); Microsoft updates pairs one at a time and prioritizes recovering one region of each pair. *(AWS match: Region and AZ; AWS has no "pair" concept.)*

**Reading a size name: `Standard_D2alds_v6`**

| Piece | Meaning |
|---|---|
| `Standard_` | Tier used by all current sizes |
| `D` | Family: **D** general purpose, **B** burstable, **E** memory optimized, **F** compute optimized, **N** GPU |
| `2` | vCPUs |
| `a` | AMD processor (no letter = Intel, `p` = Arm) |
| `l` | Low memory (2 GiB per vCPU) |
| `d` | Has a local temp disk |
| `s` | Can use Premium SSD |
| `_v6` | Hardware generation |

**Quota.** Every subscription has a **vCPU quota per VM family per region**, plus a **total regional vCPU quota**. A size from a family with 0 quota cannot deploy. Fix: request a quota increase, or choose a family or region with room. **Deallocated VMs still count against quota**; only deleting them frees it. *(AWS match: EC2 vCPU-based Service Quotas.)*

The size picker groups sizes as:

| Group | Meaning |
|---|---|
| Current / Extended / End of Life | Lifecycle of the series |
| Size not available | Not offered in this region, or out of capacity |
| Insufficient quota – family limit | Family vCPU quota too low |
| Insufficient quota – regional limit | Regional total too low |
| Incompatible with Trusted launch | e.g., some Arm (`p`) sizes |
| Unsupported generation | Image generation doesn't match |

**Resizing** changes only the compute; disks, NIC and a static public IP stay.

- It **always restarts** the VM.
- If the size you want isn't listed, **deallocate first** so Azure can place the VM on any hardware cluster.
- Blocked by: missing quota, switching between a **temp-disk and no-temp-disk** size, feature mismatch (Trusted launch, Gen2, NVMe), or more data disks than the new size allows.

---

## Block B: Connect

## Module 4 Connecting to Windows over RDP

![Four connection checkpoints](images/diagrams/04-rdp-four-checkpoints.svg)

RDP uses **TCP 3389** and shows the Windows desktop remotely. On a Mac the client is Microsoft's **Windows App**. A connection must pass four checkpoints in order; if any says no, it fails.

| Checkpoint | Windows VM | Where to look or fix |
|---|---|---|
| 1. Address | Public IP on the NIC | VM Overview |
| 2. Gate | NSG inbound rule allowing 3389 from your IP | VM → Networking → Network settings |
| 3. Inside lock | Windows Firewall allows RDP | Run command, Serial Console |
| 4. Someone home | Remote Desktop service running | Boot diagnostics, Serial Console, Redeploy |

- Lock the RDP rule's source to **My IP address**. Home IPs can change, which silently breaks a locked rule.
- A **Standard** public IP is static and keeps its address through stop/start.
- The first connection shows a **certificate warning** because the VM uses a self-signed certificate.
- Locked-out tools: **Reset password**, **Run command**, **Serial Console** (needs boot diagnostics), **Redeploy** (moves the VM to a new host and wipes the temp disk).
- **Azure Bastion** is the safer option: RDP/SSH through the portal over HTTPS 443, no public IP on the VM. *(AWS match: Session Manager / EC2 Instance Connect.)*

---

## Module 5 Linux VMs and SSH keys

![SSH key pairs](images/diagrams/05-linux-ssh-keys.svg)

Linux uses SSH on **TCP 22** for a text terminal. A key pair is two matching files:

| File | Where it lives | Picture |
|---|---|---|
| Public key | On the VM in `~/.ssh/authorized_keys`; Azure also saves it as an **SSH key resource** you can reuse | The padlock |
| Private key (`.pem`) | Only on your computer | The only key that opens it |

- Azure can generate the pair and offers the private key for download **exactly once**. Azure keeps only the public key. *(Same as an EC2 key pair.)*
- Key types: **RSA** (older, works everywhere) and **Ed25519** (newer, shorter, faster).
- On macOS, `chmod 400` the key or SSH refuses it as an unprotected private key.
- The first connection asks you to trust the VM's host key, which is saved in `~/.ssh/known_hosts`.
- Ubuntu on Azure has its firewall (`ufw`) **off** by default, so the NSG is the gate.
- Several people can sign in: one public key per line in `authorized_keys`; delete a line to revoke access.

---

## Module 6 A web server on each VM

![Web servers](images/diagrams/06-web-servers.svg)

A web server answers HTTP on **port 80** (HTTPS on 443).

| | Windows | Linux |
|---|---|---|
| Server | IIS (Internet Information Services) | nginx |
| Install | `Install-WindowsFeature -Name Web-Server -IncludeManagementTools` | `sudo apt update && sudo apt install -y nginx` |
| OS firewall | IIS install adds the Windows Firewall rule automatically | ufw off by default |
| NSG | Inbound rule for TCP 80 on **this VM's** NSG | Inbound rule for TCP 80 on **this VM's** NSG |

The NSG port must match the port the service actually listens on.

| Browser result | Meaning |
|---|---|
| `ERR_CONNECTION_TIMED_OUT` | Packet silently dropped: NSG or OS firewall (checkpoint 2 or 3) |
| `ERR_CONNECTION_REFUSED` | Reached the VM but nothing listening on that port (checkpoint 4) |
| Page loads | All four checkpoints allowed it |

---

## Block C: Disks

## Module 7 Managed disk types

![Managed disk types](images/diagrams/07-managed-disk-types.svg)

A **managed disk** is a virtual hard drive Azure stores outside the host, kept as three copies. Speed is measured in **IOPS** (operations per second), **throughput** (MB/s) and **latency** (time per operation). *(AWS match: EBS volume types.)*

| Type | Use | OS disk? | How speed is set |
|---|---|---|---|
| Ultra Disk | Lowest latency, demanding databases | No | Size, IOPS, throughput set separately; needs a zone |
| Premium SSD v2 | Demanding production, tunable | No | Size, IOPS, throughput set separately |
| Premium SSD | Production servers | Yes | Comes with the size tier |
| Standard SSD | Labs, test, light web (**this lab**) | Yes | Comes with the size tier |
| Standard HDD | Backups, rarely used data | Yes | Comes with the size tier |

- You pay for the **provisioned size**, not the data stored.
- Disks **grow but never shrink**; extend the partition inside the OS after growing.
- Changing the type of an attached disk usually needs the VM **deallocated**.
- Redundancy: **LRS** (3 copies in one datacenter) or **ZRS** (across 3 zones, Premium SSD and Standard SSD).
- Host caching: **Read/Write** for the OS disk, **Read-only** for read-heavy data, **None** for write-heavy logs. Not available on Premium SSD v2 or Ultra.
- Smaller SSD tiers can **burst** above their baseline using credits.
- Max size **32 TiB** (64 TiB for Premium SSD v2 and Ultra). The VM size also caps disk performance.
- All managed disks are encrypted at rest by default: **SSE with a platform-managed key (PMK)**.

---

## Module 8 Data disks and stop vs deallocate

![Data disks and deallocate](images/diagrams/08-data-disks-deallocate.svg)

**Adding a data disk takes two hands.**

| Hand | Where | What happens |
|---|---|---|
| 1 | Azure portal | Create the disk and attach it at a **LUN** (Logical Unit Number, the slot; the VM size limits how many). Attaching is **hot-plug**, no restart. |
| 2 | Inside the OS | Initialize as **GPT** (MBR only handles 2 TB), create a volume, format **NTFS**, assign a letter. Linux: `lsblk`, `parted`, `mkfs`, `mount`, `/etc/fstab`. |

> [!WARNING]
> Classic support case: "the disk is attached in the portal but missing in File Explorer." It was never initialized in Disk Management.

**Stop vs deallocate**

| How you turn it off | Portal status | Compute + license | Temp disk | Managed disks | Static public IP |
|---|---|---|---|---|---|
| Shut down inside the OS | Stopped | **Still charged** | Kept | Kept, charged | Kept |
| Portal **Stop** (deallocate) | Stopped (deallocated) | Not charged | **Wiped** | Kept, charged | Kept |

Deallocating releases the host. On the next start the VM may land on a different host, and the temp disk physically stayed on the old one.

> [!IMPORTANT]
> Older sizes show the temp disk as **D:** with a `DATALOSS_WARNING_README.txt`. **v6 sizes with a local NVMe temp disk present it raw**: no letter, shown in Disk Management as an uninitialized disk. Identify disks by **volume label** inside Windows or by **LUN** in Azure, never by Windows disk number (it can change between boots).

---

## Module 9 Snapshots

![Snapshot and restore](images/diagrams/09-snapshot-restore.svg)

A **snapshot** is a read-only, point-in-time copy of a managed disk, stored as its own resource. *(AWS match: EBS snapshot.)*

- You **cannot attach a snapshot**. Create a new managed disk from it, then attach that disk.
- **Incremental** (default) stores only blocks changed since the last snapshot, on **Standard HDD**, **zone-redundant (ZRS)** where the region has zones. **Full** copies everything every time.
- A snapshot of a running disk is **crash-consistent** (like pulling the power plug). Stop the app or deallocate for a clean copy.
- Snapshots can be copied to another region. They have no schedule or retention; for that, use **Azure Backup**.
- Attaching a restored copy to the **same VM** as its source causes a **disk signature collision**: Windows keeps the copy **Offline** until you bring it **Online**, which writes a new signature. The copy keeps the same volume label, so rename it.

---

# Hands-on lab

## Lab setup and values

| Setting | Value |
|---|---|
| Resource group | `rg-az104-day5` |
| Region | East US |
| Tags (all resources) | `project = az104-day5`, `env = lab` |
| Windows VM | `vm-farm-win01`, Windows Server 2025 Datacenter: Azure Edition, `Standard_D2alds_v6` |
| Linux VM | `farm-vm-win2` (see naming note), Ubuntu Server 24.04 LTS, `Standard_D2alds_v6` |
| Data disk | `vm-farm-win01-data01`, 32 GiB Standard SSD LRS, LUN 0 |
| Snapshot | `snap-data01-day5`, incremental, Standard HDD ZRS |
| Restored disk | `vm-farm-win01-restore`, 32 GiB Standard SSD LRS, LUN 1 |

> [!WARNING]
> Cost: each VM estimated about **$250/month** (about $0.33/hour) for Windows with license, about $62/month for the Linux default before the size change. Delete the resource group as soon as you finish.

---

## Part 1: Windows VM

### Step 1 Open the Virtual machines blade

**Why this step:** every VM starts from the Compute infrastructure blade; the empty list confirms you start with a clean subscription.

Portal: search **Virtual machines** → **Create** → **Azure virtual machine**.

![Empty VM list](images/screenshots/step-01-vm-list-empty.png)

### Step 2 Recommended defaults page

**Why this step:** the new portal asks for a workload preset before the wizard. Presets turn on extras (high availability, backup) that cost money, so choose deliberately.

| Field | Value |
|---|---|
| Workload environment | Dev/Test (only boot diagnostics) |
| Workload type | General purpose (D-Series) |
| Button | **Continue to create a VM** (or **Skip this step**) |

![Recommended defaults](images/screenshots/step-02-recommended-defaults.png)

### Step 3 Basics tab

**Why this step:** Basics builds the VM itself (the compute) and decides the image, the size and how you will sign in. Everything else on later tabs attaches to this.

| Section | Field | Value |
|---|---|---|
| Project details | Subscription | your subscription |
| | Resource group | **Create new** → `rg-az104-day5` |
| Instance details | Virtual machine name | `vm-farm-win01` |
| | Region | (US) East US |
| | Availability options | No infrastructure redundancy required |
| | Security type | Trusted launch virtual machines (Secure Boot + vTPM on) |
| | Image | Windows Server 2025 Datacenter: Azure Edition – x64 Gen2 |
| | VM architecture | x64 |
| | Size | `Standard_D2alds_v6` (see Step 4) |
| | Run with Azure Spot discount | unchecked |
| Administrator account | Username | `farmadmin` |
| | Password / Confirm | 12+ characters, 3 of 4 types |
| Inbound port rules | Public inbound ports | Allow selected ports |
| | Select inbound ports | RDP (3389) |
| Licensing | Use an existing Windows Server license | unchecked |

![Basics project details](images/screenshots/step-03a-basics-project-details.png)
![Image list](images/screenshots/step-03b-basics-image-list.png)
![Security type options](images/screenshots/step-03c-basics-security-type.png)

The default size `Standard_D2s_v5` failed straight away:

> [!WARNING]
> **Error:** `2 vCPUs are needed for this configuration, but only 0 vCPUs (of 0) remain for the standardDSv5Family.`
> **Cause:** the subscription has 0 quota for the DSv5 family in East US.
> **Fix:** pick a size from a family that has quota (Step 4).

![Default size quota error](images/screenshots/step-03d-basics-default-size-quota-error.png)
![Windows image with quota error](images/screenshots/step-03e-basics-windows-image-quota-error.png)
![Admin account and licensing](images/screenshots/step-03f-basics-admin-and-licensing.png)

### Step 4 Choose a size with quota

**Why this step:** a size is only usable if your subscription has vCPU quota for its family in this region. The picker shows why each size is blocked.

| Try | Result |
|---|---|
| Search `B2` (burstable) | B2s, B2ms: *Size not available*; B2als_v2/B2s_v2 etc.: *Insufficient quota – family limit*; B2pts_v2 etc. (Arm): *Incompatible with Trusted launch* |
| **Find deployable options** on B2als_v2 | `No deployable options were found for Standard_B2als_v2` |
| Clear the search → **D-Series v6 • Current** | `Standard_D2alds_v6` available → **Select** |

![No deployable options](images/screenshots/step-04a-size-b2als-no-deployable-options.png)
![B-series insufficient quota](images/screenshots/step-04b-size-b-series-insufficient-quota.png)
![B-series blocked groups](images/screenshots/step-04c-size-b-series-blocked-groups.png)
![Series lifecycle groups](images/screenshots/step-04d-size-series-lifecycle.png)
![D2alds_v6 selected](images/screenshots/step-04e-size-d2alds-v6-selected.png)

Result on Basics: `Standard_D2alds_v6 – 2 vCPUs, 4 GiB`, estimate **$237.25/month** (VM $69.50 + Windows license $167.75).

![Basics with D2alds_v6 and cost](images/screenshots/step-04f-basics-d2alds-v6-cost.png)

> [!TIP]
> Check quota before the wizard: `az vm list-usage --location eastus -o table`.

### Step 5 Disks tab

**Why this step:** builds the OS disk (required) and lets you add data disks. Disk type sets speed and cost.

| Field | Value |
|---|---|
| Encryption at host | not available (not registered for the subscription) |
| OS disk size | Image default (127 GiB) |
| OS disk type | **Standard SSD (LRS)** (default showed Premium SSD) |
| Delete with VM | checked |
| Key management | Platform-managed key |
| Enable Ultra Disk compatibility | off (only in zones 1–3) |
| Data disks | none yet (added in Part 3) |

![Disks tab](images/screenshots/step-05-disks-tab.png)

### Step 6 Networking tab

**Why this step:** builds the VNet, subnet, NIC, NSG and public IP, the parts that let anyone reach the VM.

| Field | Value |
|---|---|
| Virtual network | (new) `vnet-eastus-1` |
| Subnet | (new) `snet-eastus-1` – `172.16.0.0/24` |
| Public IP | (new) `vm-farm-win01-ip` |
| NIC network security group | Basic |
| Public inbound ports | Allow selected ports → RDP (3389) |
| Delete public IP and NIC when VM is deleted | **checked** (unchecked by default) |
| Enable accelerated networking | on (required by this size) |
| Load balancing | None |

![Networking VNet subnet public IP](images/screenshots/step-06a-networking-vnet-subnet-pip.png)
![Networking NSG and delete option](images/screenshots/step-06b-networking-nsg-delete-option.png)

### Step 7 Management tab

**Why this step:** sets identity, sign-in and patching, the "care and maintenance" of the VM.

| Field | Value |
|---|---|
| Metadata Security Protocol (IMDS / WireServer) | off |
| System assigned managed identity | off |
| Login with Microsoft Entra ID | off (would need the VM Administrator Login or VM User Login role) |
| Enable auto-shutdown | **off (deliberate: the resource group is deleted at the end)** |
| Site Recovery | off |
| Periodic assessment | off |
| Enable hotpatch | on (Azure Edition image) |
| Patch orchestration | Azure-orchestrated |
| Reboot setting | Reboot if required |
| Extended security update | off |
| Hibernation | off |

![Management identity and Entra](images/screenshots/step-07a-management-identity-entra.png)
![Management auto-shutdown and patching](images/screenshots/step-07b-management-autoshutdown-patching.png)

### Step 8 Monitoring tab

**Why this step:** boot diagnostics captures the VM's screen and serial log, which is what makes Serial Console and the boot screenshot work when you are locked out.

| Field | Value |
|---|---|
| Enable recommended alert rules | off |
| Boot diagnostics | Enable with managed storage account (recommended) |
| OS guest diagnostics | off |
| Application health monitoring | off |

![Monitoring](images/screenshots/step-08-monitoring-boot-diagnostics.png)

### Step 9 Advanced tab

**Why this step:** this is where post-build automation lives (extensions, apps, custom data). Left empty today; Day 6 uses it.

| Field | Value |
|---|---|
| Extensions | none |
| VM applications | none |
| Custom data | empty |
| Higher remote disk storage performance with NVMe | on (required by this size) |
| Capacity reservations | None |

![Advanced extensions](images/screenshots/step-09a-advanced-extensions.png)
![Advanced custom data](images/screenshots/step-09b-advanced-custom-data.png)

### Step 10 Tags tab

**Why this step:** tags make every resource in the team show up together in Cost Management.

| Name | Value | Resource |
|---|---|---|
| `project` | `az104-day5` | All resources selected |
| `env` | `lab` | All resources selected |

![Tags](images/screenshots/step-10-tags.png)

### Step 11 Review and create

**Why this step:** final check of every choice and the price. Validation must pass before **Create**.

| Check | Seen |
|---|---|
| Price | 1 × Standard D2alds_v6, 0.1870 USD/hr (compute) |
| Warning | "You have set RDP port(s) open to the internet" (fixed in Step 13) |
| Security | Trusted launch, Secure boot Yes, vTPM Yes |
| Disks | StandardSSD_LRS, Delete OS disk with VM Yes |
| Networking | Delete public IP and NIC when VM is deleted: Enabled |
| Tags | project/env listed for every possible resource type |

![Review price](images/screenshots/step-11a-review-price-terms.png)
![Review basics disks network](images/screenshots/step-11b-review-basics-disks-network.png)
![Review management monitoring](images/screenshots/step-11c-review-management-monitoring.png)
![Review tags](images/screenshots/step-11d-review-tags-per-resource.png)

### Step 12 Deployment and VM overview

**Why this step:** confirm the deployment and read the Essentials panel: status, size, public IP, private IP, VNet.

| Field | Value |
|---|---|
| Status | Running |
| Size | Standard D2alds v6 (2 vCPUs, 4 GiB) |
| Private IP | 172.16.0.4 |
| VNet/subnet | vnet-eastus-1/snet-eastus-1 |
| Disk controller | NVMe |

![Deployment complete](images/screenshots/step-12a-deployment-complete.png)
![VM overview with ESU notice](images/screenshots/step-12b-vm-overview-esu-warning.png)

> [!NOTE]
> **"ESU may be required"** shows on this Windows Server **2025** VM. It is a generic notice (Azure could not classify the image version). Extended Security Updates apply to Windows Server 2016 and older, so it can be ignored here.

### Step 13 Lock the RDP rule to your IP

**Why this step:** the wizard's RDP rule allows **Any** source, i.e., the whole internet. Limiting the source to your own IP closes checkpoint 2 to everyone else.

Portal: VM → **Networking** → **Network settings** → inbound rule **RDP** (priority 300).

| Field | Value |
|---|---|
| Source | IP Addresses |
| Source IP addresses/CIDR ranges | **My IP address** |
| Source port ranges | `*` |
| Destination | Any |
| Service | RDP (3389, TCP) |
| Action | Allow |
| Priority | 300 |
| Description | My local connection |

![RDP rule source](images/screenshots/step-13a-rdp-rule-source-my-ip.png)
![RDP rule locked](images/screenshots/step-13b-rdp-rule-locked.png)

> [!WARNING]
> If your home IP changes, the locked rule silently stops working. Update the source when RDP suddenly times out.

### Step 14 Connect with RDP

**Why this step:** proves all four checkpoints (public IP, NSG, Windows Firewall, Remote Desktop service).

1. VM → **Connect** → **Native RDP** → **Download RDP file**.
2. Open it in **Windows App** (Mac) → sign in as `farmadmin` → accept the self-signed certificate warning.
3. First sign-in: **Send diagnostic data to Microsoft** → choose **Required only** → **Accept**.
4. Server Manager opens.

![Diagnostic data](images/screenshots/step-14a-windows-diagnostic-data.png)
![Server Manager](images/screenshots/step-14b-server-manager.png)

### Step 15 Install IIS and open port 80

**Why this step:** turns the VM into the farm's web server and shows the NSG port must match the listening port.

1. In the VM, open **PowerShell as administrator**:

   ```powershell
   Install-WindowsFeature -Name Web-Server -IncludeManagementTools
   ```

2. Portal → VM → **Network settings** → **Create port rule** → **Inbound port rule**.

First try used a custom port 8080, which does not match IIS (it listens on 80):

![NSG rule 8080 first try](images/screenshots/step-15a-nsg-rule-8080-first-try.png)

Fixed rule:

| Field | Value |
|---|---|
| Source | IP Addresses → My IP address |
| Source port ranges | `*` |
| Destination | Any |
| Service | **HTTP** (80, TCP) |
| Action | Allow |
| Priority | 310 |
| Name | `listener-http` |

![NSG rule HTTP 80](images/screenshots/step-15b-nsg-rule-http-80-fixed.png)

3. Browse to `http://<public-ip>` → IIS welcome page.

![IIS welcome page](images/screenshots/step-15c-iis-welcome-page.png)

---

## Part 2: Linux VM

### Step 16 Create the Linux VM

**Why this step:** the same team of parts, but sign-in is an SSH key instead of a password.

| Field | Value |
|---|---|
| Resource group | `rg-az104-day5` |
| Region | (US) East US |
| Security type | Trusted launch |
| Image | Ubuntu Server 24.04 LTS – x64 Gen2 |
| Size | `Standard_D2alds_v6` (default `Standard_D2ls_v5` blocked) |
| Authentication type | SSH public key |
| SSH public key source | Generate new key pair |
| SSH key type | **Ed25519** |
| Public inbound ports | SSH (22) |
| Virtual network | (new) `vnet-eastus-2` |
| Tags | project/env |
| On Create | **Download private key and create resource** (one-time download) |

![Linux basics](images/screenshots/step-16a-linux-basics.png)

> [!WARNING]
> **Error:** `2 vCPUs are needed ... only 0 vCPUs (of 0) remain for the standardDLSv5Family.`
> **Fix:** chose `Standard_D2alds_v6` again.

![Linux DLSv5 quota error](images/screenshots/step-16b-linux-dlsv5-quota-error.png)
![Linux SSH key settings](images/screenshots/step-16c-linux-ssh-key-generate.png)

> [!IMPORTANT]
> **Naming mix-up:** three fields were filled in the wrong boxes. The VM was named `farm-vm-win2`, the admin username became `vm-farm-lnx01_key`, and the key `farm-vm-win2_key`. It works, but names are documentation. For a clean build use VM `vm-farm-lnx01`, username `farmadmin`, key `vm-farm-lnx01_key`.

> [!NOTE]
> **Overlapping VNets:** the Linux VM went into a new `vnet-eastus-2` that also used `172.16.0.0/24`, so both VMs got private IP `172.16.0.4`. Overlapping address spaces can never be peered. Put both VMs in one VNet (`vnet-eastus-1`).

### Step 17 Connect with SSH

**Why this step:** proves the key pair works and the NSG allows TCP 22.

```bash
cd ~/Downloads                      # or wherever the .pem was saved
chmod 400 farm-vm-win2_key.pem
ssh -i farm-vm-win2_key.pem vm-farm-lnx01_key@<public-ip>
# answer "yes" to trust the host key (saved to ~/.ssh/known_hosts)
cat ~/.ssh/authorized_keys          # the public key Azure placed on the VM
```

![SSH connected](images/screenshots/step-17-ssh-connected.png)

### Step 18 Install nginx and open port 80

**Why this step:** same web-server lesson on Linux; each VM has its own NSG, so each needs its own port 80 rule.

```bash
sudo apt update && sudo apt install -y nginx
```

First NSG rule was again created on 8080, and the browser timed out:

![Linux NSG 8080 first try](images/screenshots/step-18a-linux-nsg-8080-first-try.png)
![Browser timed out](images/screenshots/step-18b-browser-timed-out.png)

Fixed rule:

| Field | Value |
|---|---|
| Source | IP Addresses → My IP address |
| Service | HTTP (80, TCP) |
| Action | Allow |
| Priority | 310 |
| Name | `allow-http` |

![Linux NSG HTTP 80](images/screenshots/step-18c-linux-nsg-http-80-fixed.png)
![nginx welcome page](images/screenshots/step-18d-nginx-welcome-page.png)

### Step 19 Look at the Linux disks

**Why this step:** shows the OS disk and the raw NVMe temp disk before working with Windows disks.

```bash
lsblk
```

| Device | Size | What it is |
|---|---|---|
| `nvme0n1` | 30G | OS disk (`/`, `/boot`, `/boot/efi`) |
| `nvme1n1` | 110G | Local NVMe **temp disk**, raw, not mounted |
| `sr0` | 630K | Provisioning (cloud-init) CD |

![lsblk](images/screenshots/step-19-linux-lsblk.png)

---

## Part 3: Data disk

### Step 20 Attach a data disk at LUN 0

**Why this step:** hand 1 of 2. Azure creates the disk and plugs it into a slot (LUN) while the VM runs.

Portal: `vm-farm-win01` → **Disks** → **Create and attach a new disk**.

| Field | Value |
|---|---|
| LUN | 0 |
| Disk name | `vm-farm-win01-data01` |
| Storage type | Standard SSD (LRS) |
| Size (GiB) | 32 |
| Encryption | Platform-managed key |
| Host caching | Read-only |
| Button | **Apply** |

![Attach data disk](images/screenshots/step-20a-attach-data-disk-lun0.png)
![Data disk attached](images/screenshots/step-20b-data-disk-attached.png)

### Step 21 The temp disk mix-up

**Why this step:** kept as a lesson. On v6 NVMe sizes the **temp disk appears raw**, so Disk Management shows an uninitialized **110 GB** disk that looks like a new data disk.

What happened: Disk 1 (110 GB, *Not Initialized*) was initialized as GPT and formatted as **F: New Volume**, believing it was the data disk.

| Wizard page | Value used |
|---|---|
| Initialize Disk | Disk 1, GPT |
| Volume size | 112622 MB (all) |
| Drive letter | F |
| Format | NTFS, Default, label "New Volume", quick format |

![Initialize 110 GB disk](images/screenshots/step-21a-initialize-110gb-temp-disk.png)
![New simple volume on temp disk](images/screenshots/step-21b-new-simple-volume-on-temp-disk.png)
![Wizard welcome](images/screenshots/step-21c-volume-wizard-welcome.png)
![Volume size](images/screenshots/step-21d-volume-size.png)
![Drive letter F](images/screenshots/step-21e-drive-letter-f.png)
![Format partition](images/screenshots/step-21f-format-partition.png)
![Wizard complete F](images/screenshots/step-21g-wizard-complete-f.png)
![Temp disk formatted as F](images/screenshots/step-21h-temp-disk-formatted-as-f.png)

> [!WARNING]
> **How to tell them apart:** the data disk size matches what you created in Azure (32 GiB → 31.98 GB). The temp disk size matches the VM size spec (D2alds_v6 = 110 GiB local storage). Anything on the temp disk is lost at deallocate (proved in Part 4).

### Step 22 Initialize and format the data disk

**Why this step:** hand 2 of 2. Windows must initialize, partition, format and letter the new disk before File Explorer shows it.

Disk Management (`diskmgmt.msc`, or Server Manager → Tools → Computer Management → Disk Management):

| Wizard page | Value |
|---|---|
| Initialize Disk | **Disk 2** (31.98 GB), **GPT (GUID Partition Table)** |
| Right-click unallocated space | New Simple Volume… |
| Volume size | 32750 MB (all) |
| Drive letter | **G** |
| File system | NTFS |
| Allocation unit size | Default |
| Volume label | **FarmRecords** |
| Perform a quick format | checked |

![Initialize data disk GPT](images/screenshots/step-22a-initialize-data-disk-gpt.png)
![Data disk unallocated](images/screenshots/step-22b-data-disk-unallocated.png)
![New simple volume on data disk](images/screenshots/step-22c-new-simple-volume-data-disk.png)
![Drive letter G](images/screenshots/step-22d-drive-letter-g.png)
![Format NTFS](images/screenshots/step-22e-format-ntfs.png)
![Wizard complete FarmRecords](images/screenshots/step-22f-wizard-complete-farmrecords.png)
![G FarmRecords ready](images/screenshots/step-22g-g-farmrecords-ready.png)

> [!TIP]
> For the volume label you type the name yourself in the Format Partition page; there is no separate pop-up.

---

## Part 4: Temp disk vs data disk test

### Step 23 Plant a test file on each disk

**Why this step:** a file on each disk is the evidence for what deallocate keeps and what it wipes.

| Drive | Disk | File |
|---|---|---|
| F: New Volume | Local NVMe temp disk | `temp-test.txt` |
| G: FarmRecords | Managed data disk (LUN 0) | `farm-records.txt` |

![temp-test on F](images/screenshots/step-23a-temp-test-file-on-f.png)
![farm-records on G](images/screenshots/step-23b-farm-records-file-on-g.png)
![G drive in Explorer](images/screenshots/step-23c-g-drive-explorer.png)

### Step 24 Stop and deallocate then start

**Why this step:** portal **Stop** deallocates, which releases the host. Shutting down inside Windows would keep the host (and keep billing compute).

1. Portal → `vm-farm-win01` → **Stop** → status **Stopped (deallocated)**.
2. **Start** → reconnect with RDP.

![VM stopped deallocated](images/screenshots/step-24a-vm-stopped-deallocated.png)
![Disks after deallocate](images/screenshots/step-24b-disks-after-deallocate.png)

### Step 25 Check what survived

**Why this step:** read the evidence.

| Drive | After restart | Why |
|---|---|---|
| F: + `temp-test.txt` | **Gone**; the 110 GB disk is raw and uninitialized again | Temp disk lives on the host; deallocate released it |
| G: + `farm-records.txt` | **Kept** | Managed disk lives in Azure storage, not on the host |

![This PC F gone](images/screenshots/step-25a-this-pc-f-gone.png)
![Disk Management F gone](images/screenshots/step-25b-disk-management-f-gone.png)

---

## Part 5: Snapshot and restore

### Step 26 Create an incremental snapshot

**Why this step:** a point-in-time backup copy of the data disk, as its own resource.

Portal: `vm-farm-win01` → **Disks** → `vm-farm-win01-data01` → **Create snapshot**.

| Field | Value |
|---|---|
| Resource group | `rg-az104-day5` |
| Name | `snap-data01-day5` |
| Region | (US) East US (fixed to the disk's region) |
| Snapshot type | **Incremental** |
| Source | Disk → `vm-farm-win01-data01` |
| Storage type | Standard HDD (zone-redundant storage), fixed for incremental |
| Encryption | Platform-managed key |
| Networking | Public endpoints (AllowAll) |
| Tags | project/env |

![Create snapshot](images/screenshots/step-26a-create-snapshot-basics.png)
![Snapshot incremental](images/screenshots/step-26b-snapshot-incremental.png)
![Snapshot succeeded](images/screenshots/step-26c-snapshot-succeeded-zrs.png)

Result: Snapshot type Incremental, Storage type **Zone-redundant**, 32 GiB, Provisioning state **Succeeded**.

### Step 27 Create a disk from the snapshot

**Why this step:** a snapshot cannot be attached; it has to become a managed disk first.

Portal: `snap-data01-day5` → **Create disk**.

| Field | Value |
|---|---|
| Disk name | `vm-farm-win01-restore` |
| Availability zone | No infrastructure redundancy required |
| Source type | Snapshot → `snap-data01-day5` |
| Size | 32 GiB |
| Storage type | Standard SSD LRS |
| Encryption | Platform-managed key |
| Enable shared disk | No |
| Network access | AllowAll |

![Create disk from snapshot](images/screenshots/step-27-create-disk-from-snapshot.png)

### Step 28 Attach the restored disk

**Why this step:** put the copy into the same VM to compare it with the original.

Portal: `vm-farm-win01` → **Disks** → **Attach existing disks** → `vm-farm-win01-restore` → LUN **1** → **Apply**.

In Disk Management the new disk shows as **Offline**:

![Restored disk offline](images/screenshots/step-28a-restored-disk-offline.png)
![Explorer before online](images/screenshots/step-28b-explorer-before-online.png)
![G still the original](images/screenshots/step-28c-g-still-original.png)

> [!NOTE]
> **Why Offline:** the copy has the same disk signature as `data01` on the same VM (a signature collision). Windows protects itself by keeping the duplicate offline.

### Step 29 Bring the restored disk online

**Why this step:** bringing it Online writes a new signature and mounts the copy.

Disk Management → right-click the offline disk → **Online**.

| Drive | Disk | File |
|---|---|---|
| D: FarmRecords | Restored copy (LUN 1) | `farm-records.txt` ✔ |
| G: FarmRecords | Original data disk (LUN 0) | `farm-records.txt` ✔ |

![Restored disk online](images/screenshots/step-29a-restored-disk-online.png)
![This PC D and G](images/screenshots/step-29b-this-pc-d-and-g.png)
![D restored file](images/screenshots/step-29c-d-restored-file.png)
![G original file](images/screenshots/step-29d-g-original-file.png)

> [!TIP]
> Rename the copy's label (for example `FarmRecords-restore`) so two drives with the same name can't be confused.

---

## Teardown

**Why this step:** VMs, disks, the snapshot and the Standard public IPs keep billing while they exist.

1. Portal → **Resource groups** → `rg-az104-day5` → **Delete resource group** → type the name → **Delete**.
2. `NetworkWatcherRG` may remain (created automatically, free).

> [!TIP]
> Next build: reuse the same VM for the next day (encryption, extensions, boot diagnostics) before deleting.

---

## Troubleshooting log

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | `0 vCPUs (of 0) remain for the standardDSv5Family` | Default size D2s_v5; DSv5 family quota is 0 | Chose `Standard_D2alds_v6` |
| 2 | B-series blocked; `No deployable options were found for Standard_B2als_v2` | Bsv2 family quota 0; B2s/B2ms not available; Arm B sizes incompatible with Trusted launch | Used D-series v6 (or request a quota increase) |
| 3 | Linux default `D2ls_v5` blocked | DLSv5 family quota 0 | Chose `Standard_D2alds_v6` |
| 4 | Orphaned NIC/public IP risk | "Delete public IP and NIC when VM is deleted" unchecked by default | Ticked it on the Networking tab |
| 5 | "You have set RDP port(s) open to the internet" | Wizard rule source = Any | Source = My IP address |
| 6 | "ESU may be required" on Windows Server 2025 | Generic notice | Ignored (ESU is for 2016 and older) |
| 7 | Browser `ERR_CONNECTION_TIMED_OUT` on the web page | NSG rule on 8080, web server listens on 80 | Rule Service = HTTP (80) |
| 8 | Both VMs have private IP 172.16.0.4 | Linux VM in a second VNet with the same range | Use one VNet; overlapping VNets can't peer |
| 9 | Linux names swapped (VM / username / key) | Fields filled in the wrong boxes | Rebuild with clean names |
| 10 | 110 GB disk formatted as F: instead of the data disk | v6 NVMe temp disk is presented raw | Attached the real 32 GiB disk, formatted G: |
| 11 | F: missing after start | Temp disk wiped on deallocate | Expected; never store data on the temp disk |
| 12 | Restored disk shows Offline | Duplicate disk signature on the same VM | Disk Management → Online |
| 13 | Snapshot storage type can't be changed | Incremental snapshots are fixed to Standard HDD ZRS | Expected |

---

## Service selection cheat sheet

| Need | Choose |
|---|---|
| Cheap lab VM when B-series has no quota | D-series v6 (`D2alds_v6`) |
| Stop paying compute overnight | Portal **Stop** (deallocate) or auto-shutdown |
| Admin access without a public IP | Azure Bastion |
| Production OS disk | Premium SSD |
| Lab / light web OS disk | Standard SSD |
| Tunable high-performance data disk | Premium SSD v2 (data only) |
| Lowest latency data disk | Ultra Disk (data only, zone) |
| Backup copy of one disk now | Incremental snapshot |
| Scheduled backups with retention | Azure Backup |
| Scratch data that can be lost | Temp disk |
| Data that must survive deallocate | Managed data disk |
| Don't pay the Windows license twice | Azure Hybrid Benefit |

---

## Exam clues

| Clue in the question | Answer |
|---|---|
| "Deleted the VM but still paying" | NIC / public IP / disks not deleted with VM |
| "Name longer than 15 characters fails" | Windows computer name limit |
| "Needs zone or availability set" | Must be chosen at creation |
| "Deployment fails on vCPU" | Family or regional quota |
| "Size not in resize list" | Deallocate first |
| "Can't resize to a size without temp disk" | Temp-disk ↔ no-temp-disk not allowed |
| "RDP times out" | NSG rule / source IP / OS firewall |
| "Connection refused" | Service not listening |
| "Attached disk not visible in Explorer" | Initialize in Disk Management |
| "Stopped but still billed" | Shut down from inside OS; use portal Stop |
| "Data lost after maintenance/redeploy" | It was on the temp disk |
| "Attach a snapshot" | Create a disk from it first |
| "Disk can be made smaller?" | No, grow only |
| "OS disk on Ultra or Premium SSD v2" | Not supported |
| "SSH private key lost" | Reset SSH public key from the portal (VM → Reset password) |

---

## Acronyms

| Acronym | Meaning |
|---|---|
| VM | Virtual machine |
| vCPU | Virtual central processing unit |
| RAM | Random access memory |
| NIC | Network interface card |
| VNet | Virtual network |
| NSG | Network security group |
| PIP | Public IP address |
| RDP | Remote Desktop Protocol |
| SSH | Secure Shell |
| HTTP / HTTPS | Hypertext Transfer Protocol (Secure) |
| IIS | Internet Information Services |
| vTPM | Virtual Trusted Platform Module |
| ESU | Extended Security Updates |
| IMDS | Instance Metadata Service |
| SKU | Stock-keeping unit |
| IOPS | Input/output operations per second |
| LRS / ZRS | Locally redundant / zone-redundant storage |
| SSE / PMK | Server-side encryption / platform-managed key |
| NVMe | Non-Volatile Memory Express |
| LUN | Logical Unit Number |
| GPT / MBR | GUID Partition Table / Master Boot Record |
| NTFS | New Technology File System |
| ufw | Uncomplicated Firewall |
| CIDR | Classless Inter-Domain Routing |
| EBS / ENI / VPC | AWS Elastic Block Store / Elastic Network Interface / Virtual Private Cloud |
