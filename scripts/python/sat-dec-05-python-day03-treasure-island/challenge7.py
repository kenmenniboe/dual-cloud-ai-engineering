# cpu = 92
# disk = 88
# memory = 40
# status = "stopped"


# if cpu >= 90 and memory >= 85:
#     print("Server overloaded: scale out")

# if status == "stopped" or status == "terminated":
#     print("VM is not running")

# if not status == "running":
#     print("ALERT: VM needs attention")

# if cpu < 90 and memory < 85 and disk < 80:
#     print("All systems OK")


vm_status = input('What is the STATUS of the VM? Is it "running", "stopped" or "terminated?" ').lower()       #Ask for VM status
cpu_usage = int(input("What is the CPU usage %? "))               #Ask for CPU percentage usage
memory_usage = int(input("What is the MEMORY usage %? "))         #Ask for MEMORY percentage usage

if vm_status == "stopped" or vm_status == "terminated":
    print(f"\nVM status is {vm_status}. No metrics to check.")
elif vm_status == "running":
    if cpu_usage >= 90 and memory_usage >= 85:
        print(f"\nVM status is {vm_status}. OVERLOADED: CPU ({cpu_usage}%) MEMORY ({memory_usage}%) Scale out now.")
    elif cpu_usage >= 90 or memory_usage >= 85:
        print(f"VM status is {vm_status}. CPU ({cpu_usage}%) MEMORY ({memory_usage}%) WARNING: One metric is high. Watch closely.")
    else:
        print(f"VM status is {vm_status}. CPU ({cpu_usage}%) MEMORY ({memory_usage}%) Healthy: no action needed.")
else:
    print("You entered an invalid character. Try again.")

