# Commands

- [Used in the labs](#used-in-the-labs)
- [CLI equivalents for a CLI-only redo](#cli-equivalents-for-a-cli-only-redo)

## Used in the labs

### Scale set: cloud-init custom data

```yaml
#cloud-config
package_update: true
packages:
  - nginx
  - stress-ng
runcmd:
  - echo "<h1>Farm order page</h1><p>Served by $(hostname)</p>" > /var/www/html/index.html
  - systemctl enable --now nginx
```

### Scale set: load the CPU for 15 minutes (Run command on the VM)

```bash
nohup stress-ng --cpu 2 --timeout 900 > /dev/null 2>&1 &
```

### Scale set: check that both VMs answer

```bash
for i in {1..10}; do curl -s http://<load-balancer-IP>; done
```

### Web app: version 1 (Console on the production slot)

```bash
echo '<h1>Farm order page: version 1</h1><p>Database: <?php echo getenv("FARM_DB") ?: "not set"; ?></p>' > /home/site/wwwroot/index.php
```

### Web app: version 2 (Console on the staging slot)

```bash
echo '<h1>Farm order page: version 2</h1><p>Now with holiday orders</p><p>Database: <?php echo getenv("FARM_DB") ?: "not set"; ?></p>' > /home/site/wwwroot/index.php
```

### Verify teardown

```bash
az group exists -n farm-lab-day7-rg --subscription "<lab-subscription>"
az group exists -n farm-lab-day7b-rg --subscription "<lab-subscription>"
```

## CLI equivalents for a CLI-only redo

> [!NOTE]
> The labs were built in the portal. These equivalents were not run, so check each result as you go.

### Select the subscription

```bash
az account set --subscription "<lab-subscription>"
az account show --query name -o tsv
```

### Lab A: network

This version uses a Standard NAT Gateway. The portal lab used StandardV2.

```bash
RG=farm-lab-day7-rg; LOC=eastus
az group create -n $RG -l $LOC
az network public-ip create -g $RG -n farm-lab-day7-natgw-pip --sku Standard --allocation-method Static
az network nat gateway create -g $RG -n farm-lab-day7-natgw --public-ip-addresses farm-lab-day7-natgw-pip --idle-timeout 4
az network nsg create -g $RG -n farm-lab-day7-nsg
az network nsg rule create -g $RG --nsg-name farm-lab-day7-nsg -n allow-http --priority 100 --access Allow --protocol Tcp --direction Inbound --destination-port-ranges 80
az network vnet create -g $RG -n farm-lab-day7-vnet --address-prefix 10.0.0.0/16 --subnet-name web-subnet --subnet-prefix 10.0.0.0/24
az network vnet subnet update -g $RG --vnet-name farm-lab-day7-vnet -n web-subnet --nat-gateway farm-lab-day7-natgw --network-security-group farm-lab-day7-nsg
```

### Lab A: load balancer

```bash
az network public-ip create -g $RG -n farm-lab-day7-lb-pip --sku Standard --allocation-method Static
az network lb create -g $RG -n farm-lab-day7-lb --sku Standard --public-ip-address farm-lab-day7-lb-pip --frontend-ip-name web-frontend --backend-pool-name web-pool
az network lb probe create -g $RG --lb-name farm-lab-day7-lb -n http-probe --protocol Tcp --port 80
az network lb rule create -g $RG --lb-name farm-lab-day7-lb -n http-rule --protocol Tcp --frontend-port 80 --backend-port 80 --frontend-ip-name web-frontend --backend-pool-name web-pool --probe-name http-probe --disable-outbound-snat true
```

### Lab A: scale set and autoscale

Save the cloud-init above as `cloud-init.yaml` first.

```bash
az vmss create -g $RG -n farm-lab-day7-vmss --orchestration-mode Flexible --image Ubuntu2404 --vm-sku Standard_D2alds_v6 --instance-count 1 --zones 1 2 --vnet-name farm-lab-day7-vnet --subnet web-subnet --lb farm-lab-day7-lb --backend-pool-name web-pool --upgrade-policy-mode Manual --admin-username farmadmin --generate-ssh-keys --custom-data cloud-init.yaml
az monitor autoscale create -g $RG -n farm-lab-day7-autoscale --resource farm-lab-day7-vmss --resource-type Microsoft.Compute/virtualMachineScaleSets --min-count 1 --max-count 2 --count 1
az monitor autoscale rule create -g $RG --autoscale-name farm-lab-day7-autoscale --condition "Percentage CPU > 70 avg 5m" --scale out 1 --cooldown 5
az monitor autoscale rule create -g $RG --autoscale-name farm-lab-day7-autoscale --condition "Percentage CPU < 30 avg 5m" --scale in 1 --cooldown 5
az vm list -g $RG -d -o table
```

### Lab B: web app, slot and swap

App names must be unique, so change `APP` if it is taken. List the runtimes first and use one that is offered. Put version 1 and version 2 in `v1/index.php` and `v2/index.php`.

```bash
RG=farm-lab-day7b-rg; APP=farm-orders-day7
az group create -n $RG -l eastus
az webapp list-runtimes --os linux
az appservice plan create -g $RG -n farm-lab-day7-plan -l westus2 --is-linux --sku P0V3
az webapp create -g $RG -p farm-lab-day7-plan -n $APP --runtime "PHP:8.4"
az webapp config appsettings set -g $RG -n $APP --slot-settings FARM_DB=production-db
az webapp deploy -g $RG -n $APP --src-path v1/index.php --type static --target-path index.php
az webapp deployment slot create -g $RG -n $APP --slot staging
az webapp config appsettings set -g $RG -n $APP --slot staging --slot-settings FARM_DB=staging-db
az webapp deploy -g $RG -n $APP --slot staging --src-path v2/index.php --type static --target-path index.php
az webapp deployment slot swap -g $RG -n $APP --slot staging --target-slot production
```

Run the last command again to roll back.

### Teardown

```bash
az group delete -n farm-lab-day7-rg --yes --no-wait
az group delete -n farm-lab-day7b-rg --yes --no-wait
```
