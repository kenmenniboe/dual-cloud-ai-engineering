# AZ-104: Azure Storage Accounts and Access

Covers the **Implement and manage storage** part of AZ-104 (storage accounts, access and protection), built hands-on in the Azure portal with the Menniboe Farm theme.

![Lab overview](images/diagrams/lab-overview.svg)

## What I learned

- What a **storage account** is: one globally unique namespace, four data services (Blob, Files, Queue, Table), and **account-level** settings that all four share (region, performance, redundancy, encryption, network rules)
- Which settings are **permanent at creation** (name, region, performance, infrastructure encryption) and which can change later
- The **Blob service**: containers, block/append/page blobs, virtual folders, blob URLs, and how the **account-level anonymous switch overrides** container access levels
- **Control plane vs data plane**: why Owner can't read blobs through Entra ID without a **Storage Blob Data** role, and why the portal falls back to the access key
- **Access keys**: zero-downtime rotation, connection strings, and what a regenerated key breaks
- **SAS tokens**: blob and container service SAS, account SAS, user delegation SAS, SAS URL parameters, tamper protection, clock skew
- **Stored access policies**: revoking one link without rotating keys
- **Immutable Blob Storage**: WORM, time-based retention (locked vs unlocked) and legal holds
- **Redundancy**: LRS, ZRS, GRS, GZRS, the RA- prefix, Last Sync Time, failover types, changing redundancy
- **Encryption**: SSE (AES-256), Microsoft-managed vs customer-managed keys, encryption scopes, infrastructure encryption
- **Storage firewall**: selected networks, IP rules, VNet rules, resource instance rules, trusted services exception

## Key lab results

| Test | Result |
|---|---|
| Raw blob URL, no credentials | `PublicAccessNotPermitted` (account-level anonymous switch is off) |
| Storage Explorer with the key1 connection string | Full access to all four services with no sign-in |
| Owner, Entra authentication, no data role | "You do not have permissions to list the data" |
| Owner + **Storage Blob Data Reader** (at account scope) | Blob readable through Entra ID after about 4 minutes |
| Blob-level SAS (`sr=b`, Read) | Photo loads in a private browser |
| Same SAS with `sp=r` edited to `sp=rw` | `AuthenticationFailed`: "Signature did not match" |
| Container SAS (`sr=c`, Read + List) | Listed the container and read the blob with one token |
| Account SAS (`ss=bq`, `srt=sco`, Read + List) | Listed every container in the account |
| User delegation SAS | Photo loads; token signed by the Entra identity, not key1 |
| Policy-linked SAS after deleting `vet-read` | `AuthenticationFailed`: "SAS identifier cannot be found"; the account SAS signed with the same key1 kept working |
| Delete the blob with the **access key** under a legal hold | Blocked: "the blob is immutable due to one or more legal holds" |
| Firewall on selected networks, client IP not allowed | Every still-valid SAS returned `AuthorizationFailure` |
| Client IP added to the firewall | The same user delegation SAS loaded again |
| Teardown | Verified clean by CLI |

## Issues solved

- Redundancy defaulted to **GRS** in the create wizard → set to **LRS**
- Tag value typo (`az1o4` with a letter o) caught on Review + create → corrected before deploying
- **Storage Explorer crashed on launch** ("Hub Controller process exited prematurely with exit code 150") → installed the **.NET 10 runtime (macOS Arm64)**
- The portal **reverted to Access key** authentication after navigating, so write tests ran with the key → as Owner (who can list keys) Entra-only write limits can't be shown from the portal
- Blob SAS form: "Expiry date is before or equal to start date" → AM/PM mix-up
- Account SAS generated with expiry before start (no warning in that blade) → rejected only at use: "Signed expiry time … has to be after signed start time"
- Expired SAS tokens returned `AuthenticationFailed` ("not valid in the specified time frame") during the firewall test → separated from the real firewall result (`AuthorizationFailure`)

## Files

| File | Contents |
|---|---|
| [notes.md](notes.md) | Full reference guide: 11 modules, the lab step by step with screenshots, troubleshooting log, cheat sheet, acronyms |
| [commands.md](commands.md) | Verification commands, REST URL patterns, local Mac commands, and CLI equivalents for a CLI-only redo |
| `images/diagrams/` | 13 SVG diagrams |
| `images/screenshots/` | 31 redacted portal, browser and Storage Explorer screenshots |
