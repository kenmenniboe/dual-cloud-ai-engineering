# Azure Storage Accounts and Access: Reference Notes

AZ-104 domain: **Implement and manage storage**. These notes cover storage accounts, the Blob service, every way to authorize access (Entra ID, access keys, SAS, stored access policies), and how data is protected (immutability, redundancy, encryption, firewall). A hands-on lab built in the Azure portal follows the concepts.

---

## Table of contents

- [The big picture](#the-big-picture)
- [Current status to know](#current-status-to-know)
- **Concepts**
  - [Module 1 Storage accounts and their types](#module-1-storage-accounts-and-their-types)
  - [Module 2 Creating an account tab by tab](#module-2-creating-an-account-tab-by-tab)
  - [Module 3 The Blob service](#module-3-the-blob-service)
  - [Module 4 Authorization techniques](#module-4-authorization-techniques)
  - [Module 5 Access keys and Storage Explorer](#module-5-access-keys-and-storage-explorer)
  - [Module 6 Shared access signatures](#module-6-shared-access-signatures)
  - [Module 7 Stored access policies](#module-7-stored-access-policies)
  - [Module 8 Immutable Blob Storage](#module-8-immutable-blob-storage)
  - [Module 9 Data redundancy](#module-9-data-redundancy)
  - [Module 10 Storage encryption](#module-10-storage-encryption)
  - [Module 11 Storage firewall and network rules](#module-11-storage-firewall-and-network-rules)
- **Hands-on**
  - [Lab overview](#lab-overview)
  - [Phase 1 Build](#phase-1-build)
    - [Step 1 Create the resource group](#step-1-create-the-resource-group)
    - [Step 2 Storage account Basics tab](#step-2-storage-account-basics-tab)
    - [Step 3 Advanced tab](#step-3-advanced-tab)
    - [Step 4 Networking tab](#step-4-networking-tab)
    - [Step 5 Data protection tab](#step-5-data-protection-tab)
    - [Step 6 Security tab](#step-6-security-tab)
    - [Step 7 Encryption tab](#step-7-encryption-tab)
    - [Step 8 Tags and Review](#step-8-tags-and-review)
    - [Step 9 Endpoints tour](#step-9-endpoints-tour)
    - [Step 10 Create the container](#step-10-create-the-container)
    - [Step 11 Upload a blob into a virtual folder](#step-11-upload-a-blob-into-a-virtual-folder)
  - [Phase 2 Who are you](#phase-2-who-are-you)
    - [Step 12 Anonymous request](#step-12-anonymous-request)
    - [Step 13 Access keys](#step-13-access-keys)
    - [Step 14 Storage Explorer with the access key](#step-14-storage-explorer-with-the-access-key)
    - [Step 15 Entra ID as Owner without a data role](#step-15-entra-id-as-owner-without-a-data-role)
    - [Step 16 Assign Storage Blob Data Reader](#step-16-assign-storage-blob-data-reader)
    - [Step 17 Portal key fallback](#step-17-portal-key-fallback)
  - [Phase 3 SAS tokens](#phase-3-sas-tokens)
    - [Step 18 Blob-level SAS](#step-18-blob-level-sas)
    - [Step 19 Tamper test](#step-19-tamper-test)
    - [Step 20 Container-level SAS](#step-20-container-level-sas)
    - [Step 21 Account SAS](#step-21-account-sas)
    - [Step 22 User delegation SAS](#step-22-user-delegation-sas)
  - [Phase 4 Revoke](#phase-4-revoke)
    - [Step 23 Create a stored access policy](#step-23-create-a-stored-access-policy)
    - [Step 24 SAS linked to the policy](#step-24-sas-linked-to-the-policy)
    - [Step 25 Delete the policy and retest](#step-25-delete-the-policy-and-retest)
  - [Phase 5 Protect](#phase-5-protect)
    - [Step 26 Legal hold](#step-26-legal-hold)
    - [Step 27 Delete with the access key](#step-27-delete-with-the-access-key)
    - [Step 28 Firewall on selected networks](#step-28-firewall-on-selected-networks)
    - [Step 29 Test from a blocked network](#step-29-test-from-a-blocked-network)
    - [Step 30 Allow the client IP](#step-30-allow-the-client-ip)
  - [Phase 6 Teardown](#phase-6-teardown)
- [Troubleshooting log](#troubleshooting-log)
- [Blob REST URL patterns](#blob-rest-url-patterns)
- [Selection cheat sheet](#selection-cheat-sheet)
- [Acronyms](#acronyms)

---

## The big picture

![Big picture](images/diagrams/00-big-picture.svg)

Every request to Azure Storage passes through layers in order. The **storage firewall** checks where the request comes from. **Authorization** checks who is asking (Entra ID with a data role, a SAS, or an access key). For writes and deletes, any **immutability** policy is checked. Only then does Storage **decrypt** the data with its SSE key. Underneath it all, **redundancy** keeps several copies so hardware or regional failures don't lose data.

Each layer protects against a different failure:

| Failure | Layer that stops it |
|---|---|
| Leaked SAS used from an unknown network | Firewall |
| Trusted network, no valid credentials | Authorization |
| Administrator (or attacker with the key) tries to delete records | Immutability |
| Stolen physical disk | Encryption |
| Datacenter or region outage | Redundancy |

## Current status to know

> [!IMPORTANT]
> - **GPv1 and legacy BlobStorage accounts are retired.** New GPv1 accounts were blocked in 2026; the final retirement was October 13, 2026, and remaining accounts were moved to GPv2. The GPv1 → GPv2 upgrade is one-way with no downtime.
> - **TLS 1.2 is the minimum** for Azure Storage (since February 2026).
> - New accounts **block anonymous access and cross-tenant replication** by default. Shared Key is still **enabled** by default; Microsoft recommends disabling it.
> - **User delegation SAS** is generally available for Blob, and since January 2026 also for **Files, Queues and Tables**. Older exam material may still say "Blob only."
> - **User-bound user delegation SAS** (public preview, 2026) ties a SAS to one Entra identity, so a forwarded link is useless to anyone else.
> - The portal's **"Preferred storage type"** field is labeled **"Primary service"** in the current wizard, and a new optional **"Primary workload"** field pre-fills recommended settings.

---

## Module 1 Storage accounts and their types

![Storage account anatomy](images/diagrams/m1-account-anatomy.svg)

A **storage account** is a named container created once, inside which four data services live. Every piece of data sits inside one of those services, inside one storage account. Region, performance tier, redundancy, encryption and network rules are set **on the account**, so all four services inherit them. Two workloads that need different redundancy or network rules belong in **two accounts**.

**Naming:** globally unique, **3–24 characters, lowercase letters and numbers only** (no hyphens). The name becomes part of every endpoint: `https://<account>.blob.core.windows.net`, `.file.`, `.queue.`, `.table.`, plus `.dfs.` (Data Lake Storage Gen2) and `.web.` (static website) when those features are on.

| Service | What it stores | Notes |
|---|---|---|
| Blob | Unstructured objects in containers | Closest to Amazon S3 (container ≈ bucket) |
| Azure Files | SMB and NFS file shares | Mounted like a network drive |
| Queue | Small messages between app components | Decoupling |
| Table | NoSQL key-value rows | Simple structured data |

> [!NOTE]
> VM **managed disks don't live in a storage account**. They are a separate resource type.

| Account type | Hardware | Services | Redundancy |
|---|---|---|---|
| **Standard GPv2** (default) | HDD | All four, Hot/Cool/Cold/Archive tiers | All options |
| Premium block blobs | SSD | Block and append blobs, high transaction rates | LRS, ZRS |
| Premium file shares | SSD | Azure Files (only kind supporting NFS shares) | LRS, ZRS |
| Premium page blobs | SSD | Page blobs, random read/write | LRS only |

**Limits:** 250 accounts per region per subscription by default (raisable to 500); 5 PiB per Standard account by default.

**Menniboe Farm:** pond photos go to Blob, the office's feed spreadsheets to a Files share, weighing-station messages to a Queue, and egg counts to a Table, all in one account. Payroll, which must stay private, gets its **own** account rather than tightening the shared one.

## Module 2 Creating an account tab by tab

![Wizard tabs](images/diagrams/m2-wizard-tabs.svg)

Three settings are **permanent** after creation: **name, region, performance**. Infrastructure encryption is a fourth (chosen at creation only). Everything else can be changed later from the account's blades.

| Tab | Key settings |
|---|---|
| Basics | Subscription, resource group, name, region, **Primary service** (shapes setup only, doesn't restrict), **Primary workload** (optional preset), performance, redundancy (+ read access checkbox for RA-, + optional paid Geo priority replication) |
| Advanced | Hierarchical namespace (Data Lake Gen2), SFTP, NFS v3, cross-tenant replication (off by default), default access tier (Hot), Azure Files options (large file shares, managed identity for SMB, encryption in transit for SMB) |
| Networking | Public network access (Enable / Disable / Secured by perimeter), scope (all networks or selected networks), private endpoint, network routing (Microsoft routing default), IPv4/IPv6 |
| Data protection | Point-in-time restore, soft delete (blobs, containers, classic file shares), versioning, change feed, version-level immutability support |
| Security | Require secure transfer (HTTPS), allow anonymous access on containers, **enable storage account key access**, default to Entra authorization in the portal, minimum TLS 1.2, permitted scope for copy operations, Defender for Storage |
| Encryption | Microsoft-managed vs customer-managed keys, CMK coverage (blobs and files only, or all service types, **creation only**), infrastructure encryption (**creation only**) |
| Tags | Name/value pairs; resource group tags don't flow down automatically |
| Review + create | Validation, then deploy |

## Module 3 The Blob service

![Blob hierarchy](images/diagrams/m3-blob-hierarchy.svg)

Structure is three levels: **account → container → blob**. In a normal account, folders don't exist: uploading `pond1/2026-12-04.jpg` creates one blob whose **name contains a slash**, and the portal draws a **virtual folder** called `pond1`. Real folders exist only with hierarchical namespace.

| Blob type | Use | Max size |
|---|---|---|
| **Block** | Documents, images, video, backups (the default) | ~190 TiB |
| **Append** | Logs that only grow; existing content can't be changed | ~195 GiB |
| **Page** | 512-byte pages, random read/write; VHD disk files | 8 TiB |

**Naming:** containers are 3–63 characters, lowercase letters, numbers and hyphens (no double hyphens). Blob names can be up to 1,024 characters, mixed case.

**Content type** (for example `image/jpeg`) tells a browser to display a file instead of downloading it.

**Anonymous access** has two switches. The container level is **Private** (default), **Blob** (read by exact URL) or **Container** (read and list). The **account-level** switch "Allow enabling anonymous access on individual containers" **overrides** containers: when it's off, every container is effectively private.

| Error with no credentials | Which switch blocked it |
|---|---|
| `PublicAccessNotPermitted` | The **account-level** switch is off (checked first) |
| `ResourceNotFound` | Account switch on, but the container is Private (Azure hides that the blob exists) |

## Module 4 Authorization techniques

![Control vs data plane](images/diagrams/m4-control-vs-data-plane.svg)

The **control plane** (`management.azure.com`) manages the account: create, configure, firewall, redundancy, delete, and **list keys**. It uses Azure RBAC roles such as Owner, Contributor and Reader. The **data plane** (`<account>.blob.core.windows.net`) works with the contents and has four ways in:

| Method | How it works | Notes |
|---|---|---|
| **Entra ID + data role** | Token for an identity; Azure checks for a data role at the right scope | Recommended; every action is audited to an identity |
| **SAS** | Signed URL token with limited rights and expiry | Works for anyone holding the link |
| **Shared Key** | Request signed with an account access key | Full power, no record of who used it |
| **Anonymous** | No credentials | Off by default |

Blob data roles: **Storage Blob Data Reader** (read, list), **Contributor** (read, write, delete), **Owner** (plus POSIX ACLs on Data Lake) and **Storage Blob Delegator** (only requests user delegation keys). Queue and Table have matching "Storage Queue Data …" and "Storage Table Data …" roles. **"Data" in the name marks a data-plane role.**

> [!IMPORTANT]
> **Owner or Contributor alone doesn't grant data access through Entra ID.** These roles include `listKeys`, so the portal quietly fetches an access key and uses Shared Key. The container's **Authentication method** toggle (Access key vs Microsoft Entra user account) shows the difference. Plain **Reader** can't list keys, so a Reader sees settings but no data. The fix is a **Storage Blob Data** role, not a bigger control-plane role.

**Menniboe Farm:** the administrator (Owner) gets a permission error in Entra mode and fixes it with Storage Blob Data Contributor. The bookkeeper gets Storage Blob Data Reader on `farm-logs` only. The vet, outside the tenant, gets a SAS.

## Module 5 Access keys and Storage Explorer

![Key rotation](images/diagrams/m5-key-rotation.svg)

Every account has **key1** and **key2** (512-bit). Either one grants **full** read, write and delete over **every service** in the account. There's no read-only or per-container key. Keys also appear inside **connection strings** (`DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net`), which is how they usually leak.

**Zero-downtime rotation:** apps on key1 → regenerate **key2** (unused, safe) → move apps to key2 → regenerate key1. **Never regenerate the key your apps are currently using.**

| Regenerating a key affects | Result |
|---|---|
| Connection strings with that key | Stop working |
| Account SAS signed with it | Revoked |
| Service SAS signed with it | Revoked |
| User delegation SAS | **Unaffected** (signed by Entra) |

- A **key expiration policy** only **flags** overdue keys; it never rotates or disables them.
- Best practice: store keys in **Key Vault**, or better, use **managed identities + data roles** and avoid keys.
- **Disabling Shared Key** (Configuration → Allow storage account key access = Disabled) rejects every key-signed request, including account and service SAS. Only Entra ID and user delegation SAS keep working. Enforce with the Azure Policy "Storage accounts should prevent shared key access." Caution: the portal uses Shared Key for Azure Files by default, and some Azure Functions setups depend on keys.

**Azure Storage Explorer** is a free desktop app (Windows, macOS, Linux). It connects by Entra sign-in, account name + key, connection string, or SAS URL, and **the connection method decides what you can do**. It uses AzCopy for large transfers. From version 1.42.0 it needs a **.NET 10 runtime** matching the app's architecture. The portal also has a built-in **Storage browser**.

## Module 6 Shared access signatures

![SAS types](images/diagrams/m6-sas-types.svg)

A **SAS** is a signed permission slip on a URL: specific permissions, specific resource, specific time window. Azure recalculates the signature, and if it matches and hasn't expired, the request succeeds within exactly those limits. **Whoever holds the link has the access**, so short expiry and tight permissions limit the damage.

| Type | Signed with | Scope | Stored access policy | Notes |
|---|---|---|---|---|
| **Service SAS** | Account key | One service: a blob (`sr=b`) or a container (`sr=c`) | **Yes** | Container SAS covers future blobs too; List lets the holder browse |
| **Account SAS** | Account key | Several services (`ss`), resource types (`srt` = service, container, object) | No | Can do service-level operations such as listing containers; riskiest |
| **User delegation SAS** | User delegation key (Entra) | Blob (and, since 2026, Files, Queues, Tables) | No | Recommended; max **7 days**; can't exceed the creator's data role; survives key rotation and Shared Key being disabled |

**SAS parameters**

| Parameter | Meaning |
|---|---|
| `sp` | Permissions: `r` read, `a` add, `c` create, `w` write, `d` delete, `l` list |
| `st` / `se` | Start / expiry, in **UTC** (`Z`) |
| `spr` | Protocol (`https`) |
| `sip` | Allowed IP or range |
| `sr` | Service SAS resource: `b` blob, `c` container |
| `ss` / `srt` | Account SAS only: services / resource types |
| `si` | Stored access policy identifier |
| `skoid`, `sktid`, `skt`, `ske` | User delegation SAS: object ID, tenant, key start/expiry |
| `sv` | Storage API version |
| `sig` | The signature |

> [!TIP]
> **Clock skew:** the portal sets the start about 15 minutes in the past so a server clock slightly behind yours doesn't reject the token as "not yet valid."

**Revocation:** an ad hoc service or account SAS can't be cancelled individually; wait for expiry or regenerate the signing key. A user delegation SAS is revoked by revoking user delegation keys or removing the creator's data role.

**Changing permissions on an issued SAS:** an ad hoc SAS isn't stored anywhere in Azure. Generating again with new permissions creates a **second, separate** token; the first keeps its original rights until it expires. Only a SAS linked to a stored access policy can have its rights changed after issue.

## Module 7 Stored access policies

![Stored access policy](images/diagrams/m7-stored-access-policy.svg)

A **stored access policy** moves SAS rules onto the server. The policy lives on a container (or file share, queue, table) under a name such as `vet-read`. A SAS linked to it carries `si=vet-read`, and Azure applies whatever the policy says at the moment of each request.

- Up to **5** policies per container; identifier up to 64 characters.
- Each setting is defined in **exactly one place**: policy or SAS, never both. With a policy that sets permissions and expiry, the portal greys those fields out on the SAS form.
- Revoke by **deleting** the policy, setting its expiry **in the past**, or **renaming** it. Changes take up to ~30 seconds.
- Extending the policy's expiry extends every linked SAS without sending new URLs.
- Works **only with service SAS**, never account SAS or user delegation SAS.

| Access method | How to revoke |
|---|---|
| Entra data role | Remove the role assignment |
| Access key / connection string | Regenerate the key |
| Ad hoc service or account SAS | Expiry, or regenerate the signing key |
| Policy-linked service SAS | Delete, expire or rename the policy |
| User delegation SAS | Revoke user delegation keys, or remove the creator's data role |
| Everyone at once | Disable the customer-managed key in Key Vault |

## Module 8 Immutable Blob Storage

![Immutability](images/diagrams/m8-immutability.svg)

**WORM (Write Once, Read Many):** blobs can be created and read but not overwritten or deleted, by anyone, including Owners and holders of the access key. It protects against people (mistakes, insiders, ransomware); redundancy protects against hardware.

| | Time-based retention | Legal hold |
|---|---|---|
| Duration | 1 to 146,000 days, per blob from creation | Until every tag is cleared |
| Use | Known retention period (compliance) | Unknown period (lawsuit, investigation) |
| Identification | Retention interval | One or more alphanumeric tags (e.g. a case ID) |

**Unlocked vs locked retention:** a new policy starts **unlocked**: it already blocks deletes and overwrites, but can be shortened, extended or removed (test mode). A **locked** policy can only be **extended** (container level: at most 5 times) and never shortened or deleted. **SEC 17a-4(f)** requires a locked policy; Microsoft recommends locking within about 24 hours. After retention ends, blobs can be deleted but still not overwritten.

| Scope | Supports | Requires |
|---|---|---|
| **Container-level** | Retention and legal hold, all blobs in the container | Nothing extra; works with Data Lake accounts |
| **Version-level** | Account, container or blob-version policies (most specific wins) | Blob versioning; not yet on Data Lake accounts |

> [!WARNING]
> Appending workloads (such as SQL Backup to URL) fail under an active policy unless **Allow protected append writes** is on. A container with a **locked** retention policy can only be deleted when empty, and blobs can't be removed until retention ends. For labs, use a **legal hold** or an **unlocked** policy only.

If a retention policy and a legal hold both apply, **both** must be lifted before deletion.

## Module 9 Data redundancy

![Redundancy](images/diagrams/m9-redundancy.svg)

| Option | Copies | Survives |
|---|---|---|
| **LRS** | 3 in one datacenter | Disk or server failure |
| **ZRS** | 3 across 3 availability zones | Datacenter loss |
| **GRS** | LRS + 3 in the paired region | Region loss |
| **GZRS** | ZRS + 3 in the paired region | Datacenter and region loss |
| **RA-GRS / RA-GZRS** | As above + **read access** to the secondary at any time | Reads continue without failover |

**Memory aid:** **Z** = zones in the primary, **G** = a second region, **RA** = read the secondary anytime.

- Primary-region writes are **synchronous**; replication to the secondary is **asynchronous**, so recent writes can be lost if the primary fails. **Last Sync Time** shows how far the secondary has caught up.
- RA- options expose a read-only endpoint such as `<account>-secondary.blob.core.windows.net`.

| Failover type | When | Afterwards |
|---|---|---|
| Customer-managed **planned** | Both regions healthy (DR drills) | No data loss expected; stays geo-redundant |
| Customer-managed **unplanned** | Primary is down | Data after Last Sync Time can be lost; account becomes **LRS** in the new region until geo-redundancy is re-enabled |
| Microsoft-managed | Catastrophic regional event only | Not triggerable per account |

| Change | Method |
|---|---|
| LRS ↔ GRS, ZRS ↔ GZRS (add/remove geo) | Simple portal/CLI change, no downtime; adding geo costs a one-time egress charge; removing geo deletes secondary copies |
| LRS ↔ ZRS (add/remove zones) | **Conversion** (customer-initiated or support); no SLA, usually starts within 72 hours; no downtime; endpoints, keys and SAS unchanged |
| LRS → GZRS | Two steps: LRS → GRS, then convert to GZRS |
| Region change or unsupported conversion | Manual migration (AzCopy), with downtime |

Limits: Archive tier isn't supported on ZRS, GZRS or RA-GZRS. Premium block blob accounts can't be converted; Premium page blob accounts are LRS only. Removing read access keeps RA billing for 30 days.

## Module 10 Storage encryption

![Encryption](images/diagrams/m10-encryption.svg)

**At rest:** SSE (Storage Service Encryption), **always on**, AES-256, free, invisible to apps. **In transit:** HTTPS with TLS 1.2 (Require secure transfer). Since SSE is always on, the real question is **who holds the key**.

**Customer-managed keys (CMK):**
- Stored in **Key Vault** or **Key Vault Managed HSM** (any tenant, region or subscription).
- Vault must have **soft delete and purge protection**; key must be **RSA or RSA-HSM, 2048/3072/4096**.
- The account uses a **managed identity** with **get, wrapkey, unwrapkey** on the key. **At creation it must be user-assigned** (a system-assigned identity doesn't exist yet); existing accounts can use either.
- Leave the key version blank for **automatic** version updates (checked daily). Storage never rotates the key itself; rotate in the vault (at least every two years), with no downtime.
- **Disabling the key** makes reads and writes fail with **403 for everyone**; re-enabling restores access.
- Blob and Files are always covered; **Queue and Table only if "All service types" was chosen at creation**.

**Encryption scopes** tie a key (MMK or CMK) to a container or blob, giving different keys inside one account. A container's default scope is set **at container creation**, with an option to force all blobs to use it. Scopes can't be deleted, only disabled (403), and are billed for at least 30 days once enabled.

**Infrastructure encryption** adds a second, independent encryption layer. On an account it's **creation only**; it can also be enabled per scope when the scope is created.

> [!NOTE]
> Access keys and SAS are **authorization** secrets; the CMK is an **encryption** key. Rotating one never affects the other.

## Module 11 Storage firewall and network rules

![Firewall](images/diagrams/m11-firewall.svg)

**Public network access** modes: **Enabled from all networks** (default), **Enabled from selected networks** (only listed networks and exceptions), **Disabled** (public endpoint closed; private endpoints only), or **Secured by perimeter** (network security perimeter).

| Rule type | Allows | Limits and notes |
|---|---|---|
| **IP network rule** | Public IPs/ranges (an office, a laptop) | Up to 400; private ranges rejected; /31 and /32 entered as single addresses |
| **Virtual network rule** | A subnet | Up to 400; subnet needs a `Microsoft.Storage` (or `.Global`) service endpoint |
| **Resource instance rule** | One specific Azure resource | Its own role assignments still apply; same Entra tenant |
| **Trusted services exception** | Azure Backup, Event Grid, Azure Monitor, etc. | "Allow trusted Microsoft services to access this resource" |

> [!IMPORTANT]
> Once a subnet has a **service endpoint**, its traffic reaches storage from the subnet's private identity, so an IP rule for its public or NAT IP does nothing. VMs need a **VNet rule**; a laptop at home needs an **IP rule**.

- The **portal is also a client** of the public endpoint: after enabling the firewall, browsing data fails unless your public IP is allowed.
- **Lab finding:** a **valid** credential from a non-allowed network returns **`AuthorizationFailure`**. A SAS that's broken on its own (expired, deleted policy) returns **`AuthenticationFailed`** either way.

---

## Lab overview

![Lab overview](images/diagrams/lab-overview.svg)

**What we built:** one resource group, one Standard GPv2 LRS storage account, a `pond-photos` container and one blob, then tested every access method and protection layer against that blob.

**What we proved:**
- A raw blob URL fails when anonymous access is off.
- Access keys open everything; Owner without a Blob Data role can't read through Entra ID.
- SAS tokens work at blob, container and account level, and editing one character breaks them.
- Deleting a stored access policy kills only its linked SAS.
- A legal hold blocks deletion even with the access key.
- The firewall blocks valid SAS tokens from a non-allowed IP.

**Cost:** a few cents (one small file on LRS for a few hours).

| Resource | Name |
|---|---|
| Resource group | `rg-storage-lab` |
| Storage account | `menniboefarmlab4321` (Standard GPv2, LRS, East US) |
| Container | `pond-photos` |
| Blob | `pond1/2026-12-04.jpg` |
| Stored access policy | `vet-read` |
| Legal hold tag | `dispute2027` |
| Storage Explorer connection | `menniboe-key1` |

---

## Phase 1 Build

### Step 1 Create the resource group

**Why this step:** one group holds everything, so teardown is a single delete.

Portal: **Resource groups → + Create**

| Tab | Field | Value |
|---|---|---|
| Basics | Subscription | Your subscription |
| Basics | Resource group | `rg-storage-lab` |
| Basics | Region | East US |
| Tags | `project` | `az104-day3` |
| Tags | `env` | `lab` |

**Review + create → Create → Go to resource group.**

### Step 2 Storage account Basics tab

**Why this step:** Basics holds the three permanent settings (name, region, performance).

Portal: search **Storage accounts → + Create** (creating from inside the resource group opens a Marketplace search; the top-level search is quicker).

| Field | Value |
|---|---|
| Subscription | Your subscription |
| Resource group | `rg-storage-lab` |
| Storage account name | `menniboefarmlab` + 4 digits (e.g. `menniboefarmlab4321`) |
| Region | (US) East US |
| Primary service | Azure Blob Storage or Azure Data Lake Storage Gen 2 |
| Primary workload | Leave on **Select…** (optional preset) |
| Performance | Standard |
| Redundancy | **Locally-redundant storage (LRS)** |

![Basics tab with GRS preselected](images/screenshots/01-basics-tab-grs-default.png)

> [!WARNING]
> **Redundancy was preselected as GRS.** Change it to LRS before moving on; GRS copies data to a second region and costs more. The **Geo priority replication** checkbox (a paid add-on guaranteeing geo-replication within 15 minutes) stays unchecked.

### Step 3 Advanced tab

| Section | Field | Value |
|---|---|---|
| Hierarchical Namespace | Enable hierarchical namespace | Unchecked |
| Access protocols | Enable SFTP | Unchecked |
| Access protocols | Enable network file system v3 | Unchecked |
| Blob storage | Allow cross-tenant replication | Unchecked |
| Blob storage | Access tier | Hot |
| Azure Files | Large file shares, managed identity for SMB, encryption in transit for SMB | Defaults |

### Step 4 Networking tab

**Why this step:** start open so the early access tests work; lock it down in Phase 5.

| Field | Value |
|---|---|
| Public network access | Enable |
| Public network access scope | Enable from all networks |
| Private endpoint | None |
| Network routing | Microsoft network routing |
| Internet protocol | IPv4 only |

### Step 5 Data protection tab

**Why this step:** switch the "undo" features off so every delete in the lab is real, and the legal-hold test shows that only immutability blocked the delete.

All unchecked: point-in-time restore, soft delete for blobs, soft delete for containers, versioning, change feed, version-level immutability support, soft delete for classic file shares.

![Data protection tab](images/screenshots/02-data-protection-all-off.png)

> [!TIP]
> In production, keep soft delete **on** (7+ days). It's off here only for lab clarity.

### Step 6 Security tab

| Field | Value |
|---|---|
| Require secure transfer for REST API operations | Checked |
| Allow enabling anonymous access on individual containers | **Unchecked** |
| Enable storage account key access | **Checked** (needed for key and key-signed SAS tests) |
| Default to Microsoft Entra authorization in the Azure portal | Unchecked (shows the portal's key fallback) |
| Minimum TLS version | Version 1.2 |
| Permitted scope for copy operations | From any storage account |
| Enable Defender for Storage | Off (costs money) |

### Step 7 Encryption tab

| Field | Value |
|---|---|
| Encryption type | Microsoft-managed keys (MMK) |
| Enable support for customer-managed keys | Blobs and files only |
| Enable infrastructure encryption | Unchecked |

> [!IMPORTANT]
> "All service types" CMK coverage and infrastructure encryption can **only** be chosen here, at creation.

### Step 8 Tags and Review

| Name | Value | Resource |
|---|---|---|
| `project` | `az104-day3` | Storage account |
| `env` | `lab` | Storage account |

![Review + create summary](images/screenshots/03-review-create-summary.png)

> [!WARNING]
> **Error caught before deploying:** the tag value was typed `az1o4-day3` (letter o instead of zero). Cost Management would have treated it as a different project from the resource group's `az104-day3`. Fixed on the Tags tab before clicking **Create**.

The Tags tab also lists "Virtual network" and "Private endpoint" rows. Those are resource types the wizard *could* create; with neither created, they do nothing.

**Create → Go to resource.**

### Step 9 Endpoints tour

**Why this step:** every service gets its own URL built from the account name.

Portal: **Settings → Endpoints**. Blob, File, Queue and Table endpoints are listed; Data Lake (`.dfs.`) and static website (`.web.`) appear but aren't active. **No secondary endpoints** appear, because the account is LRS.

### Step 10 Create the container

Portal: **Data storage → Containers → + Add container**

| Field | Value |
|---|---|
| Name | `pond-photos` |
| Anonymous access level | Private (locked, because the account switch is off) |
| Advanced → Encryption scope | Leave empty ("No available items" = account default key) |
| Use this encryption scope for all blobs | Unchecked |
| Enable version-level immutability support | Unchecked (greyed: needs versioning) |

![New container panel](images/screenshots/04-new-container-no-encryption-scopes.png)

### Step 11 Upload a blob into a virtual folder

**Why this step:** this blob is the target of every test, and uploading into a folder shows the virtual directory.

Prep: rename any small image `2026-12-04.jpg`.

Portal: **pond-photos → Upload → Advanced**

| Field | Value |
|---|---|
| Overwrite if files already exist | Unchecked |
| Blob type | Block blob |
| Upload .vhd files as page blobs | Default (checked; irrelevant for .jpg) |
| Block size | 4 MiB |
| Access tier | Hot (Inferred) |
| Upload to folder | `pond1` |
| Encryption scope | Use existing default container scope |
| Retention policy | Greyed out (needs version-level immutability) |

![Upload blob blade](images/screenshots/05-upload-blob-advanced.png)

> [!NOTE]
> The upload blade has no authentication choice. The **Authentication method** line on the container page (Access key vs Microsoft Entra user account) decides how every action on that page is signed.

Result: `pond1/2026-12-04.jpg`, Block blob, Hot (Inferred).

![Blob in the virtual folder](images/screenshots/06-blob-in-virtual-folder.png)

---

## Phase 2 Who are you

### Step 12 Anonymous request

**Why this step:** baseline. A URL with no key, SAS or token is anonymous.

Copy the blob URL from the blob's **Overview** tab and open it in a private browser window:

```
https://menniboefarmlab4321.blob.core.windows.net/pond-photos/pond1/2026-12-04.jpg
```

![PublicAccessNotPermitted](images/screenshots/07-anonymous-public-access-not-permitted.png)

Result: **`PublicAccessNotPermitted`**, because the account-level switch is off and is checked before the container.

### Step 13 Access keys

Portal: **Security + networking → Access keys**. Two keys (hidden until **Show**), a connection string under each, **Rotate key** buttons, and **Set rotation reminder** (a reminder only). Copy the **key1 connection string** to a private notepad.

> [!WARNING]
> Never screenshot this blade with keys visible, and never commit a connection string.

### Step 14 Storage Explorer with the access key

**Why this step:** proves a key needs no identity at all.

Install Storage Explorer from Microsoft's download page: pick **`StorageExplorer-darwin-arm64.pkg`** on an Apple Silicon Mac (`darwin` = macOS, `arm64` = Apple Silicon, `.pkg` = installer).

![Storage Explorer .NET error](images/screenshots/08-storage-explorer-dotnet-error.png)

> [!WARNING]
> **Error:** "The authentication library used by Storage Explorer has failed to start properly. Please ensure you have .NET 10 installed… Hub Controller process exited prematurely with exit code 150." Clicking **OK** closed the whole app.
>
> **Cause:** Storage Explorer 1.42.0 and later needs a **.NET 10 runtime** matching its architecture; it was missing.
>
> **Fix:** quit the app, install **.NET Runtime 10.x → macOS Arm64 installer** from `dotnet.microsoft.com/download/dotnet/10.0`, reopen. Verify with `dotnet --list-runtimes` (look for `Microsoft.NETCore.App 10.`).

Connect: **plug icon → Storage account or service → Connection string (Key or SAS)**.

![Connection methods](images/screenshots/09-storage-explorer-connection-methods.png)

| Field | Value |
|---|---|
| Display name | `menniboe-key1` |
| Connection string | key1 connection string |

![Summary with key redacted](images/screenshots/10-storage-explorer-key-summary.png)

**Connect.** Under **Emulator & Attached → Storage Accounts → menniboe-key1 (Key)**, all four services (Blob Containers, File Shares, Queues, Tables) appear, and the photo opens. The key reaches the whole account with no sign-in.

### Step 15 Entra ID as Owner without a data role

**Why this step:** Owner is a control-plane role. Data-plane access through Entra ID needs a data role.

Portal: **pond-photos → pond1 → (Switch to Microsoft Entra user account)**.

![Owner without data role](images/screenshots/11-owner-entra-no-data-permission.png)

Result: "You do not have permissions to list the data using your user account with Microsoft Entra ID."

### Step 16 Assign Storage Blob Data Reader

**Why this step:** least privilege that can read and list. Assigned at the **storage account** scope so the user delegation SAS can later request its signing key.

Portal: **storage account → Access control (IAM) → + Add → Add role assignment**

| Tab | Field | Value |
|---|---|---|
| Role | Job function roles | **Storage Blob Data Reader** |
| Members | Assign access to | User, group, or service principal |
| Members | Members | Yourself |
| Members | Description | `Day 3 lab: Entra data-plane read test` |
| Conditions | (if shown) | None |

**Review + assign.** After about **4 minutes** (role propagation), Entra mode lists the blob again. The portal **lists** blobs; the **Edit** tab shows a preview.

![Entra read works](images/screenshots/12-entra-read-with-blob-data-reader.png)

### Step 17 Portal key fallback

An upload and a delete of a test file (`test-write.txt`) **succeeded** during the Reader write test, because the **Authentication method** line had reverted to **Access key** after navigating back to the container.

![Portal back on Access key](images/screenshots/13-portal-reverts-to-access-key.png)

> [!NOTE]
> As **Owner**, the portal can always fall back to the access key (Owner includes `listKeys`), so Entra-only write limits can't be demonstrated cleanly from an Owner session. Test write limits with a separate identity that holds **only** a data role and no control-plane role.

To create a test file on a Mac:

```bash
echo "write test" > ~/Desktop/test-write.txt
```

---

## Phase 3 SAS tokens

### Step 18 Blob-level SAS

**Why this step:** a vet needs one photo, read-only, short-lived, with no Azure identity.

Portal: **pond1/2026-12-04.jpg → Generate SAS**

| Field | Value |
|---|---|
| Signing method | Account key |
| Signing key | Key 1 |
| Stored access policy | None |
| Permissions | Read |
| Start | Default (set ~15 minutes in the past: clock-skew buffer) |
| Expiry | About 2 hours later |
| Allowed IP addresses | Blank |
| Allowed protocols | HTTPS only |

![Blob SAS form](images/screenshots/14-blob-sas-form.png)

> [!WARNING]
> **Error:** "Expiry date is before or equal to start date." **Cause:** AM/PM mix-up (an AM expiry on the same day was earlier than the PM start). **Fix:** set the expiry time with **PM**, or move it to the next date.

**Generate SAS token and URL → copy Blob SAS URL**, open it in a private window:

![Blob SAS loads the photo](images/screenshots/15-blob-sas-photo-loads.png)

### Step 19 Tamper test

Edit `sp=r` to `sp=rw` in the URL and reload.

![Signature did not match](images/screenshots/16-tampered-sas-signature-mismatch.png)

Result: `AuthenticationFailed`, "Signature did not match." Azure rebuilds the string to sign **from the URL as sent** (`rw`), signs it with the key, and compares it with `sig`, which was made for `r`. The error detail decodes the SAS:

| Value in the error | Parameter |
|---|---|
| `rw` | `sp` permissions |
| `2026-12-05T01:18:59Z` / `2026-12-05T03:35:59Z` | `st` / `se`, in UTC |
| `/blob/menniboefarmlab4321/pond-photos/pond1/2026-12-04.jpg` | Resource |
| `https` | `spr` |
| `2026-02-06` | `sv` |
| `b` | `sr` = blob |

### Step 20 Container-level SAS

**Why this step:** an auditor needs every blob in the container, including future uploads, plus List.

Portal: **pond-photos → Settings → Shared access tokens** (or **…** on the container row → **Generate SAS**). The account-level **Shared access signature** blade is the **account** SAS, not this one.

| Field | Value |
|---|---|
| Signing method / key | Account key / Key 1 |
| Stored access policy | None |
| Permissions | Read, List |
| Expiry | About 2 hours later |
| Protocols | HTTPS only |

List the container by adding the REST parameters to the end of the SAS URL:

```
https://menniboefarmlab4321.blob.core.windows.net/pond-photos?<SAS>&restype=container&comp=list
```

![Container listing](images/screenshots/17-container-sas-list-blobs.png)

The listing shows `pond1/2026-12-04.jpg`, `BlockBlob`, `image/jpeg`, `Hot` (inferred) and **`ServerEncrypted: true`** (SSE is always on). Inserting `/pond1/2026-12-04.jpg` before the `?` reads the blob with the same container token.

### Step 21 Account SAS

**Why this step:** only an account SAS can do service-level operations such as listing containers.

Portal: **storage account → Security + networking → Shared access signature**. The defaults tick **every** service and permission; narrow them:

![Account SAS defaults](images/screenshots/18-account-sas-defaults.png)

| Field | Value |
|---|---|
| Allowed services | Blob, Queue |
| Allowed resource types | Service, Container, Object |
| Allowed permissions | Read, List |
| Blob versioning / blob index permissions | Unticked |
| End | About 2 hours later (watch midnight rollovers) |
| Allowed protocols | HTTPS only |
| Preferred routing tier | Basic (default) |
| Signing key | key1 |

**Generate SAS and connection string → copy "Blob service SAS URL"** (the "SAS token" box is only the query string; the service URLs join it to each endpoint, all with the same token).

![Expiry before start](images/screenshots/19-account-sas-expiry-before-start.png)

> [!WARNING]
> **Error:** `AuthenticationFailed`, "Signed expiry time [Fri, 04 Dec … 06:15:49 GMT] has to be after signed start time [Sat, 05 Dec … 04:00:49 GMT]." **Cause:** "2 hours from now" crossed midnight, but the end date was left on the old day. Unlike the blob SAS form, **this blade generated the invalid token without a warning**; Azure rejected it only when used. **Fix:** set the end date to the next day and regenerate. Check `st`/`se` before handing out any SAS.

List containers by adding `&comp=list` to the Blob service SAS URL:

![Account SAS lists containers](images/screenshots/20-account-sas-list-containers.png)

The container properties preview later phases: `DefaultEncryptionScope = $account-encryption-key`, `DenyEncryptionScopeOverride = false`, `HasImmutabilityPolicy = false`, `HasLegalHold = false`.

### Step 22 User delegation SAS

**Why this step:** the recommended SAS: signed with a user delegation key issued to an Entra identity, limited to that identity's data role (Reader), and unaffected by key rotation or Shared Key being disabled.

Portal: **pond1/2026-12-04.jpg → Generate SAS**

| Field | Value |
|---|---|
| Signing method | User delegation key |
| User-bound SAS | Disabled (default; a bound SAS would reject an anonymous browser) |
| Permissions | Read |
| Expiry | About 2 hours later (max 7 days) |
| Protocols | HTTPS only |

The photo loads, and the URL includes `skoid`, `sktid`, `skt`, `ske` (identity details: redact them).

| Token | Signed with | Can be killed by |
|---|---|---|
| Blob SAS | key1 | Expiry, rotating key1 |
| Container SAS | key1 | Expiry, rotating key1 |
| Account SAS | key1 | Expiry, rotating key1 |
| User delegation SAS | Entra delegation key | Expiry, revoking delegation keys, removing the data role |

---

## Phase 4 Revoke

### Step 23 Create a stored access policy

Portal: **pond-photos → Settings → Access policy → Stored access policies → + Add policy**

| Field | Value |
|---|---|
| Identifier | `vet-read` |
| Permissions | Read |
| Start time | Blank |
| Expiry time | About 1–2 hours later |

**OK, then Save** at the top of the blade. OK alone doesn't save the policy.

![vet-read policy](images/screenshots/21-stored-access-policy-vet-read.png)

The same blade holds **Immutable blob storage** policies.

### Step 24 SAS linked to the policy

Portal: **pond1/2026-12-04.jpg → Generate SAS**: Signing method **Account key**, Key 1, Stored access policy **`vet-read`**. Permissions and expiry grey out (the policy owns them); with the policy's start blank, the SAS carries `st`.

![Policy SAS loads](images/screenshots/22-policy-sas-loads.png)

The URL carries `si=vet-read` and no `sp` or `se`.

### Step 25 Delete the policy and retest

**Access policy → vet-read → … → Delete → Save**, wait ~30 seconds, reload the policy SAS:

![Identifier not found](images/screenshots/23-policy-deleted-identifier-not-found.png)

Result: `AuthenticationFailed`, "SAS identifier cannot be found for specified signed identifier."

The account SAS (same key1) with the blob path inserted still works:

```
https://menniboefarmlab4321.blob.core.windows.net/pond-photos/pond1/2026-12-04.jpg?sv=...&ss=bq&srt=sco&sp=rl&...&sig=...
```

![Account SAS still works](images/screenshots/24-account-sas-still-works.png)

| Token | Signed with | After deleting `vet-read` |
|---|---|---|
| Policy SAS | key1 | Dead |
| Account SAS | key1 | Still works |

---

## Phase 5 Protect

### Step 26 Legal hold

**Why this step:** put the container into WORM so nobody can delete or overwrite, whatever their credentials. A legal hold can be cleared before teardown; a locked retention policy can't.

Portal: **pond-photos → Settings → Access policy → Immutable blob storage → + Add policy**

| Field | Value |
|---|---|
| Policy type | Legal hold |
| Tag | `dispute2027` (alphanumeric only) |
| Allow protected append writes to all blob types | Unchecked |

![Legal hold enabled](images/screenshots/25-legal-hold-enabled.png)

Scope **Container**, retention **Indefinite**, state **Enabled**.

### Step 27 Delete with the access key

Authentication method **Access key** (the most powerful credential) → select the blob → **Delete**.

![Delete blocked](images/screenshots/26-delete-blocked-legal-hold.png)

Result: "This operation is not permitted as the blob is immutable due to one or more legal holds." The key passed authorization; immutability refused. The hold applies to every client (portal, Storage Explorer, CLI), because the check runs in the storage service. **Reads still work** under WORM.

### Step 28 Firewall on selected networks

**Why this step:** leave the client IP off the list on purpose, so valid SAS tokens should fail.

Portal: **Security + networking → Networking → Public network access → Manage**

| Field | Value |
|---|---|
| Public network access | Enable |
| Public network access scope | Enabled from selected networks |
| Virtual networks | None |
| IPv4 addresses | None (don't add the client IP) |
| Resource instances | None |
| Exceptions | Allow trusted Microsoft services: checked |

![Selected networks](images/screenshots/27-firewall-selected-networks.png)

The orange warning (add at least one rule) is expected for this test. **Save**, wait 30–60 seconds.

### Step 29 Test from a blocked network

Every URL from the lab was retried from the blocked machine:

| URL | Code | Meaning |
|---|---|---|
| Account SAS, blob and list (still valid) | `AuthorizationFailure` | Valid token, blocked by the firewall |
| User delegation SAS (still valid) | `AuthorizationFailure` | Valid token, blocked by the firewall |
| Plain URL, no SAS | `AuthorizationFailure` | Firewall now answers before the anonymous check (was `PublicAccessNotPermitted`) |
| Blob SAS, tampered SAS, container SAS | `AuthenticationFailed`: "not valid in the specified time frame" | Expired, not a firewall result |
| Policy SAS | `AuthenticationFailed`: "SAS identifier cannot be found" | Policy deleted in Phase 4 |

![Anonymous blocked by firewall](images/screenshots/28-firewall-anonymous-authorization-failure.png)

![Valid SAS blocked by firewall](images/screenshots/29-firewall-valid-sas-authorization-failure.png)

![Expired SAS](images/screenshots/30-expired-sas-time-frame.png)

### Step 30 Allow the client IP

**Networking → Public network access → + Add your client IPv4 address → Save**, wait 30–60 seconds, retry the user delegation SAS:

![IP allowed, SAS loads](images/screenshots/31-ip-allowed-sas-loads.png)

Same token: `AuthorizationFailure` before, photo loads after. The network rule was the only difference.

> [!NOTE]
> Optional test not run: disabling Shared Key (Configuration → Allow storage account key access = Disabled). Expected result: every key-signed SAS fails, the user delegation SAS keeps working, and the portal needs Entra authentication for data.

---

## Phase 6 Teardown

Reverse order of creation:

| Order | Action | Where |
|---|---|---|
| 1 | Clear the legal hold (remove tag `dispute2027`, Save) | pond-photos → Access policy |
| 2 | Remove **Storage Blob Data Reader** (only the lab's assignment) | Storage account → IAM → Role assignments |
| 3 | Detach `menniboe-key1` (removes the saved key from the Mac) | Storage Explorer → right-click → Detach |
| 4 | Delete `rg-storage-lab` (force delete unchecked) | Resource groups |
| 5 | Verify by CLI | Cloud Shell (Bash, no storage) |

> [!WARNING]
> The **Owner** rows on the storage account's IAM blade are **inherited** from the subscription and can't be deleted at the account scope. That's a safety feature: deleting Owner at the subscription could lock you out. Only remove the assignments the lab created.

Verification results: `az group exists` → `false`; storage account list → empty; role assignments → no Storage Blob Data Reader, Owner still present (two rows: subscription scope and a management group scope).

---

## Troubleshooting log

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | Redundancy shows GRS on Basics | Wizard default | Select LRS |
| 2 | Tag value `az1o4-day3` on Review + create | Letter o typed for zero | Correct on the Tags tab before Create |
| 3 | Storage account not found when creating from the resource group | "+ Create" in a resource group opens a Marketplace search | Use the top-level Storage accounts search |
| 4 | Storage Explorer: "Hub Controller process exited prematurely with exit code 150"; OK closes the app | .NET 10 runtime missing (required from 1.42.0) | Install .NET Runtime 10 (macOS Arm64), reopen |
| 5 | Entra mode: blob list empty after the role was assigned | Role propagation; cached failed listing | Wait ~4 minutes, navigate out and back in, Refresh |
| 6 | Upload and delete succeeded during the Reader write test | Authentication method reverted to Access key; Owner can list keys | Treat as a key-fallback demonstration; test write limits with a data-role-only identity |
| 7 | "Expiry date is before or equal to start date" | AM/PM mix-up | Use PM or the next date |
| 8 | `AuthenticationFailed`: expiry has to be after start (account SAS) | End date not moved past midnight; the account SAS blade doesn't validate | Set the next date, regenerate |
| 9 | Container SAS URL alone returns an error | No operation specified | Add `&restype=container&comp=list` |
| 10 | Many URLs failing during the firewall test | Mix of expired tokens and firewall blocks | Read the code: `AuthorizationFailure` = firewall, `AuthenticationFailed` = token problem |
| 11 | Owner role row won't delete | Inherited from the subscription | Leave it; remove only lab-created assignments |

## Blob REST URL patterns

Tools (portal, Storage Explorer, AzCopy, CLI) send these requests underneath.

| URL ending | Operation |
|---|---|
| `/?comp=list` (account root) | List containers |
| `/<container>?restype=container` | Get container properties |
| `/<container>?restype=container&comp=list` | List blobs |
| `/<container>?restype=container&comp=acl` | Get container ACL (stored access policies) |
| `/<container>/<blob>` | Get blob |

`restype=container` says the path is a container, not a blob with that name; `comp` picks the operation.

## Selection cheat sheet

| Requirement | Choose |
|---|---|
| Different redundancy or network rules for two workloads | Two storage accounts |
| Need Premium on an existing Standard account | New Premium account + copy data |
| Continuously appended log | Append blob |
| VM disk file, random read/write | Page blob |
| User sees account settings but no blobs | Storage Blob Data role |
| Rotate keys without downtime | Regenerate the unused key first |
| Short-lived read for an outsider, auditable to an identity, survives Shared Key off | User delegation SAS |
| One link for every blob in a container, including future ones | Container SAS (with List to browse) |
| List containers or span services | Account SAS |
| Revoke one SAS without breaking others | Service SAS linked to a stored access policy |
| No one, including admins, may shorten retention | Locked time-based retention |
| Keep data until a case closes, end date unknown | Legal hold |
| Read during a regional outage, survive a datacenter loss | RA-GZRS |
| How much data could be lost on failover | Last Sync Time |
| Company must hold its own key | Customer-managed key (Key Vault, soft delete + purge protection) |
| CMK at account creation | User-assigned managed identity |
| CMK for queues and tables | "All service types" at creation |
| Different keys per customer in one account | Encryption scopes |
| Double encryption | Infrastructure encryption (at creation) |
| VMs in a subnet with a service endpoint | Virtual network rule |
| Laptop or office access | IP network rule |
| Azure Backup broke after enabling the firewall | Trusted services exception |
| No public access at all | Public network access Disabled + private endpoint |

## Acronyms

| Acronym | Meaning |
|---|---|
| ACL | Access Control List |
| ADLS | Azure Data Lake Storage |
| AES | Advanced Encryption Standard |
| CLI | Command-Line Interface |
| CMK | Customer-Managed Key |
| GPv1 / GPv2 | General-Purpose version 1 / version 2 |
| GRS | Geo-Redundant Storage |
| GZRS | Geo-Zone-Redundant Storage |
| HDD / SSD | Hard Disk Drive / Solid-State Drive |
| HSM | Hardware Security Module |
| HTTPS | Hypertext Transfer Protocol Secure |
| IAM | Identity and Access Management |
| LRS | Locally Redundant Storage |
| MFA | Multi-Factor Authentication |
| MMK | Microsoft-Managed Key |
| NFS | Network File System |
| POP | Point of Presence |
| RA-GRS / RA-GZRS | Read-Access Geo-Redundant / Geo-Zone-Redundant Storage |
| RBAC | Role-Based Access Control |
| REST | Representational State Transfer |
| RSA | Rivest–Shamir–Adleman |
| SAS | Shared Access Signature |
| SFTP | SSH File Transfer Protocol |
| SLA | Service Level Agreement |
| SMB | Server Message Block |
| SSE | Storage Service Encryption |
| TLS | Transport Layer Security |
| UTC | Coordinated Universal Time |
| VHD | Virtual Hard Disk |
| VNet | Virtual Network |
| WORM | Write Once, Read Many |
| ZRS | Zone-Redundant Storage |
