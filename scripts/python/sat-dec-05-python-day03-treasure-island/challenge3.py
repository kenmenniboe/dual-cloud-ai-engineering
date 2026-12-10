request_number = int(input("What is the Request number? ")) #Ask the user for the request number

if request_number % 2 == 0:
    print(f'Request {request_number} -> web-a')
else:
    print(f"Request {request_number} -> web-b")