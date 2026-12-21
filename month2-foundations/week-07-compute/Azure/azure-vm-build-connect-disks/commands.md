# AZ-104 Day 5: Commands

Every command used in the VM build, connect and disks lab, grouped by workflow stage, followed by Azure CLI equivalents for a CLI-only redo.

> [!NOTE]
> Replace `<public-ip>` and `<your-ip>` with your own values. Never commit real IP addresses, subscription IDs or keys.

---

## 1. Windows VM: inside the VM (PowerShell as administrator)

```powershell
# Install IIS web server (also adds the Windows Firewall rule for port 80)
Install-WindowsFeature -Name Web-Server -IncludeManagementTools

# Open Disk Management (GUI used in the lab)
diskmgmt.msc

# List disks: number, size, partition style, online state
Get-Disk | Format-Table Number, FriendlyName, Size, PartitionStyle, OperationalStatus

# List volumes: letter, label, size
Get-Volume | Format-Table DriveLetter, FileSystemLabel, FileSystem, Size, SizeRemaining
```

## 2. Linux VM: from your Mac (Terminal)

```bash
# Protect the private key (SSH refuses keys others can read)
chmod 400 farm-vm-win2_key.pem

# Connect (format: ssh -i <key> <username>@<public-ip>)
ssh -i farm-vm-win2_key.pem vm-farm-lnx01_key@<public-ip>
```

## 3. Linux VM: inside the VM (Bash)

```bash
# See the public key Azure placed on the VM
cat ~/.ssh/authorized_keys

# Install nginx web server
sudo apt update && sudo apt install -y nginx

# List block devices (OS disk nvme0n1, temp disk nvme1n1)
lsblk
```

## 4. Disk test files (PowerShell equivalent of the File Explorer steps)

```powershell
# Plant one file on the temp disk volume and one on the data disk
New-Item -Path F:\temp-test.txt -ItemType File
New-Item -Path G:\farm-records.txt -ItemType File

# After deallocate + start: check which survived
Test-Path F:\temp-test.txt     # False (temp disk wiped)
Test-Path G:\farm-records.txt  # True  (managed disk kept)
```

## 5. Restored disk (PowerShell equivalent of the Disk Management steps)

```powershell
# Find the offline restored disk
Get-Disk | Where-Object IsOffline -eq $true

# Bring it online (replace 3 with its number) and clear read-only
Set-Disk -Number 3 -IsOffline $false
Set-Disk -Number 3 -IsReadOnly $false

# Rename the copy's label so it is not confused with the original
Set-Volume -DriveLetter D -NewFileSystemLabel "FarmRecords-restore"
```

---

## CLI equivalents (CLI-only redo)

> [!TIP]
> Run in Azure Cloud Shell (Bash) or a local terminal after `az login`. The lab itself was done in the portal; these commands rebuild the same environment.

### A. Variables and resource group

```bash
RG=rg-az104-day5
LOC=eastus
TAGS="project=az104-day5 env=lab"
MYIP=$(curl -s https://ifconfig.me)

az group create --name $RG --location $LOC --tags $TAGS
```

### B. Check quota and sizes before building

```bash
# vCPU usage vs limit per family in the region
az vm list-usage --location $LOC -o table

# Is D2alds_v6 offered in this region (and any restrictions)?
az vm list-skus --location $LOC --size Standard_D2alds_v6 -o table
```

### C. Windows VM

```bash
az vm create \
  --resource-group $RG --name vm-farm-win01 --location $LOC \
  --image MicrosoftWindowsServer:WindowsServer:2025-datacenter-azure-edition:latest \
  --size Standard_D2alds_v6 \
  --security-type TrustedLaunch --enable-secure-boot true --enable-vtpm true \
  --admin-username farmadmin --admin-password '<StrongPassword12+>' \
  --vnet-name vnet-eastus-1 --vnet-address-prefix 172.16.0.0/16 \
  --subnet snet-eastus-1 --subnet-address-prefix 172.16.0.0/24 \
  --public-ip-address vm-farm-win01-ip --public-ip-sku Standard \
  --nsg-rule RDP \
  --storage-sku StandardSSD_LRS \
  --os-disk-delete-option Delete --nic-delete-option Delete \
  --tags $TAGS

# Lock the RDP rule to your IP
az network nsg rule update -g $RG --nsg-name vm-farm-win01NSG \
  --name rdp --source-address-prefixes $MYIP/32

# Allow HTTP 80 from your IP
az network nsg rule create -g $RG --nsg-name vm-farm-win01NSG \
  --name listener-http --priority 310 --direction Inbound --access Allow \
  --protocol Tcp --destination-port-ranges 80 --source-address-prefixes $MYIP/32

# Install IIS without RDP
az vm run-command invoke -g $RG -n vm-farm-win01 \
  --command-id RunPowerShellScript \
  --scripts "Install-WindowsFeature -Name Web-Server -IncludeManagementTools"

# Show the public IP
az vm show -d -g $RG -n vm-farm-win01 --query publicIps -o tsv
```

> [!NOTE]
> The CLI names the NSG `<vm-name>NSG` and the rule `rdp` / `default-allow-ssh` (the portal uses `<vm-name>-nsg` and `RDP` / `SSH`). Check with `az network nsg list -g $RG -o table` and `az network nsg rule list -g $RG --nsg-name <nsg> -o table`.

### D. Linux VM (same VNet, clean names)

```bash
az vm create \
  --resource-group $RG --name vm-farm-lnx01 --location $LOC \
  --image Ubuntu2404 --size Standard_D2alds_v6 \
  --security-type TrustedLaunch \
  --admin-username farmadmin \
  --generate-ssh-keys --ssh-key-type Ed25519 \
  --vnet-name vnet-eastus-1 --subnet snet-eastus-1 \
  --public-ip-address vm-farm-lnx01-ip --public-ip-sku Standard \
  --nsg-rule SSH \
  --storage-sku StandardSSD_LRS \
  --os-disk-delete-option Delete --nic-delete-option Delete \
  --tags $TAGS

az network nsg rule create -g $RG --nsg-name vm-farm-lnx01NSG \
  --name allow-http --priority 310 --direction Inbound --access Allow \
  --protocol Tcp --destination-port-ranges 80 --source-address-prefixes $MYIP/32

az vm run-command invoke -g $RG -n vm-farm-lnx01 \
  --command-id RunShellScript \
  --scripts "sudo apt update && sudo apt install -y nginx"
```

### E. Data disk

```bash
# Create + attach a new 32 GiB Standard SSD at LUN 0 with Read-only caching
az vm disk attach -g $RG --vm-name vm-farm-win01 \
  --name vm-farm-win01-data01 --new --size-gb 32 \
  --sku StandardSSD_LRS --lun 0 --caching ReadOnly
```

Inside Windows (PowerShell), initialize only the **32 GB** raw disk, not the 110 GB raw temp disk:

```powershell
Get-Disk |
  Where-Object { $_.PartitionStyle -eq 'RAW' -and $_.Size -lt 40GB } |
  Initialize-Disk -PartitionStyle GPT -PassThru |
  New-Partition -DriveLetter G -UseMaximumSize |
  Format-Volume -FileSystem NTFS -NewFileSystemLabel FarmRecords -Confirm:$false
```

### F. Stop (deallocate) and start

```bash
az vm deallocate -g $RG -n vm-farm-win01
az vm get-instance-view -g $RG -n vm-farm-win01 \
  --query "instanceView.statuses[1].displayStatus" -o tsv   # VM deallocated
az vm start -g $RG -n vm-farm-win01
```

> [!WARNING]
> `az vm stop` only powers off (still billed). Use `az vm deallocate` to stop compute billing.

### G. Snapshot and restore

```bash
# Incremental snapshot of the data disk
az snapshot create -g $RG -n snap-data01-day5 \
  --source vm-farm-win01-data01 --incremental true --tags $TAGS

# New managed disk from the snapshot
az disk create -g $RG -n vm-farm-win01-restore \
  --source snap-data01-day5 --sku StandardSSD_LRS --size-gb 32 --tags $TAGS

# Attach the restored disk at LUN 1
az vm disk attach -g $RG --vm-name vm-farm-win01 \
  --name vm-farm-win01-restore --lun 1

# Verify
az snapshot show -g $RG -n snap-data01-day5 \
  --query "{type:incremental, sku:sku.name, state:provisioningState}" -o table
az vm show -g $RG -n vm-farm-win01 \
  --query "storageProfile.dataDisks[].{lun:lun, name:name, size:diskSizeGb}" -o table
```

### H. Resize (reference)

```bash
az vm list-vm-resize-options -g $RG -n vm-farm-win01 -o table
az vm resize -g $RG -n vm-farm-win01 --size Standard_D4alds_v6   # restarts the VM
```

### I. Teardown

```bash
az group delete --name $RG --yes --no-wait

# Confirm it is gone
az group exists --name $RG          # false when finished
```
