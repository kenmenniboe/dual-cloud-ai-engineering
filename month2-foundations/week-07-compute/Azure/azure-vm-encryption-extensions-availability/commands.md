# Commands: AZ-104 Day 6

All commands run in Azure Cloud Shell (Bash) unless noted.

## 1. Subscription check (run before anything that changes state)

```bash
az account show --query "{name:name, state:state}" -o table
az account set --subscription "<lab subscription name>"
az account show --query name -o tsv
```

## 2. Encryption at host registration

```bash
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az feature show --namespace Microsoft.Compute --name EncryptionAtHost --query properties.state -o tsv
az provider register -n Microsoft.Compute --wait
az provider show -n Microsoft.Compute --query registrationState -o tsv
```

## 3. Verification during the lab

```bash
# Encryption at host on the VM
az vm show -g farm-lab-day6-rg -n farm-lab-day6-vm1 --query "securityProfile.encryptionAtHost" -o tsv

# OS disk encryption type and disk encryption set
az disk list -g farm-lab-day6-rg --query "[].{disk:name, type:encryption.type, des:encryption.diskEncryptionSetId}" -o table
```

## 4. Cloud-init custom data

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

Inside the VM (troubleshooting):

```bash
cloud-init status --long
sudo tail -n 50 /var/log/cloud-init-output.log
```

## 5. Custom Script Extension

`update-page.sh`:

```bash
#!/bin/bash
echo "<p><strong>Harvest week:</strong> fresh eggs in stock. Updated by Custom Script Extension on $(date).</p>" >> /var/www/html/index.html
```

Command used in the portal extension: `bash update-page.sh`

Inside the VM (troubleshooting):

```bash
sudo ls /var/lib/waagent/custom-script/download/0/
sudo cat /var/lib/waagent/custom-script/download/0/stdout
sudo cat /var/lib/waagent/custom-script/download/0/stderr
sudo tail -n 50 /var/log/azure/custom-script/handler.log
```

## 6. Boot diagnostics

Serial log search term: `finished at`

```bash
az vm boot-diagnostics get-boot-log -g farm-lab-day6-rg -n farm-lab-day6-vm1 | grep -i "finished at"
```

## 7. Teardown and verification

```bash
az group delete -n farm-lab-day6-rg --yes --no-wait
az group exists -n farm-lab-day6-rg
az keyvault list-deleted --query "[].{name:name, purgeDate:properties.scheduledPurgeDate}" -o table
```

---

## CLI-only redo (equivalent of the portal lab)

```bash
# Variables
RG=farm-lab-day6-rg
LOC=eastus
KV=farm-lab-day6-kv-$RANDOM
KEY=farm-lab-day6-disk-key
DES=farm-lab-day6-des
VM=farm-lab-day6-vm1
ST=farmlabday6st$RANDOM
ME=$(az ad signed-in-user show --query id -o tsv)

# 0. Subscription and feature
az account show --query name -o tsv
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az provider register -n Microsoft.Compute --wait

# 1. Resource group
az group create -n $RG -l $LOC --tags project=day6-lab env=dev

# 2. Key Vault (RBAC, purge protection, 7-day retention)
az keyvault create -n $KV -g $RG -l $LOC --enable-purge-protection true \
  --retention-days 7 --enable-rbac-authorization true
KV_ID=$(az keyvault show -n $KV --query id -o tsv)

# 3. Crypto Officer for yourself, then the key
az role assignment create --assignee $ME --role "Key Vault Crypto Officer" --scope $KV_ID
sleep 60
az keyvault key create --vault-name $KV -n $KEY --kty RSA --size 2048
KEY_URL=$(az keyvault key show --vault-name $KV -n $KEY --query key.kid -o tsv)

# 4. Disk encryption set with auto rotation
az disk-encryption-set create -n $DES -g $RG -l $LOC --source-vault $KV \
  --key-url $KEY_URL --enable-auto-key-rotation true
DES_PRINCIPAL=$(az disk-encryption-set show -n $DES -g $RG --query identity.principalId -o tsv)
DES_ID=$(az disk-encryption-set show -n $DES -g $RG --query id -o tsv)

# 5. Grant the DES identity access to the key
az role assignment create --assignee-object-id $DES_PRINCIPAL --assignee-principal-type ServicePrincipal \
  --role "Key Vault Crypto Service Encryption User" --scope $KV_ID

# 6. VM: Zone 1, encryption at host, CMK OS disk, cloud-init, boot diagnostics
az vm create -g $RG -n $VM -l $LOC --zone 1 --image Ubuntu2404 --size Standard_D2alds_v6 \
  --admin-username farmadmin --admin-password '<your-password>' --authentication-type password \
  --encryption-at-host true --os-disk-encryption-set $DES_ID --storage-sku StandardSSD_LRS \
  --public-ip-sku Standard --nsg-rule NONE --custom-data cloud-init.yaml --tags project=day6-lab env=dev
az vm open-port -g $RG -n $VM --port 80
az vm boot-diagnostics enable -g $RG -n $VM

# 7. Key off/on test
az vm deallocate -g $RG -n $VM
az keyvault key set-attributes --vault-name $KV -n $KEY --enabled false
az vm start -g $RG -n $VM          # expected to fail
az keyvault key set-attributes --vault-name $KV -n $KEY --enabled true
az vm start -g $RG -n $VM

# 8. Custom Script Extension from a private blob
az storage account create -n $ST -g $RG -l $LOC --sku Standard_LRS --allow-blob-public-access false --min-tls-version TLS1_2
STKEY=$(az storage account keys list -n $ST -g $RG --query [0].value -o tsv)
az storage container create -n script --account-name $ST --account-key $STKEY
az storage blob upload -f update-page.sh -c script -n update-page.sh --account-name $ST --account-key $STKEY
az vm extension set -g $RG --vm-name $VM --name CustomScript --publisher Microsoft.Azure.Extensions \
  --settings "{\"fileUris\":[\"https://$ST.blob.core.windows.net/script/update-page.sh\"]}" \
  --protected-settings "{\"commandToExecute\":\"bash update-page.sh\",\"storageAccountName\":\"$ST\",\"storageAccountKey\":\"$STKEY\"}"

# 9. Teardown
az group delete -n $RG --yes --no-wait
```

> [!NOTE]
> `cloud-init.yaml` and `update-page.sh` must be saved in the Cloud Shell working directory first. Never put a real password in a committed file.
