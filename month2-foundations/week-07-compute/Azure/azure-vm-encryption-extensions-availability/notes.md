# AZ-104 Day 6: VM Encryption, Extensions and Availability

Course block: Alan Rodrigues AZ-104, lectures 28–42, plus encryption at host and moving VMs.

## Table of contents

- [Big picture](#big-picture)
- [Block A: Protecting the disks](#block-a-protecting-the-disks)
  - [Server-side encryption](#server-side-encryption)
  - [Key Vault for disk encryption](#key-vault-for-disk-encryption)
  - [Disk encryption set](#disk-encryption-set)
  - [Encryption at host](#encryption-at-host)
  - [Azure Disk Encryption](#azure-disk-encryption)
- [Block B: Configuring a VM at boot](#block-b-configuring-a-vm-at-boot)
  - [VM Agent and extensions](#vm-agent-and-extensions)
  - [Custom Script Extension](#custom-script-extension)
  - [Cloud-init and custom data](#cloud-init-and-custom-data)
  - [Boot diagnostics and Serial Console](#boot-diagnostics-and-serial-console)
- [Block C: Surviving failures](#block-c-surviving-failures)
  - [Availability sets](#availability-sets)
  - [Availability zones](#availability-zones)
  - [SLA numbers](#sla-numbers)
  - [Moving VMs](#moving-vms)
- [How the blocks connect](#how-the-blocks-connect)
- [Hands-on lab](#hands-on-lab)
  - [Step 1: Register encryption at host](#step-1-register-encryption-at-host)
  - [Step 2: Resource group](#step-2-resource-group)
  - [Step 3: Key Vault](#step-3-key-vault)
  - [Step 4: Crypto Officer role for yourself](#step-4-crypto-officer-role-for-yourself)
  - [Step 5: Create the key](#step-5-create-the-key)
  - [Step 6: Disk encryption set](#step-6-disk-encryption-set)
  - [Step 7: Grant the DES identity access](#step-7-grant-the-des-identity-access)
  - [Step 8: Create the VM](#step-8-create-the-vm)
  - [Step 9: Prove cloud-init worked](#step-9-prove-cloud-init-worked)
  - [Step 10: Confirm SSE with CMK](#step-10-confirm-sse-with-cmk)
  - [Step 11: Enable encryption at host on the existing VM](#step-11-enable-encryption-at-host-on-the-existing-vm)
  - [Step 12: Key off and on test](#step-12-key-off-and-on-test)
  - [Step 13: Write the CSE script](#step-13-write-the-cse-script)
  - [Step 14: Storage account](#step-14-storage-account)
  - [Step 15: Private container](#step-15-private-container)
  - [Step 16: Upload the script](#step-16-upload-the-script)
  - [Step 17: Add the Custom Script Extension](#step-17-add-the-custom-script-extension)
  - [Step 18: Boot diagnostics](#step-18-boot-diagnostics)
  - [Step 19: Teardown](#step-19-teardown)
- [Troubleshooting log](#troubleshooting-log)
- [Service selection cheat sheet](#service-selection-cheat-sheet)
- [Acronyms](#acronyms)

---

## Big picture

![Day 6 overview](images/diagrams/day6-overview.svg)

Day 5 built the VM. Day 6 answers three follow-up questions: who can read its disks (Block A), how it sets itself up without anyone logging in (Block B), and how it keeps running when hardware or a datacenter fails (Block C).

| Azure | Closest AWS equivalent |
|---|---|
| Managed disk | EBS volume |
| Server-side encryption, platform-managed key | EBS encryption with the `aws/ebs` key, but always on |
| Server-side encryption, customer-managed key | EBS encrypted with your own KMS key |
| Key Vault | KMS plus Secrets Manager |
| Disk encryption set | Choosing your KMS key for EBS, as a separate resource |
| Managed identity plus role | IAM role plus KMS key policy grant |
| Temp disk | Instance store |
| Encryption at host | Nitro host encrypting instance store and EBS traffic |
| Custom data plus cloud-init | EC2 user data |
| Azure VM Agent | SSM Agent |
| Custom Script Extension | SSM Run Command |
| Boot diagnostics / Serial Console | EC2 Get system log / Get instance screenshot / EC2 Serial Console |
| Availability set | EC2 spread placement group |
| Availability zones | Availability Zones |

---

## Block A: Protecting the disks

![Disk encryption layers](images/diagrams/disk-encryption-layers.svg)

A VM disk in Azure is a managed disk: a file stored on Azure's storage clusters. Encryption answers one question: if someone got hold of that file, could they read it? Each option protects a different layer, so they are layers of protection, not competing products.

### Server-side encryption

SSE (Server-Side Encryption) uses AES-256. It covers managed disks, snapshots and images, is always on, cannot be turned off, and costs nothing. The real decision is the key: a PMK (Platform-Managed Key) held by Azure, or a CMK (Customer-Managed Key) held by you in Key Vault. Choosing a CMK does not turn encryption on, because it was already on; it only changes who controls the key.

Azure uses envelope encryption. Data is encrypted with a DEK (Data Encryption Key), and with a CMK the DEK is wrapped by your KEK (Key Encryption Key) in Key Vault. Disable or delete the key and Azure cannot unwrap the DEK: the disk becomes unreadable and the VM will not start.

> [!IMPORTANT]
> SSE does not cover the temp disk or the host cache. Those live on the host server, not the storage cluster. Encryption at host closes that gap.

### Key Vault for disk encryption

Key Vault must have soft delete and purge protection enabled before a disk encryption set can use it. Soft delete keeps a deleted key recoverable for the retention period, and purge protection stops anyone, even an admin, from destroying it during that period. The vault must be in the same region as the disks. New vaults default to the Azure RBAC permission model. Standard tier holds software-protected keys; Premium adds HSM-backed keys.

With RBAC, managing the vault (control plane, e.g. Owner) and using keys inside it (data plane) are separate. An Owner still needs a data-plane role such as Key Vault Crypto Officer to create keys, much like an AWS admin who is not named in a KMS key policy.

### Disk encryption set

A DES (Disk Encryption Set) links a Key Vault key to managed disks. It gets a system-assigned managed identity, which must be granted the Key Vault Crypto Service Encryption User role on the vault. Forgetting this grant is the classic error: the DES exists but disks cannot use it. A DES can rotate keys automatically when a new key version is created. Switching an existing disk from PMK to CMK requires the VM to be deallocated. A DES also offers double encryption at rest (platform key plus customer key).

### Encryption at host

Encryption at host works like AWS Nitro: the host server encrypts the temp disk, the host cache and data flowing to storage. It is the recommended option for new VMs, uses no VM CPU, and works with PMK or CMK. The feature `Microsoft.Compute/EncryptionAtHost` must be registered once per subscription. Enabling it on an existing VM requires deallocation.

### Azure Disk Encryption

ADE (Azure Disk Encryption) encrypts inside the guest OS with BitLocker (Windows) or dm-crypt (Linux). It runs as a VM extension, uses VM CPU, needs a Key Vault in the same region and subscription with the "Azure Disk Encryption for volume encryption" access setting, and cannot be combined with encryption at host or SSE+CMK on the same VM. ADE is scheduled for retirement on 15 September 2028, and there is no in-place migration to encryption at host (new disks and a new VM are required).

---

## Block B: Configuring a VM at boot

![Boot configuration](images/diagrams/boot-configuration.svg)

Setting up a server by hand works for one VM. Block B makes the VM set itself up, each tool at a different moment.

### VM Agent and extensions

The Azure VM Agent is installed by default in marketplace images and is the doorway Azure uses to run things inside the VM. Every extension (Custom Script Extension, ADE and others) runs through it. If the agent is missing or unhealthy, extensions fail.

### Custom Script Extension

CSE (Custom Script Extension) downloads a script from a storage blob or public URL and runs it as SYSTEM (Windows) or root (Linux), during creation or any time later.

| Fact | Why it matters |
|---|---|
| The VM downloads the script itself | A VM with no outbound path (private subnet, no NAT Gateway) cannot fetch it; the failure is network, not script |
| Settings vs protected settings | Protected settings are encrypted, for storage keys and passwords |
| 90-minute limit | Long scripts fail |
| One CSE per VM | Update the existing extension to run a new script |
| Do not reboot inside the script | The agent loses the result; Windows can reboot-loop |
| Logs | Linux: `/var/lib/waagent/custom-script/`, `/var/log/azure/`; Windows: `C:\WindowsAzure\Logs\Plugins\` |

### Cloud-init and custom data

Custom data is EC2 user data for Azure. A `#cloud-config` YAML or `#!/bin/bash` script (up to 64 KB) is pasted at creation, and cloud-init runs it once on first boot. Editing custom data later does not re-run it. On Windows, custom data is only dropped on disk as a file, so Windows setup uses CSE. Custom data is not secret. Azure delivers it on a small virtual CD-ROM (`/dev/sr0`). Log: `/var/log/cloud-init-output.log`.

> [!NOTE]
> Azure's separate "User data" field is not what cloud-init uses. Use Custom data.

### Boot diagnostics and Serial Console

Boot diagnostics is on by default in the portal, using a managed storage account. It captures a console screenshot and the serial log, and it is required for Serial Console, a text console that works even when SSH or RDP cannot connect.

---

## Block C: Surviving failures

![Availability set vs zones](images/diagrams/availability-set-vs-zones.svg)

A single VM is a single point of failure. Run two or more VMs that do not share the same weak point.

### Availability sets

An availability set keeps VMs in one datacenter but spreads them across fault domains (racks sharing power and network switch, up to 3) and update domains (groups rebooted together during planned host maintenance, up to 20, default 5). Placement is round-robin, so with 5 update domains the sixth VM shares UD0 with the first. The set is free, should use the Aligned SKU for managed disks, and must be chosen at VM creation; an existing VM cannot be added later.

### Availability zones

Each zone is a separate datacenter with independent power, cooling and network. Zone numbers are logical per subscription, like `us-east-1a` mapping differently per AWS account. Resources in front of zonal VMs must be zone-ready (Standard public IP, Standard load balancer). A VM uses an availability set or a zone, never both, and protection only applies with two or more VMs.

### SLA numbers

| Setup | SLA |
|---|---|
| Single VM, Premium SSD or Ultra disks | 99.9% |
| 2+ VMs in an availability set | 99.95% |
| 2+ VMs across 2+ availability zones | 99.99% |

### Moving VMs

| Move | How |
|---|---|
| Another resource group or subscription | Portal Move. VM keeps running, same region. Move NIC, disks and public IP together. Resource ID changes |
| Another region | Azure Resource Mover or Azure Site Recovery |
| Into a zone or availability set | Effectively a rebuild; placement is chosen at creation |

---

## How the blocks connect

- Day 5's VM already had SSE with a platform key on its disks.
- The Key Vault plus RBAC plus managed identity pattern is the same one used for Application Gateway TLS certificates.
- ADE is an extension, so it depends on the VM Agent like CSE does.
- CSE and cloud-init need outbound access, which links to the NAT Gateway / default outbound access lab.
- Two VMs behind a load balancer are only highly available when spread across fault domains or zones.
- Scale sets (Day 7) combine zones or fault domains, boot-time setup and automatic scaling.
- Azure Backup of CMK disks needs Key Vault access, and Site Recovery covers region failure (Day 12).

---

## Hands-on lab

![Lab overview](images/diagrams/lab-overview.svg)

**What we built:** one Ubuntu VM in Zone 1 whose OS disk is encrypted with the farm's own key (Key Vault → key → disk encryption set), with encryption at host covering temp disk and cache, nginx installed by cloud-init, the page later updated by a Custom Script Extension, and boot diagnostics recording each boot.

**What we proved:**

| # | Proof | Result |
|---|---|---|
| 1 | Cloud-init builds the page with nobody logging in | Page loaded on first boot |
| 2 | Disk uses the farm's key, plus encryption at host | `SSE with CMK`, `encryptionAtHost = true` |
| 3 | Disabled key → VM cannot start; re-enabled → recovers | Status Failed, then Running, page back |
| 4 | CSE changes a running VM | Harvest-week line added |
| 5 | Boot diagnostics shows the boot | Serial log: cloud-init finished, up 35 seconds |

Region: East US. Size: Standard_D2alds_v6 (about $0.095/hr). Total cost for the lab: well under $1.

### Step 1: Register encryption at host

**Why this step:** encryption at host is off at the subscription level until registered once. Without it, the VM wizard greys out the checkbox.

The portal's Preview features list did not show `EncryptionAtHost` (it matches display names with spaces, and this feature is hidden), so registration was done in Cloud Shell.

![Preview features search](images/screenshots/step-01-preview-features-search.png)

```bash
az account show --query name -o tsv          # confirm the subscription FIRST
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az provider register -n Microsoft.Compute --wait
```

> [!WARNING]
> Feature registration is per subscription. Cloud Shell was pointed at a different subscription, so the first registration landed in the wrong place. See [Step 11](#step-11-enable-encryption-at-host-on-the-existing-vm) for the error and fix.

### Step 2: Resource group

**Why this step:** one container for everything, so teardown is one delete. Its region must have availability zones and match the vault, DES and VM.

| Field | Value |
|---|---|
| Resource group | `farm-lab-day6-rg` |
| Region | East US |
| Tags | `project = day6-lab`, `env = dev` |

### Step 3: Key Vault

**Why this step:** the vault holds the farm's key (the KEK). Everything else in the chain points at it.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farm-lab-day6-kv-472` (globally unique) |
| Basics | Region / tier | East US / Standard |
| Basics | Days to retain deleted vaults | 7 |
| Basics | Purge protection | Enabled (required for disk encryption, cannot be turned off) |
| Access configuration | Permission model | Azure role-based access control |
| Access configuration | VMs for deployment / ARM templates / Azure Disk Encryption | All unchecked (we use a DES, not ADE) |
| Networking | Public access | Enabled, all networks (lab only) |
| Tags | | `project`, `env` |

> [!TIP]
> In production with "Selected networks", tick "Allow trusted Microsoft services to bypass this firewall" or the DES cannot reach the key.

![Key Vault review](images/screenshots/step-03-key-vault-review.png)

### Step 4: Crypto Officer role for yourself

**Why this step:** with RBAC, subscription Owner covers the vault itself but not creating keys inside it (data plane). Key Vault Crypto Officer at vault scope allows creating, rotating and disabling keys.

Portal: vault → Access control (IAM) → Add role assignment → Key Vault Crypto Officer → your account → Review + assign. The account shows as Guest because it signed up with a personal email (external identity, `#EXT#`); roles work the same.

![Vault IAM with Crypto Officer](images/screenshots/step-04-vault-iam-crypto-officer.png)

> [!NOTE]
> Owner shows scope "Subscription (Inherited)"; Crypto Officer shows "This resource". Least privilege in practice. New role assignments can take up to 5 minutes to apply.

### Step 5: Create the key

**Why this step:** this is the KEK every encrypted disk will depend on.

| Field | Value |
|---|---|
| Options | Generate |
| Name | `farm-lab-day6-disk-key` |
| Key type / size | RSA / 2048 |
| Activation / expiration | Unset (an expired key would lock the disk) |
| Enabled | Yes |
| Rotation policy | Not configured |

### Step 6: Disk encryption set

**Why this step:** disks point at a DES, and the DES points at the key. Change the key once in the DES and every disk follows.

| Field | Value |
|---|---|
| Name | `farm-lab-day6-des` |
| Region | East US |
| Encryption type | Encryption at-rest with a customer-managed key |
| Encryption key | Select Azure key vault and key → `farm-lab-day6-kv-472` / `farm-lab-day6-disk-key` |
| User-assigned identity | Empty (system-assigned identity is created) |
| Auto key rotation | Enabled |

![DES review](images/screenshots/step-06-des-review.png)

### Step 7: Grant the DES identity access

**Why this step:** the DES identity must unwrap the disk key on every read and write. Until it has a role on the vault, no disk can use the DES.

After creation the DES shows a red banner. Clicking its arrow assigns **Key Vault Crypto Service Encryption User** to the DES managed identity.

![DES permission banner](images/screenshots/step-07-des-permission-banner.png)

Verify on the vault: three assignments, the third being the DES with type Managed identity.

![Vault IAM with three roles](images/screenshots/step-07-vault-iam-three-roles.png)

### Step 8: Create the VM

**Why this step:** the VM brings Blocks A, B and C together: Zone 1, CMK disk, cloud-init, boot diagnostics.

**Basics**

| Field | Value |
|---|---|
| Name | `farm-lab-day6-vm1` |
| Region | East US |
| Availability options | Availability zone, Zone 1 only |
| Security type | Trusted launch |
| Image | Ubuntu Server 24.04 LTS x64 Gen2 |
| Size | Standard_D2alds_v6 |
| Authentication | Password, user `farmadmin` (for Serial Console) |
| Inbound ports | HTTP (80) only, no SSH |

> [!WARNING]
> Standard_B2ats_v2 failed with "Insufficient quota - family limit" (0 vCPUs allowed for that family). D2alds_v6 had quota and, unlike B2ats_v2, has a local temp disk for encryption at host to protect. The $70/month estimate is for running 24/7; the lab cost cents.

![VM size quota error](images/screenshots/error-01-vm-size-quota.png)

**Disks**

| Field | Value |
|---|---|
| Encryption at host | Greyed out at this point (see error below), enabled in Step 11 |
| OS disk type | Standard SSD LRS |
| Delete with VM | Checked |
| Key management | Customer-managed key → `farm-lab-day6-des` |
| Data disks | None |

![Encryption at host not registered](images/screenshots/error-02-encryption-at-host-not-registered.png)

**Networking:** new VNet (`10.0.0.0/24` subnet), new Standard public IP (zonal), Basic NIC NSG with HTTP only, delete IP and NIC with VM. The public IP also gives cloud-init its outbound path for `apt`.

**Management:** auto-shutdown on (safety net), backup and Site Recovery off, identity off, patching Image default.

**Monitoring:** boot diagnostics with managed storage account; alerts, OS guest diagnostics and health monitoring off.

**Advanced:** no extensions yet, User data unchecked, Custom data:

```yaml
#cloud-config
package_update: true
packages:
  - nginx
write_files:
  - path: /var/www/html/index.html
    content: |
      <h1>Farm order page</h1>
      <p>Built by cloud-init on first boot.</p>
runcmd:
  - systemctl enable --now nginx
  - echo "<p>Server - $(hostname)</p>" >> /var/www/html/index.html
```

![VM review](images/screenshots/step-08-vm-review-basics.png)

> [!NOTE]
> The review page did not list the disk encryption set. The Disks tab confirmed "Customer-managed key: farm-lab-day6-des" before Create.

### Step 9: Prove cloud-init worked

**Why this step:** nobody logged in and port 22 was closed, so a working page proves cloud-init did everything on first boot.

Open `http://<public-ip>`.

![Cloud-init page](images/screenshots/step-09-cloud-init-page.png)

### Step 10: Confirm SSE with CMK

**Why this step:** the page says nothing about encryption; the disk itself must show the farm's key.

VM → Disks: Encryption column shows **SSE with CMK**. Host caching Read/write is on the host, which SSE does not cover.

![OS disk SSE with CMK](images/screenshots/step-10-os-disk-sse-cmk.png)

### Step 11: Enable encryption at host on the existing VM

**Why this step:** close the temp disk and cache gap, and prove that this change requires deallocation.

1. VM Overview → Stop → status **Stopped (deallocated)**.
2. VM → Disks → Additional settings → Encryption at host **Yes** → Save.

![Encryption at host setting](images/screenshots/step-11-encryption-at-host-setting.png)

The same page confirms three read points: ADE retirement banner, ADE needs a running VM, ADE cannot be combined with encryption at host.

**Error on first save:**

> The property 'securityProfile.encryptionAtHost' is not valid because the 'Microsoft.Compute/EncryptionAtHost' feature is not enabled for this subscription.

![Feature not enabled error](images/screenshots/error-03-feature-not-enabled-wrong-subscription.png)

**Cause:** Cloud Shell's current subscription was a different subscription, so Step 1 registered the feature there.

**Fix:**

```bash
az account show --query "{name:name, state:state}" -o table
az account set --subscription "<lab subscription name>"
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az provider register -n Microsoft.Compute --wait
```

Save again → success → Start the VM → verify:

```bash
az vm show -g farm-lab-day6-rg -n farm-lab-day6-vm1 --query "securityProfile.encryptionAtHost" -o tsv
# true
```

### Step 12: Key off and on test

![CMK key test](images/diagrams/cmk-key-test.svg)

**Why this step:** proves that whoever holds the key controls the data.

1. Deallocate the VM.
2. Vault → Keys → `farm-lab-day6-disk-key` → current version → Enabled **No** → Save.
3. Start the VM → **Failed to start**:

> The key vault key '.../farm-lab-day6-disk-key/&lt;version&gt;' used for disk encryption set 'farm-lab-day6-des' must be enabled.

![Key disabled, start failed](images/screenshots/step-12-key-disabled-start-failed.png)

4. Re-enable the key version → Start the VM (a Failed VM does not recover by itself; Start re-checks the key) → Running → page loads again.

![Page recovered](images/screenshots/step-12-page-recovered.png)

> [!IMPORTANT]
> Recovery was possible only because the key was disabled, not destroyed. Soft delete and purge protection guarantee that.

### Step 13: Write the CSE script

**Why this step:** cloud-init will not run again; a running VM needs a new banner.

`update-page.sh`:

```bash
#!/bin/bash
echo "<p><strong>Harvest week:</strong> fresh eggs in stock. Updated by Custom Script Extension on $(date).</p>" >> /var/www/html/index.html
```

`>>` appends; `>` would overwrite the page.

### Step 14: Storage account

**Why this step:** the VM Agent downloads the script from a blob, like keeping SSM scripts in S3.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farmlabday6st472` |
| Basics | Region / service / performance / redundancy | East US / Blob / Standard / LRS |
| Advanced | Hierarchical namespace, SFTP, NFS, cross-tenant replication | Off |
| Advanced | Access tier | Hot |
| Networking | Public network access | Enabled from all networks |
| Data protection | All soft delete, versioning, change feed, immutability | Off (lab file) |
| Security | Secure transfer | Enabled |
| Security | Anonymous access on containers | Disabled |
| Security | Storage account key access | **Enabled** (portal CSE uses the key) |
| Security | Minimum TLS | 1.2 |
| Security | Defender for Storage | Off |
| Encryption | Type | Microsoft-managed keys |
| Encryption | Infrastructure encryption | Off (double encryption, creation-time only) |

> [!NOTE]
> The new storage wizard moved secure transfer, anonymous access, key access and TLS to a separate Security tab.

### Step 15: Private container

**Why this step:** the script stays private; the VM proves it has credentials when it downloads.

Containers → Add container → name `script`, anonymous access Private.

### Step 16: Upload the script

Container → Upload → `update-page.sh`.

![Blob uploaded](images/screenshots/step-16-blob-uploaded.png)

### Step 17: Add the Custom Script Extension

**Why this step:** SSM Run Command, the Azure way, on a running VM.

VM (Running) → Extensions + applications → Add → **Custom Script For Linux** (Microsoft Corp.) → browse to `script/update-page.sh` → Command.

> [!WARNING]
> The Command field kept the placeholder `sh script.sh`. Caught on the review page before Create; it would have failed with "No such file or directory".

![Wrong command caught](images/screenshots/error-04-cse-wrong-command.png)

Fixed command: `bash update-page.sh`

![CSE review](images/screenshots/step-17-cse-review.png)

Result: a new line appears below the cloud-init lines (time in UTC, the VM default).

![Page updated by CSE](images/screenshots/step-17-cse-page-updated.png)

### Step 18: Boot diagnostics

**Why this step:** when a VM cannot boot, SSH is useless; the serial log shows what happened.

VM → Help → Boot diagnostics → Serial log → search `finished at`:

```text
cloud-init[1027]: Cloud-init v. 26.2-0ubuntu1~24.04.3 finished at Sun, 20 Dec 2026 22:32:42 +0000. Datasource DataSourceAzure [seed=/dev/sr0].  Up 35.02 seconds
```

`seed=/dev/sr0` shows custom data arrives on a virtual CD-ROM; setup finished 35 seconds after power-on.

### Step 19: Teardown

Delete resource group `farm-lab-day6-rg` (removes VM, disk, NIC, IP, NSG, VNet, storage account, DES, vault).

```bash
az group exists -n farm-lab-day6-rg
# false
az keyvault list-deleted --query "[].{name:name, purgeDate:properties.scheduledPurgeDate}" -o table
# farm-lab-day6-kv-472  2026-12-27T23:44:52+00:00
```

> [!NOTE]
> The vault stays soft-deleted for 7 days (purge protection blocks early purge). It costs nothing; its name is reserved until the purge date. The EncryptionAtHost feature registration stays on the subscription (free).

---

## Troubleshooting log

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | `EncryptionAtHost` not found in Preview features | Feature hidden from the list; search matches display name | Register with Azure CLI |
| 2 | B2ats_v2 "Insufficient quota - family limit" | 0 vCPU quota for that family | Use Standard_D2alds_v6 (quota available, has a temp disk) |
| 3 | Encryption at host greyed out in VM wizard | Feature not registered on the lab subscription (wizard checks at load) | Create VM without it; enable later after deallocating |
| 4 | Save failed: feature not enabled for this subscription | Cloud Shell was on a different subscription during Step 1 | `az account set` to lab subscription, register feature, `az provider register --wait`, save again |
| 5 | DES red banner: must grant permissions | DES managed identity had no role on the vault | Banner arrow → Key Vault Crypto Service Encryption User |
| 6 | Review page did not show the DES | Wizard review omits the line | Confirmed on Disks tab before Create |
| 7 | Start failed: key must be enabled (expected) | Key version disabled | Re-enable key, then Start (Failed status does not clear by itself) |
| 8 | CSE command `sh script.sh` | Portal placeholder left in place | Changed to `bash update-page.sh` before Create |

---

## Service selection cheat sheet

| Need | Choose |
|---|---|
| Encrypt temp disk and cache | Encryption at host |
| Company controls and rotates its own key | CMK in Key Vault via disk encryption set |
| Two layers of encryption at rest | DES double encryption type |
| Encryption inside the guest OS (BitLocker) | ADE (retiring 2028) |
| Configure Linux on first boot | Custom data + cloud-init |
| Configure an existing VM or a Windows VM | Custom Script Extension |
| VM will not boot, cannot connect | Boot diagnostics → Serial Console |
| Rack or maintenance protection in one datacenter | Availability set (99.95%) |
| Datacenter failure protection | Availability zones (99.99%) |
| Move VM to another region | Azure Resource Mover or Site Recovery |

---

## Acronyms

| Acronym | Meaning |
|---|---|
| ADE | Azure Disk Encryption |
| AES | Advanced Encryption Standard |
| CMK | Customer-Managed Key |
| CSE | Custom Script Extension |
| DEK | Data Encryption Key |
| DES | Disk Encryption Set |
| FD | Fault Domain |
| HSM | Hardware Security Module |
| IAM | Identity and Access Management |
| KEK | Key Encryption Key |
| LRS | Locally Redundant Storage |
| MMK | Microsoft-Managed Key |
| NIC | Network Interface Card |
| NSG | Network Security Group |
| PMK | Platform-Managed Key |
| RBAC | Role-Based Access Control |
| SLA | Service Level Agreement |
| SSE | Server-Side Encryption |
| UD | Update Domain |
| vTPM | virtual Trusted Platform Module |
