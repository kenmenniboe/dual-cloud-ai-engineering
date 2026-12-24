# Azure Scale Sets and Web Apps

Two ways to run a website that grows when it is busy and shrinks when it is quiet. First on virtual machines (VMs) that I manage, then on Azure App Service, where Azure manages the servers.

![Overview](images/diagrams/00-overview.svg)

## What I built

- **Lab A:** a Flexible virtual machine scale set across two zones, behind a Standard load balancer. Each VM installs its own website with cloud-init, and autoscale changes the count based on CPU.
- **Lab B:** a PHP web app on App Service with a staging slot, a database setting pinned to each slot, a release by swap, and a rollback by swap.

## Key results

| Test | Result |
|---|---|
| New VM serves the site with no login | Page loaded through the load balancer |
| CPU held near 100% | Autoscale went from 1 to 2 VMs at 5:32, about 5 minutes after the load began |
| 10 requests to the load balancer | 5 answered by each VM |
| Load ended | Autoscale went back to 1 VM at 5:45, and removed the **original** VM |
| Swap staging into production | Version 2 went live, and production kept `production-db` |
| Swap back | Version 1 restored without redeploying |
| Teardown | Both resource groups confirmed deleted |

## Issues solved

- VM quota was being checked on the wrong subscription
- An autoscale rule would have removed a VM when CPU was high
- App Service quota was 0 in one region, so the app went to a region with quota
- A new staging slot showed "Issues Detected" because it had not started yet

## Files

| File | What is in it |
|---|---|
| [notes.md](notes.md) | Concepts, full console steps for both labs, errors and fixes, cheat sheet, acronyms |
| [commands.md](commands.md) | Every command used, plus CLI equivalents of the console steps |
| `images/diagrams/` | Architecture and concept diagrams |
| `images/screenshots/` | Lab screenshots with private details covered |
