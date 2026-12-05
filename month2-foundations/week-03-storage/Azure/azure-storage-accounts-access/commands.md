# Commands: Azure Storage Accounts and Access

The lab was built in the Azure portal. This file holds the commands actually run (Cloud Shell verification, local Mac commands, REST URL patterns) plus CLI equivalents for a full CLI-only redo.

---

## Local Mac commands

```bash
# Create a small test file for the write test
echo "write test" > ~/Desktop/test-write.txt

# Confirm the .NET 10 runtime that Storage Explorer 1.42.0+ needs
dotnet --list-runtimes
```

---

## Blob REST URL patterns (used with SAS tokens in a browser)

```text
# List blobs in a container (container SAS with Read + List)
https://<account>.blob.core.windows.net/<container>?<SAS>&restype=container&comp=list

# Read one blob with a container SAS (insert the blob path before the ?)
https://<account>.blob.core.windows.net/<container>/<blob>?<SAS>

# List containers in the account (account SAS with srt=sco, sp=rl)
https://<account>.blob.core.windows.net/?<SAS>&comp=list

# Read one blob with an account SAS
https://<account>.blob.core.windows.net/<container>/<blob>?<SAS>
```

---

## Teardown verification (Cloud Shell, Bash)

```bash
# 1. Resource group gone → false
az group exists --name rg-storage-lab

# 2. Storage account gone → no output
az storage account list --query "[?name=='menniboefarmlab4321'].name" -o tsv

# 3. Lab role gone, Owner still present
az role assignment list \
  --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --all \
  --query "[].{role:roleDefinitionName, scope:scope}" -o table
```

---

## CLI-only redo

Set variables once (Cloud Shell, Bash):

```bash
RG=rg-storage-lab
LOC=eastus
SA=menniboefarmlab4321          # must be globally unique
CT=pond-photos
BLOB=pond1/2026-12-04.jpg
ME=$(az ad signed-in-user show --query id -o tsv)
```

### Build

```bash
# Resource group
az group create --name $RG --location $LOC --tags project=az104-day3 env=lab

# Storage account (Standard GPv2, LRS, Hot, anonymous off, key access on, TLS 1.2)
az storage account create \
  --name $SA --resource-group $RG --location $LOC \
  --kind StorageV2 --sku Standard_LRS --access-tier Hot \
  --allow-blob-public-access false \
  --allow-shared-key-access true \
  --allow-cross-tenant-replication false \
  --min-tls-version TLS1_2 --https-only true \
  --tags project=az104-day3 env=lab

# Endpoints
az storage account show -n $SA -g $RG --query primaryEndpoints

# Key1 (keep private)
KEY=$(az storage account keys list -n $SA -g $RG --query "[0].value" -o tsv)

# Container (private) and blob upload into a virtual folder
az storage container create --name $CT --account-name $SA --account-key "$KEY"
az storage blob upload --account-name $SA --account-key "$KEY" \
  --container-name $CT --name $BLOB --file ./2026-12-04.jpg
```

### Who are you

```bash
# Connection strings (contain the key: never commit)
az storage account show-connection-string -n $SA -g $RG -o tsv

# Data-plane role at account scope
az role assignment create --assignee $ME \
  --role "Storage Blob Data Reader" \
  --scope $(az storage account show -n $SA -g $RG --query id -o tsv)

# Read through Entra ID (after propagation)
az storage blob list --account-name $SA --container-name $CT --auth-mode login -o table
```

### SAS tokens

```bash
EXP=$(date -u -d "+2 hours" +%Y-%m-%dT%H:%MZ)

# Blob-level service SAS (Read)
az storage blob generate-sas --account-name $SA --account-key "$KEY" \
  --container-name $CT --name $BLOB --permissions r --expiry $EXP --https-only -o tsv

# Container-level service SAS (Read + List)
az storage container generate-sas --account-name $SA --account-key "$KEY" \
  --name $CT --permissions rl --expiry $EXP --https-only -o tsv

# Account SAS (Blob + Queue; service, container, object; Read + List)
az storage account generate-sas --account-name $SA --account-key "$KEY" \
  --services bq --resource-types sco --permissions rl --expiry $EXP --https-only -o tsv

# User delegation SAS (signed by your Entra identity; max 7 days)
az storage blob generate-sas --account-name $SA \
  --container-name $CT --name $BLOB --permissions r --expiry $EXP --https-only \
  --auth-mode login --as-user -o tsv
```

### Revoke with a stored access policy

```bash
az storage container policy create --account-name $SA --account-key "$KEY" \
  --container-name $CT --name vet-read --permissions r --expiry $EXP

az storage blob generate-sas --account-name $SA --account-key "$KEY" \
  --container-name $CT --name $BLOB --policy-name vet-read -o tsv

az storage container policy list --account-name $SA --account-key "$KEY" --container-name $CT -o table

az storage container policy delete --account-name $SA --account-key "$KEY" \
  --container-name $CT --name vet-read
```

### Protect

```bash
# Legal hold on/off
az storage container legal-hold set   --account-name $SA --container-name $CT --tags dispute2027
az storage container legal-hold show  --account-name $SA --container-name $CT
az storage container legal-hold clear --account-name $SA --container-name $CT --tags dispute2027

# Firewall: selected networks, trusted services allowed
az storage account update -n $SA -g $RG --public-network-access Enabled \
  --default-action Deny --bypass AzureServices

# Allow your public IP
az storage account network-rule add -g $RG --account-name $SA --ip-address <YOUR_PUBLIC_IP>
az storage account network-rule list -g $RG --account-name $SA
```

### Optional key operations

```bash
# Zero-downtime rotation: regenerate the unused key first
az storage account keys renew -n $SA -g $RG --key key2
az storage account keys renew -n $SA -g $RG --key key1

# Disable Shared Key (key-signed SAS stop working; user delegation SAS keeps working)
az storage account update -n $SA -g $RG --allow-shared-key-access false
```

### Teardown

```bash
az storage container legal-hold clear --account-name $SA --container-name $CT --tags dispute2027

az role assignment delete --assignee $ME --role "Storage Blob Data Reader" \
  --scope $(az storage account show -n $SA -g $RG --query id -o tsv)

az group delete --name $RG --yes --no-wait
```
