# Azure Scale Sets and Web Apps: Notes

A reference guide with the concepts and every console step needed to rebuild both labs.

![Overview](images/diagrams/00-overview.svg)

## Table of contents

- [Part 1: Virtual machine scale sets](#part-1-virtual-machine-scale-sets)
  - [Module 1: What a scale set is](#module-1-what-a-scale-set-is)
  - [Module 2: How new instances set themselves up](#module-2-how-new-instances-set-themselves-up)
  - [Module 3: Autoscale rules](#module-3-autoscale-rules)
  - [Module 4: Uniform and Flexible orchestration](#module-4-uniform-and-flexible-orchestration)
- [Part 2: Web Apps and App Service](#part-2-web-apps-and-app-service)
  - [Module 5: Web Apps and App Service plans](#module-5-web-apps-and-app-service-plans)
  - [Module 6: Deployment slots](#module-6-deployment-slots)
  - [Module 7: Autoscaling for Web Apps](#module-7-autoscaling-for-web-apps)
  - [Module 8: Custom domain names](#module-8-custom-domain-names)
- [Lab A: Build a scale set that scales itself](#lab-a-build-a-scale-set-that-scales-itself)
  - [Step A1: Check vCPU quota](#step-a1-check-vcpu-quota)
  - [Step A2: Create the resource group](#step-a2-create-the-resource-group)
  - [Step A3: Create the NAT Gateway](#step-a3-create-the-nat-gateway)
  - [Step A4: Create the virtual network](#step-a4-create-the-virtual-network)
  - [Step A5: Create the scale set](#step-a5-create-the-scale-set)
  - [Step A6: Open the website](#step-a6-open-the-website)
  - [Step A7: Turn on autoscale](#step-a7-turn-on-autoscale)
  - [Step A8: Load the CPU](#step-a8-load-the-cpu)
  - [Step A9: Confirm the CPU is high](#step-a9-confirm-the-cpu-is-high)
  - [Step A10: See the second VM](#step-a10-see-the-second-vm)
  - [Step A11: Send traffic to both VMs](#step-a11-send-traffic-to-both-vms)
  - [Step A12: Read the run history](#step-a12-read-the-run-history)
  - [Step A13: Watch it scale in](#step-a13-watch-it-scale-in)
  - [Step A14: Tear down Lab A](#step-a14-tear-down-lab-a)
- [Lab B: Release and roll back with deployment slots](#lab-b-release-and-roll-back-with-deployment-slots)
  - [Step B1: Create the second resource group](#step-b1-create-the-second-resource-group)
  - [Step B2: Create the web app](#step-b2-create-the-web-app)
  - [Step B3: Open the empty app](#step-b3-open-the-empty-app)
  - [Step B4: Add version 1](#step-b4-add-version-1)
  - [Step B5: Pin the production database setting](#step-b5-pin-the-production-database-setting)
  - [Step B6: Create the staging slot](#step-b6-create-the-staging-slot)
  - [Step B7: Pin the staging database setting](#step-b7-pin-the-staging-database-setting)
  - [Step B8: Release version 2 to staging](#step-b8-release-version-2-to-staging)
  - [Step B9: Review the swap](#step-b9-review-the-swap)
  - [Step B10: Swap](#step-b10-swap)
  - [Step B11: Swap back](#step-b11-swap-back)
  - [Step B12: Tear down Lab B](#step-b12-tear-down-lab-b)
- [Reference](#reference)
  - [Troubleshooting log](#troubleshooting-log)
  - [Service selection cheat sheet](#service-selection-cheat-sheet)
  - [Common questions](#common-questions)
  - [Acronyms](#acronyms)

## Part 1: Virtual machine scale sets

### Module 1: What a scale set is

![One recipe makes every VM](images/diagrams/01-scale-set.svg)

A **virtual machine scale set (VMSS)** creates and manages a group of matching VMs. You describe the VM once (image, size, network, setup script) and Azure makes as many copies as you need. The description is the **scale set model**, and each copy is an **instance**.

In AWS this is an EC2 Auto Scaling group. AWS keeps the description in a separate launch template, while Azure normally keeps it inside the scale set.

| Term | Meaning | AWS equivalent |
|---|---|---|
| Scale set model | The recipe for every VM | Launch template |
| Instance count | How many VMs are running | Desired capacity |
| Scale out / in | Add or remove VMs (horizontal) | Same |
| Scale up / down | Make a VM bigger or smaller (vertical) | Change instance type |

Instances must be **stateless**, because any of them can be removed. Orders and uploads belong in a database or storage account. The scale set itself is free. You pay for the VMs, disks and load balancer.

### Module 2: How new instances set themselves up

![How a new instance gets ready](images/diagrams/02-instance-lifecycle.svg)

A new VM is plain Ubuntu, so it needs a script to become a web server. **cloud-init** (through custom data) or the **Custom Script Extension** does this, like user data in AWS. A custom image with the app already installed starts serving sooner, like a prebaked AMI.

Instances join the load balancer's **backend pool** automatically. A **health probe** stops traffic to a broken instance but does not fix it. **Automatic instance repairs** can replace it, once application health monitoring is on.

When the model changes, VMs already running may keep the old version. The **upgrade policy** decides what happens to them:

| Policy | Running instances |
|---|---|
| Manual | Nothing changes until you upgrade them |
| Rolling | Updated in small batches |
| Automatic | Updated in no set order, so many could be down at once |

### Module 3: Autoscale rules

![Autoscale thresholds and limits](images/diagrams/03-autoscale-rules.svg)

Autoscale is part of **Azure Monitor**. A rule reads like a sentence: *if average CPU is above 70% for 5 minutes, add 1 VM, then wait 5 minutes.* In AWS this is a CloudWatch alarm with a scaling policy.

- **Duration** ignores short spikes. **Cool down** gives the new VM time to help before the next decision.
- **Minimum** is a floor, not a target. **Maximum** protects the bill. **Default** is used if the metric cannot be read and the count is below it.
- **Out = any, in = all.** One true scale-out rule adds a VM. Every scale-in rule must be true before one is removed.
- Write rules in pairs, with a wide gap. Thresholds that are too close cause **flapping**, where VMs are added and removed over and over. Azure skips a scale-in that would trigger a scale-out right away.
- The **scale-in policy** chooses which VM leaves: Default, Newest VM or Oldest VM.
- For a rush at a known time, use a **schedule**. CPU rules react only after it is already busy.

### Module 4: Uniform and Flexible orchestration

![Uniform and Flexible](images/diagrams/04-orchestration-modes.svg)

| | Uniform | Flexible |
|---|---|---|
| Instances | Identical copies | Regular Azure VMs |
| In the Virtual machines list | No | Yes |
| Mixed sizes and Spot VMs | No mixed sizes | Yes |
| Best for | Very large groups of identical servers | Most new workloads (the default) |

The mode is chosen at creation and cannot be changed. Flexible instances have no automatic internet access, so they need a way out such as a NAT Gateway.

## Part 2: Web Apps and App Service

### Module 5: Web Apps and App Service plans

![Apps live on a plan](images/diagrams/05-app-service-plan.svg)

**App Service** is PaaS (Platform as a Service): you bring code, and Azure looks after the operating system, patches and web server. The closest AWS match is Elastic Beanstalk.

The **Web App** is what runs. The **App Service plan** is where it runs: region, operating system, server size and server count. Several apps can share a plan, which saves money but means they share CPU and memory.

> [!IMPORTANT]
> On paid dedicated tiers you pay for the **plan**, not the app. Deleting the app does not stop the charge while the plan exists.

| Tier | Max servers | Autoscale rules | Slots |
|---|---|---|---|
| Free | Shared | No | 0 |
| Basic | 3 | Manual only | 0 |
| **Standard** | 10 | **Yes** | **5** |
| Premium | 30 | Yes | 20 |
| Isolated | 100 | Yes | 20 |

Standard is the lowest tier with autoscale rules and slots. The lowest tier is not always the best price: check the small Premium sizes (P0V3 and P0V4) before choosing Standard.

**App settings** keep values such as a database address out of the code. The app reads them as environment variables, and changing one restarts the app. Secrets belong in Key Vault.

### Module 6: Deployment slots

![What moves in a swap](images/diagrams/06-slot-swap.svg)

A **slot** is a second running copy of the app with its own address. Release to staging, test, then **swap**. Azure warms up the new version first, then moves the traffic. The old version lands in staging, so a second swap is the rollback. This is a blue/green deployment.

**Code moves, pinned settings stay.** A setting marked as a **deployment slot setting** keeps its value in its own slot. Without it, the swap would carry the test database into production.

Slots run on the same plan, so they cost nothing extra but share its power. Sending a small share of traffic to staging first is a canary release.

### Module 7: Autoscaling for Web Apps

| Way | Who decides | Tier |
|---|---|---|
| Manual | You set the number | Basic and up |
| Autoscale | You write rules or a schedule | Standard and up |
| Automatic scaling | Azure, from web traffic | Premium V2 and up |

The rules work as in Module 3, but the **plan** grows, so every app and slot on it runs on the new servers. **HTTP queue length** shows requests waiting even when CPU looks fine. Turn off **session affinity** for stateless apps so traffic spreads evenly.

### Module 8: Custom domain names

![DNS records for a custom domain](images/diagrams/07-custom-domain.svg)

| Record | Job |
|---|---|
| TXT (`asuid.www`) | Proves you own the domain. It cannot send visitors anywhere |
| CNAME (`www`) | Points a subdomain at the app's default name, so it survives an IP change |
| A (root) | Points the root domain at the app's IP address |

A free **managed certificate** renews itself but does not cover wildcards. The TLS binding attaches it to the name. Basic and higher support both. When an app is retired, delete its DNS record too, to prevent a **subdomain takeover**.

## Lab A: Build a scale set that scales itself

![Lab A architecture](images/diagrams/08-lab-a.svg)

**What it proves:** VMs that set themselves up, autoscale out and in, and traffic shared across zones.

### Step A1: Check vCPU quota

**Why this step:** if quota is too low, the first VM may deploy and autoscale then fails later. Quota belongs to a subscription, a region and a size family.

Quotas → Compute → choose the lab subscription, region **East US**, and search `Daldv6`. Two D2alds_v6 VMs need 4 vCPUs.

![Quota for the Daldv6 family](images/screenshots/a01-quota-check.png)

> [!WARNING]
> The page first opened on a different subscription, so the numbers did not apply. Check the subscription filter before trusting a quota.

### Step A2: Create the resource group

**Why this step:** one delete at the end removes everything, so nothing keeps billing.

| Field | Value |
|---|---|
| Resource group | `farm-lab-day7-rg` |
| Region | East US |

### Step A3: Create the NAT Gateway

**Why this step:** each VM must download nginx. Flexible instances have no automatic way out, and a NAT Gateway allows outbound traffic only.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farm-lab-day7-natgw` |
| Basics | Region | East US |
| Basics | SKU | StandardV2 (zone-redundant) |
| Basics | Enable NAT64 | Unchecked |
| Basics | TCP idle timeout | 4 minutes |
| Outbound IP | New public IP | `farm-lab-day7-natgw-pip`, IPv4, StandardV2, Static |
| Networking | Virtual network | Empty (attached from the subnet in the next step) |

![NAT Gateway review page](images/screenshots/a03-nat-gateway-review.png)

> [!NOTE]
> A StandardV2 gateway needs a StandardV2 public IP. **NAT64** lets IPv6-only machines reach IPv4-only sites, which this lab does not need.

### Step A4: Create the virtual network

**Why this step:** the VMs need a subnet, and the NAT Gateway attaches to that subnet.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farm-lab-day7-vnet`, East US |
| Security | Encryption, Bastion, Firewall, DDoS | All unchecked |
| Address space | Address space | `10.0.0.0/16` |
| Address space | Subnet | `web-subnet`, `10.0.0.0/24` |
| Address space | Private subnet | Enabled |
| Address space | NAT gateway | `farm-lab-day7-natgw` |

![Virtual network review page](images/screenshots/a04-vnet-review.png)

### Step A5: Create the scale set

**Why this step:** this is the recipe. It starts with 1 VM and no rules, so a later change in count can only come from autoscale.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farm-lab-day7-vmss`, East US |
| Basics | Availability zone | 1 and 2 |
| Basics | Orchestration mode | Flexible |
| Basics | Security type | Trusted launch |
| Basics | Scaling mode | Manually update the capacity, count 1 |
| Basics | Image | Ubuntu Server 24.04 LTS, x64 Gen2 |
| Basics | Size | Standard_D2alds_v6 |
| Basics | Authentication | Password, user `farmadmin` |
| Spot | Azure Spot | Off |
| Disks | OS disk | Image default, Standard SSD LRS, platform-managed key |
| Disks | Encryption at host, Ultra Disk, data disks | None |
| Networking | VNet and subnet | `farm-lab-day7-vnet`, `web-subnet` |
| Networking | NIC security group | Basic, allow HTTP (80) only |
| Networking | Public IP address | **Disabled** |
| Networking | Load balancer | New `farm-lab-day7-lb`, Public, TCP, port 80 to 80 |
| Networking | Inbound NAT rule | Unchecked |
| Management | Upgrade mode | Manual |
| Management | Boot diagnostics | Managed storage account |
| Management | Standby pools, Entra ID login | Off |
| Health | Application health monitoring, repairs | Off |
| Advanced | Custom data | The cloud-init below |
| Advanced | User data | Unchecked |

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

> [!WARNING]
> **Public IP address** was enabled by default on the NIC. Left on, every VM would have its own internet address and visitors could bypass the load balancer.

![Public IP enabled by default](images/screenshots/a05-nic-public-ip-enabled.png)

> [!TIP]
> **Inbound NAT rule** is on by default and forwards ports from 50000 up to SSH on each VM. Turn it off if nobody needs to log in.

![Load balancer panel with the inbound NAT rule still on](images/screenshots/a05-load-balancer-panel.png)

![Scale set review page](images/screenshots/a05-scale-set-review.png)

Result: 1 of 1 instances running. The NAT Gateway and load balancer have public IPs, and the VM has none.

![Scale set running](images/screenshots/a05-scale-set-running.png)

### Step A6: Open the website

**Why this step:** if the page loads, the VM started, reached the internet, installed nginx and passed the load balancer's probe without a login.

Open `http://<load-balancer-IP>`.

![Page served by the first VM](images/screenshots/a06-website-first-vm.png)

### Step A7: Turn on autoscale

**Why this step:** it replaces a fixed count with rules.

Scale set → Availability + scale → Scaling → **Custom autoscale** → **Scale based on a metric**. Limits: minimum 1, maximum 2, default 1.

| Field | Scale-out rule | Scale-in rule |
|---|---|---|
| Metric | Percentage CPU | Percentage CPU |
| Operator and threshold | Greater than 70 | Less than 30 |
| Duration | 5 minutes | 5 minutes |
| Statistic and aggregation | Average | Average |
| Operation | **Increase** count by 1 | **Decrease** count by 1 |
| Cool down | 5 minutes | 5 minutes |

> [!WARNING]
> Saving before adding a rule switches the page to **Scale to a specific instance count**, which hides the rules. Select **Scale based on a metric** again.

> [!WARNING]
> One rule was first entered as *CPU greater than 70, decrease count by 1*, which would remove a VM during a rush. Read each rule as a sentence before saving.

![A rule with the wrong operation](images/screenshots/a07-rule-mixed-up.png)

![Both rules saved correctly](images/screenshots/a07-both-rules-saved.png)

### Step A8: Load the CPU

**Why this step:** an idle VM never triggers a rule. **Run command** sends a script through Azure with no SSH and no open port, like Run Command in AWS Systems Manager.

VM → Operations → Run command → RunShellScript:

```bash
nohup stress-ng --cpu 2 --timeout 900 > /dev/null 2>&1 &
```

![Run command completed](images/screenshots/a08-run-command.png)

### Step A9: Confirm the CPU is high

**Why this step:** autoscale acts only on what Azure Monitor receives.

VM → Metrics → Percentage CPU, Avg, last 30 minutes.

![CPU near 100 percent](images/screenshots/a09-cpu-100-percent.png)

> [!NOTE]
> The Overview chart covers a whole day and showed about 8%, because each point averages many minutes. Use a short time range when troubleshooting.

### Step A10: See the second VM

**Why this step:** it shows the rule adding a VM. Both rows show the load balancer's public IP, not their own.

![Second VM created by autoscale](images/screenshots/a10-second-vm.png)

### Step A11: Send traffic to both VMs

**Why this step:** a running VM is useful only when customers can reach it. Each `curl` opens a new connection, so the load balancer chooses again.

```bash
for i in {1..10}; do curl -s http://<load-balancer-IP>; done
```

![Five responses from each VM](images/screenshots/a11-curl-both-vms.png)

### Step A12: Read the run history

**Why this step:** it answers why the count changed. Scaling → Run history.

![Autoscale went from 1 to 2](images/screenshots/a12-run-history-out.png)

> [!NOTE]
> The log says "scale up", but adding a VM is scaling **out**.

### Step A13: Watch it scale in

**Why this step:** scaling in is what saves money.

![Autoscale went back to 1](images/screenshots/a13-run-history-in.png)

Azure removed the **original** VM and kept the new one. Any instance can go, which is why nothing important should live on one.

![One VM left](images/screenshots/a13-one-vm-left.png)

### Step A14: Tear down Lab A

Resource groups → `farm-lab-day7-rg` → Delete resource group. Then verify, naming the subscription so the check runs in the right place:

```bash
az group exists -n farm-lab-day7-rg --subscription "<lab-subscription>"
# false
```

## Lab B: Release and roll back with deployment slots

![Lab B architecture](images/diagrams/09-lab-b.svg)

**What it proves:** a site with no VM to manage, a release and rollback by swap, and settings that stay in their slot. The database names are labels only, and no database was created.

### Step B1: Create the second resource group

`farm-lab-day7b-rg`, East US. The app can be in a different region from its resource group, because the group's region only stores the group's own record.

### Step B2: Create the web app

**Why this step:** one form creates the app and its plan.

| Tab | Field | Value |
|---|---|---|
| Basics | Name | `farm-orders-day7` |
| Basics | Secure unique default hostname | On |
| Basics | Publish, runtime, OS | Code, PHP 8.5, Linux |
| Basics | Region | **West US 2** |
| Basics | Plan | New `farm-lab-day7-plan`, Premium V3 P0V3 |
| Basics | Zone redundancy | Disabled |
| Database | Create a database | Unchecked |
| Deployment | Continuous deployment, basic authentication | Disabled |
| Networking | Public access | On, no VNet integration |
| Monitor + secure | Application Insights, Defender | Off |

> [!WARNING]
> **Error:** *Operation cannot be completed without additional quota. Current Limit (P0v3 App Service instances): 0.* App Service has its own quota, separate from VM quota, and it was 0 in East US.
>
> **Fix:** Quotas → provider **App Service** → search `P0v3`, and pick a region that allows it. West US 2 allowed 30, so no quota request was needed.

![App Service quota error](images/screenshots/b02-quota-error.png)

![P0v3 quota by region](images/screenshots/b02-quota-by-region.png)

![Web app review page](images/screenshots/b02-web-app-review.png)

### Step B3: Open the empty app

**Why this step:** it shows what comes built in: a web server, a public address and HTTPS.

![Default App Service page](images/screenshots/b03-empty-app.png)

### Step B4: Add version 1

**Why this step:** production needs real content before a swap means anything. `getenv` shows the app setting on the page.

App → Console:

```bash
echo '<h1>Farm order page: version 1</h1><p>Database: <?php echo getenv("FARM_DB") ?: "not set"; ?></p>' > /home/site/wwwroot/index.php
```

Result: version 1, `Database: not set`.

### Step B5: Pin the production database setting

**Why this step:** it keeps the address out of the code and stops it moving in a swap.

Environment variables → App settings → Add: `FARM_DB` = `production-db`, **Slot** (deployment slot setting) checked. Confirm the row, then **Save**.

![Version 1 reading production-db](images/screenshots/b05-version1-production-db.png)

> [!TIP]
> The Slot box looked empty right after saving. Refresh the page and confirm it is checked before relying on it.

![FARM_DB pinned to the slot](images/screenshots/b05-setting-pinned.png)

### Step B6: Create the staging slot

**Why this step:** a safe place to test, on the same plan, at no extra cost.

Slot menu → Add slot: `staging`, **Do not clone settings**. All traffic stays on production.

![Staging slot with 0 percent of traffic](images/screenshots/b06-staging-slot.png)

### Step B7: Pin the staging database setting

**Why this step:** each slot needs its own pinned value. Switch to **staging**, then add `FARM_DB` = `staging-db` with **Slot** checked.

> [!NOTE]
> Staging showed **Issues Detected** with 0 instances. Nothing was broken: the app had not started yet. Opening its address started it, and the status changed to Healthy with 1 instance. This slow first start is a **cold start**.

![Staging before its first visit](images/screenshots/b07-staging-cold-start.png)

### Step B8: Release version 2 to staging

**Why this step:** test the new version while customers stay on version 1. Make sure the slot menu says **staging** before opening the Console.

```bash
echo '<h1>Farm order page: version 2</h1><p>Now with holiday orders</p><p>Database: <?php echo getenv("FARM_DB") ?: "not set"; ?></p>' > /home/site/wwwroot/index.php
```

![Version 2 in staging](images/screenshots/b08-staging-version2.png)

### Step B9: Review the swap

**Why this step:** the panel lists the settings that will change. **No changes** means both values are pinned. Source is staging, target is production.

![Swap panel showing no setting changes](images/screenshots/b09-swap-panel.png)

### Step B10: Swap

**Why this step:** this is the release.

| Slot | Before | After |
|---|---|---|
| Production | Version 1, production-db | **Version 2**, production-db |
| Staging | Version 2, staging-db | **Version 1**, staging-db |

![Production after the swap](images/screenshots/b10-production-after-swap.png)

![Staging after the swap](images/screenshots/b10-staging-after-swap.png)

### Step B11: Swap back

**Why this step:** this is the rollback. The old version is still in staging, so the same swap restores it without redeploying.

![Production back on version 1](images/screenshots/b11-production-rolled-back.png)

### Step B12: Tear down Lab B

Delete `farm-lab-day7b-rg`, which removes the app, the slot and the plan.

```bash
az group exists -n farm-lab-day7b-rg --subscription "<lab-subscription>"
# false
```

## Reference

### Troubleshooting log

| Symptom | Cause | Fix |
|---|---|---|
| Quota numbers looked fine but did not apply | Wrong subscription in the filter | Choose the lab subscription |
| NIC offered each VM a public IP | On by default | Set Public IP address to Disabled |
| No **Add a rule** link in autoscale | Saved before adding rules | Select Scale based on a metric |
| Rule would remove a VM at high CPU | Wrong operation | Greater than 70 increases, less than 30 decreases |
| CPU chart showed 8% during a full load | One-day range averages the data | Use the last 30 minutes |
| Web app creation failed on quota | App Service quota was 0 in the region | Use a region with quota, or request more |
| Slot box looked empty after saving | Page had not refreshed | Refresh and check again |
| Staging showed Issues Detected | App had not started | Open the staging address |

### Service selection cheat sheet

| Need | Use |
|---|---|
| Full control of the operating system, many matching servers | VM scale set |
| A website or API with no servers to manage | Web App |
| Mixed VM sizes or Spot VMs in one group | Flexible orchestration |
| Capacity ready before a known rush | Autoscale schedule |
| Update running VMs in batches | Rolling upgrade policy |
| Replace broken instances | Automatic instance repairs |
| Test a release, then switch with quick rollback | Deployment slots |
| Keep a value in one slot | Deployment slot setting |
| Point `www` at an app | CNAME |
| Point a root domain at an app | A record |

### Common questions

**Does the resource group need the same region as the app?** No. Its region only stores the group's own record. Keeping them together is tidier, and a group's region cannot be changed later.

**Is a Beanstalk lab needed to understand App Service?** No. The idea is the same: upload code, let the platform run it, swap versions. Elastic Beanstalk creates EC2 instances you can see in your account, while App Service keeps its servers hidden.

### Acronyms

| Acronym | Meaning |
|---|---|
| AMI | Amazon Machine Image |
| API | Application Programming Interface |
| CLI | Command Line Interface |
| CNAME | Canonical Name (DNS record) |
| DDoS | Distributed Denial of Service |
| DNS | Domain Name System |
| EC2 | Elastic Compute Cloud |
| LRS | Locally Redundant Storage |
| NAT | Network Address Translation |
| NIC | Network Interface Card |
| NSG | Network Security Group |
| PaaS | Platform as a Service |
| SKU | Stock Keeping Unit (a size or tier) |
| SSH | Secure Shell |
| TLS | Transport Layer Security |
| vCPU | Virtual Central Processing Unit |
| VM | Virtual Machine |
| VMSS | Virtual Machine Scale Set |
| VNet | Virtual Network |
