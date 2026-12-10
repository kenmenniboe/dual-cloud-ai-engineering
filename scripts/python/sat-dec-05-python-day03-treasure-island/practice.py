cpu = 85

if cpu > 70:
    print("Scale out: add a server")
else:
    print("CPU normal: no action")


disk_usage_percentage = int(input("What is the Disk usage %? "))

if disk_usage_percentage > 80:
    print("WARNING: Disk space is low. Clean up or expand the disk.")
else:
    print("Disk space is fine")

