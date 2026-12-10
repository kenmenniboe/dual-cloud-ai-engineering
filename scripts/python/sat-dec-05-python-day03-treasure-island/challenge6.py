# cpu = 92
# disk = 88
# memory = 40

# if cpu >= 90:
#     print("ALERT: High CPU")
# if disk >= 85:
#     print("ALERT: High disk")
# if memory >= 90:
#     print("ALERT: High memory")

cpu_usage = int(input("What is the CPU usage %? "))         #Ask for CPU percentage usage
memory_usage = int(input("What is the MEMORY usage %? "))   #Ask for MEMORY percentage usage
disk_usage = int(input("What is the DISK usage %? "))       #Ask for DISK percentage usage

if cpu_usage >= 90:
    print(f"\nALERT: High CPU ({cpu_usage}%)")
else:
    print("CPU OK")

if memory_usage >= 85:
    print(f"ALERT: High memory ({memory_usage}%)")
else:
    print("Memory OK")    

if disk_usage >= 80:
    print(f"ALERT: High disk ({disk_usage}%)")
else:
    print("Disk OK")

