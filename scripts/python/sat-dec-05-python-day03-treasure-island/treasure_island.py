wel_message = "Welcome to the great magical Treasure Island!\n"
print(wel_message)

mission_statement = "On this magical Treasure Island, your goal is to find the hidden mystery treasure.\n"
print(mission_statement)

choice1 = input('Now your journey begins, you\'re at a crossroad, where do you want to go?\n Type "left" or "right"\n').lower()

if choice1 == "left":
    choice2 = input("Good choice, you've made it to a lake and there isn't a boat. Type 'swim' to get across or 'wait' to wait for a boat.\n").lower()
    if choice2 == "wait":
        choice3 = input("Good job! You've arrived at the island unharmed. There is a house with three doors, 'RED', 'YELLOW', and 'BLUE'. You will need to choose a color, which color do you choose?\n").lower()
        if choice3 == "red":
            print("You've entered a room full of fire. Game Over!")
        elif choice3 == "yellow":
            print("You've entered a room of beasts. Game Over!")
        elif choice3 == "blue":
            print("Excellent choice!!! You found the mystery treasure, 'YOU WIN'")
        else:
            print("That door doesn't exist. Game Over!")
    else:
        print("You were attacked by an angry trout. Game Over.")        

else:
    print("You got lost, better luck next time. Game Over!")