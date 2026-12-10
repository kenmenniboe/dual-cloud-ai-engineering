disk_usage_percentage = int(input("What is the Disk usage %? "))
vm_status = input("What is the VM status? ").lower()


if disk_usage_percentage >= 80:
    print("WARNING: Disk space is low. Clean up or expand the disk.")
else:
    print("Disk space is fine")

if vm_status == "running":
    print("VM is up")
else:
    print(f"Your VM is {vm_status}")

print(10 // 3)   # 3  → 3 fits into 10 three whole times
print(10 % 3)    # 1  → with 1 left over

print(8 % 2)   # 0 → even
print(7 % 2)   # 1 → odd