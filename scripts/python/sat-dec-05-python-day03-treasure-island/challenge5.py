# disk = 92

# if disk >= 90:
#     print("CRITICAL: disk almost full")
# elif disk >= 80:
#     print("WARNING: disk getting full")
# else:
#     print("OK")

disk_usage_percentage = int(input("What is the Disk usage percentage %? "))  #Ask for the disk usage percentage and convert it to a number

if disk_usage_percentage >= 95:
    print(f"CRITICAL {disk_usage_percentage}%: Disk almost full. Act now.")
elif disk_usage_percentage >= 85:
    print(f"WARNING {disk_usage_percentage}%: Disk getting full.")
elif disk_usage_percentage >= 70:
    print(f"NOTICE {disk_usage_percentage}%: Keep an eye on disk usage.")
else:
    print(f"OK {disk_usage_percentage}%: Disk usage is healthy.")
