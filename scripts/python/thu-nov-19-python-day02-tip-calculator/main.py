







# vm_name = input("VM name? ")                                  # Ask for the VM's name
# vm_count = int(input("How many VMs? "))                       # Ask for the VM count, convert to int
# vm_price_per_hr = float(input("Hourly price per VM? $"))      # Ask for the hourly price, convert to float
# hr_per_day = int(input("Hours per day? "))                    # Ask for hours run per day, convert to int
# vm_cost = vm_price_per_hr * hr_per_day * vm_count * 30        # Monthly VM cost (30-day month)
# stg_cost_per_month = float(input("Monthly storage cost? $"))  # Ask for monthly storage cost, convert to float

# monthly_bill = 0
# monthly_bill += vm_cost                                       # Add VM cost to the running total
# monthly_bill += stg_cost_per_month                            # Add storage cost to the running total

# print(f"VM cost: ${vm_cost:.2f}")
# print(f"Storage cost: ${stg_cost_per_month:.2f}")
# print(f"Total monthly bill for {vm_count} x {vm_name}: ${monthly_bill:.2f}")
# print(f"VMs are {vm_cost / monthly_bill:.1%} of the bill")

wel_message = "Welcome to the tip calculator!"
print(wel_message)
bill_amount = float(input("What was the total bill?\n$"))
tip_amount = float(input("How much tip would you like to give? 10%, 12%, or 15%?\n"))
num_of_people = int(input("How many people to split the bill?\n"))
total_bill = bill_amount * tip_amount / 100 + bill_amount
bill_per_person = total_bill / num_of_people

print(f"Each person should pay: {bill_per_person:.2f}")



